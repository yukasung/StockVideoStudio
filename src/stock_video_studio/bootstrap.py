"""Minimal preflight that also runs under the host's older Python."""
import json
from pathlib import Path
import platform
import sys


def launch(argv=None):
    try:
        required=(Path(__file__).resolve().parents[2]/'.python-version').read_text(encoding='utf-8').strip()
    except OSError:
        print(json.dumps({'ok':False,'error':{'code':'workspace','message':'Checkout version pin is missing.'}}),file=sys.stderr)
        return 1
    if platform.python_version()!=required:
        print(json.dumps({'ok':False,'error':{'code':'interpreter',
              'message':'Use the Python version pinned in .python-version; no download was attempted.',
              'required_python':required}}),file=sys.stderr)
        return 1
    from .cli import main
    return main(argv)
