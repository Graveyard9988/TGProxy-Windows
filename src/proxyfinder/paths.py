"""Portable data stays outside the executable's temporary extraction directory."""
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BUNDLE_ROOT = Path(getattr(sys, '_MEIPASS', PROJECT_ROOT))
APP_ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else PROJECT_ROOT
DATA_DIR = Path(os.environ.get('PROXYFINDER_DATA_DIR', str(APP_ROOT / 'data'))).resolve()

def asset(name):
    return BUNDLE_ROOT / 'assets' / name
