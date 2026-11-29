"""Portable, offline foundation setup; no package or tool installation."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import sys
import venv


def inspect(root):
    required = (root / '.python-version').read_text(encoding='utf-8').strip()
    current = platform.python_version()
    return {
        'workspace': str(root),
        'os': platform.system(),
        'architecture': platform.machine(),
        'required_python': required,
        'actual_python': current,
        'python_executable': sys.executable,
        'python_matches': current == required,
        'sqlite_version': sqlite3.sqlite_version,
        'sqlite_backup_available': hasattr(sqlite3.Connection, 'backup'),
        'free_disk_bytes': shutil.disk_usage(root).free,
        'tool_paths': {name: shutil.which(name) for name in
                       ('git', 'uv', 'blender', 'ffmpeg', 'ffprobe', 'git-lfs')},
        'environment_exists': os.path.lexists(root / '.venv'),
        'production_ready': False,
    }


def create_environment(root):
    report = inspect(root)
    if not report['python_matches'] or not report['sqlite_backup_available']:
        raise ValueError('Use the exact pinned Python with sqlite3 backup support first.')
    target = root / '.venv'
    # Exclusive allocation rejects occupied paths, dangling links and concurrent setup.
    target.mkdir(exist_ok=False)
    try:
        venv.EnvBuilder(with_pip=False, clear=False, symlinks=False).create(target)
    except Exception:
        # Preserve partial output. Never remove an existing environment or retry over it.
        raise RuntimeError('Environment creation failed; partial .venv preserved for review.') from None
    executable = target / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    return str(executable)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--create-venv', action='store_true',
                        help='Create absent project .venv using current pinned Python, without pip.')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    if not (root / 'AGENTS.md').is_file():
        parser.error('StockVideoStudio workspace marker missing.')
    report = inspect(root)
    if args.create_venv:
        try:
            report['created_environment_python'] = create_environment(root)
            report['environment_exists'] = True
        except (OSError, ValueError, RuntimeError) as error:
            report['setup_error'] = str(error)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if (report['python_matches'] and report['sqlite_backup_available']
                 and 'setup_error' not in report) else 1


if __name__ == '__main__':
    sys.exit(main())
