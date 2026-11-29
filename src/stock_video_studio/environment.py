"""Shared read-only environment inventory; never install or launch tools."""
import os
import platform
import shutil
import sqlite3
import sys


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
