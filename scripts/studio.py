"""Run the foundation CLI from a checkout without package installation."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from stock_video_studio.bootstrap import launch

if __name__=='__main__':
    sys.exit(launch())
