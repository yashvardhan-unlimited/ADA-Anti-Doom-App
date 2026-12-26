"""ADA's own window: the dashboard in Chrome, Edge or Brave, without tabs or an address bar."""
import ctypes
import logging
import subprocess
import webbrowser
import winreg
from ctypes import wintypes
from pathlib import Path

BROWSERS = ("chrome.exe", "msedge.exe", "brave.exe")
TITLE = "ADA"  # the <title> of the dashboard. In a normal tab, the browser adds its own name to it.

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.IsIconic.argtypes = user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]


def _registry(root, path, name=""):
    try:
        with winreg.OpenKey(root, path) as key:
            return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return ""


def browser():
    """The path of my own browser if it can show a page as an app, or else Edge, which every Windows 11 has."""
    mine = _registry(winreg.HKEY_CURRENT_USER,
                     r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice", "ProgId")
    command = _registry(winreg.HKEY_CLASSES_ROOT, rf"{mine}\shell\open\command") if mine else ""
    paths = [command.split('"')[1] if command.startswith('"') else "",
             _registry(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe")]
    return next((p for p in paths if Path(p).name.lower() in BROWSERS and Path(p).exists()), None)


def show(url):
    """Bring ADA's window to the front, or open it."""
    try:
        open_already = user32.FindWindowW("Chrome_WidgetWin_1", TITLE)
        if open_already:
            if user32.IsIconic(open_already):
                user32.ShowWindow(open_already, 9)  # SW_RESTORE
            user32.SetForegroundWindow(open_already)
            return
        path = browser()
        if path:
            subprocess.Popen([path, f"--app={url}", "--window-size=1240,900", "--no-first-run"])
            return
    except OSError as error:
        logging.warning("window: %s", error)
    webbrowser.open(url)
