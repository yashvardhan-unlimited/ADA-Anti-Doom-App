"""Starting ADA together with Windows. Off unless I turn it on."""
import os
import sys
import winreg
from pathlib import Path

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "ADA Anti Doom App" + (" (test copy)" if os.environ.get("ADA_DATA_DIR") else "")
QUIET = "--startup"  # don't open the dashboard then


def command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" {QUIET}'
    root = Path(__file__).parents[1]
    return f'"{root / ".venv/Scripts/pythonw.exe"}" "{root / "ada.py"}" {QUIET}'


def is_on():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            return bool(winreg.QueryValueEx(key, NAME)[0])
    except OSError:
        return False


def refresh():
    """ADA may have been moved to another folder since I turned this on. A copy for testing leaves it alone."""
    if is_on() and not os.environ.get("ADA_DATA_DIR"):
        turn(True)


def turn(on):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if on:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())
        elif is_on():
            winreg.DeleteValue(key, NAME)
