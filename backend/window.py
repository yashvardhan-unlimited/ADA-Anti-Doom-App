"""ADA's own window: the dashboard in WebView2, which is part of Windows 11.

It is a process of its own (`ADA.exe --window`), so whatever happens to it, the lock keeps working.
"""
import ctypes
import logging
import subprocess
import sys
import time
import webbrowser
from ctypes import wintypes
from pathlib import Path

from . import running, themes
from .store import data_dir

FLAG = "--window"
ROOT = Path(__file__).parents[1]
ICON = ROOT / "assets" / "ada.ico"
APP_ID = "ADA.AntiDoomApp"  # the same as the shortcut's, so the taskbar shows them as one app

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
EACH = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [EACH, wintypes.LPARAM]
user32.GetPropW.argtypes = [wintypes.HWND, wintypes.LPCWSTR]
user32.GetPropW.restype = wintypes.HANDLE
user32.SetPropW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.HANDLE]
user32.IsIconic.argtypes = user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetWindowPlacement.argtypes = user32.SetWindowPlacement.argtypes = [wintypes.HWND, ctypes.c_void_p]


# --- For the rest of ADA ---

def is_ours(hwnd):
    return bool(user32.GetPropW(hwnd, APP_ID))


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def last_input():
    """When the last key or mouse input was, in Windows' own milliseconds. Windows doesn't say what it was."""
    info = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    user32.GetLastInputInfo(ctypes.byref(info))
    return info.dwTime


def mark(hwnd):
    """This window is ours too."""
    user32.SetPropW(hwnd, APP_ID, 1)


def find(url):
    """The window that shows this address, or None."""
    found = []

    def look(hwnd, _):
        if user32.GetPropW(hwnd, url):
            found.append(hwnd)
        return not found
    user32.EnumWindows(EACH(look), 0)
    return found[0] if found else None


def bring_up(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)


def show(url):
    """Bring ADA's window to the front, or open it."""
    hwnd = find(url)
    if hwnd:
        bring_up(hwnd)
        return
    program = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(ROOT / "ada.py")]
    try:
        subprocess.Popen([*program, FLAG, url])
    except OSError as error:
        logging.warning("window: %s", error)
        webbrowser.open(url)


painted = None, ""  # the window, and what its title bar wears


def paint(url, name):
    """The title bar in the colours of this theme. ADA's main program does this too, when I choose another one."""
    global painted
    hwnd = find(url)
    if hwnd and painted != (hwnd, name):
        painted = hwnd, name
        colours, light = themes.look(name), name.startswith("light")
        red, green, blue = bytes.fromhex(colours["side" if light else "rail"][1:])
        for what, value in ((20, not light), (35, blue << 16 | green << 8 | red)):  # DWMWA_USE_IMMERSIVE_DARK_MODE and DWMWA_CAPTION_COLOR
            ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(hwnd), what, ctypes.byref(ctypes.c_int(value)), 4)


def close(url):
    hwnd = find(url)
    if hwnd:
        user32.PostMessageW(hwnd, 0x10, 0, 0)  # WM_CLOSE


# --- The window's own process ---

def run(url):
    """Show the window until I close it."""
    for _ in range(100):
        only_one = kernel32.CreateMutexW(None, False, "ADA window " + url.rstrip("/").rpartition(":")[2])
        if ctypes.get_last_error() != 183:
            break
        kernel32.CloseHandle(only_one)  # another one is still opening, or still closing
        hwnd = find(url)
        if hwnd:
            return bring_up(hwnd)
        time.sleep(0.1)
    else:
        return
    try:
        _run(url)
    except Exception as error:  # no WebView2 or .NET: a browser can show the same page
        logging.warning("window: %s: %s", type(error).__name__, error)
        webbrowser.open(url)


def _run(url):
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    import webview
    from webview.platforms import winforms
    if not winforms.is_chromium:
        raise RuntimeError("WebView2 is missing")

    wears = (running.ask(url.rstrip("/").rpartition(":")[2]) or {}).get("theme", "classic-green")
    webview.settings["ALLOW_DOWNLOADS"] = True  # "Save a backup" asks where to put it
    window = webview.create_window("ADA", url, width=1280, height=860, min_size=(420, 560),
                                   background_color=themes.look(wears)["bg"], text_select=True)
    place = data_dir() / "window.place"  # where I left it, as Windows describes it
    handle = lambda: window.native.Handle.ToInt32()

    def prepare():
        hwnd = handle()
        for name in (url, APP_ID):
            user32.SetPropW(hwnd, name, 1)
        paint(url, wears)
        try:
            saved = place.read_bytes()
        except OSError:
            return
        if len(saved) == 44:
            user32.SetWindowPlacement(hwnd, saved)  # Windows moves it if that screen is gone

    def remember():
        now = ctypes.create_string_buffer(44)
        ctypes.memmove(now, ctypes.byref(wintypes.UINT(44)), 4)
        if user32.GetWindowPlacement(handle(), now):
            if now.raw[8] == 2:  # minimised: next time as before
                now[8] = 1
            place.write_bytes(now.raw)

    window.events.before_show += prepare
    window.events.closing += remember
    # Its folder keeps my answer about the microphone. The API's replies are never stored there.
    webview.start(gui="edgechromium", private_mode=False, storage_path=str(data_dir() / "window"), icon=str(ICON))
