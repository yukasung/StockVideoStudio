"""Module entry point for environments where src is already on sys.path."""
from .bootstrap import launch

raise SystemExit(launch())
