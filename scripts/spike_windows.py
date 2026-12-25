"""Step 0: can Windows tell us which Short is open, and can we block scrolling on it?

    python scripts/spike_windows.py           print what ADA can see, once per second
    python scripts/spike_windows.py --block   also block the mouse wheel for 10 seconds on a Shorts page

Press Ctrl+C to stop. Nothing is saved or sent anywhere.
"""
import sys
sys.coinit_flags = 0  # must be set before importing comtypes: lets COM work without a window loop

import ctypes
import re
import threading
import time
import winsound
from ctypes import wintypes

import comtypes
import comtypes.client
from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen import UIAutomationClient as UIA

BROWSERS = {"chrome.exe", "msedge.exe", "brave.exe"}
POLL_SECONDS = 0.1
BLOCK_SECONDS = 10

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels at any display scaling


# --- Which app is in front ---

user32.GetForegroundWindow.restype = wintypes.HWND
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]


def front_window():
    """(window handle, program name, window title) of the app in front."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None, "", ""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    path = ctypes.create_unicode_buffer(1024)
    size = wintypes.DWORD(len(path))
    process = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if process:
        kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size))
        kernel32.CloseHandle(process)
    title = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, title, len(title))
    return hwnd, path.value.rsplit("\\", 1)[-1].lower(), title.value


# --- Which page is open ---

class AddressBar:
    """Reads the address bar of Chrome, Edge and Brave through UI Automation."""

    def __init__(self):
        self.uia = comtypes.client.CreateObject(UIA.CUIAutomation, interface=UIA.IUIAutomation)
        self.boxes = {}  # window handle -> address bar element. Finding it is slow, reading it is fast.
        self.last = {}   # window handle -> (url, window title)

    def find(self, hwnd):
        # Look only at the browser's own buttons and bars, never inside the web page (a Document).
        walker = self.uia.RawViewWalker
        stack = [self.uia.ElementFromHandle(hwnd)]
        while stack:
            element = stack.pop()
            if element.CurrentControlType == UIA.UIA_DocumentControlTypeId:
                continue
            if (element.CurrentControlType == UIA.UIA_EditControlTypeId
                    and "Omnibox" in element.CurrentClassName):
                return element
            child = walker.GetFirstChildElement(element)
            while child:
                stack.append(child)
                child = walker.GetNextSiblingElement(child)
        return None

    def read(self, hwnd, title):
        """(url, how we got it)"""
        for _ in range(2):  # the second try is for when the saved element has gone stale
            try:
                box = self.boxes.get(hwnd) or self.find(hwnd)
                if not box:
                    break
                self.boxes[hwnd] = box
                if box.CurrentHasKeyboardFocus:
                    return self.last.get(hwnd, ("", ""))[0], "typing in address bar, kept last"
                pattern = box.GetCurrentPattern(UIA.UIA_ValuePatternId)
                url = pattern.QueryInterface(UIA.IUIAutomationValuePattern).CurrentValue
                if url:
                    self.last[hwnd] = (url, title)
                    return url, "address bar"
                break
            except comtypes.COMError:
                self.boxes.pop(hwnd, None)
        url, old_title = self.last.get(hwnd, ("", ""))
        if url and title == old_title:
            return url, "hidden, kept last"
        return "", "NOT FOUND"


def short_id(url):
    match = re.match(r"(?:https?://)?(?:www\.|m\.)?youtube\.com/shorts/([\w-]+)", url)
    return match and match[1]


# --- What is playing ---

def media_sessions(manager):
    lines = []
    for session in manager.get_sessions():
        try:
            info = session.try_get_media_properties_async().get()
            status = PlaybackStatus(session.get_playback_info().playback_status).name.lower()
            lines.append(f"{status}: {info.title!r} by {info.artist!r} ({session.source_app_user_model_id})")
        except OSError as error:
            lines.append(f"could not read ({error})")
    return lines or ["nothing"]


# --- Blocking the wheel ---

LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.WindowFromPoint.argtypes = [wintypes.POINT]
user32.WindowFromPoint.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

WH_MOUSE_LL, WM_MOUSEWHEEL, WM_QUIT, GA_ROOT = 14, 0x020A, 0x0012, 2


class WheelBlock:
    """Swallows the wheel over one window. Windows removes the hook by itself if this program dies."""

    def __init__(self, hwnd):
        self.hwnd = hwnd
        self.blocked = 0
        self.slowest = 0.0
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()
        self.ready.wait(2)

    def run(self):
        def on_mouse(code, message, data):
            if code != 0 or message != WM_MOUSEWHEEL:
                return user32.CallNextHookEx(None, code, message, data)
            start = time.perf_counter()
            point = wintypes.POINT.from_address(data)  # the event data starts with the cursor position
            over = user32.GetAncestor(user32.WindowFromPoint(point), GA_ROOT)
            self.slowest = max(self.slowest, time.perf_counter() - start)
            if over != self.hwnd:
                return user32.CallNextHookEx(None, code, message, data)
            self.blocked += 1
            return 1

        callback = HOOKPROC(on_mouse)
        hook = user32.SetWindowsHookExW(WH_MOUSE_LL, callback, kernel32.GetModuleHandleW(None), 0)
        if not hook:
            print("Could not install the hook, error", ctypes.get_last_error())
        self.ready.set()
        message = wintypes.MSG()
        while hook and user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            pass
        user32.UnhookWindowsHookEx(hook)

    def stop(self):
        user32.PostThreadMessageW(self.thread.native_id, WM_QUIT, 0, 0)
        self.thread.join(2)


# --- Main loop ---

def main():
    sys.stdout.reconfigure(errors="replace")  # video titles can hold characters the terminal can't show
    want_block = "--block" in sys.argv
    bar = AddressBar()
    manager = MediaManager.request_async().get()
    say = lambda text: print(time.strftime("%H:%M:%S"), text, flush=True)
    say("Watching. Press Ctrl+C to stop."
        + (" The wheel will be blocked once you have been on a Shorts page for 3 seconds." if want_block else ""))

    last_short = None
    shorts_seen = 0
    slowest_read = 0.0
    next_print = 0.0
    on_shorts_since = None
    block = None
    block_end = None
    blocked = 0
    changes_while_blocked = 0

    def stop_block():
        nonlocal block, blocked
        if block:
            block.stop()
            blocked += block.blocked
            say(f"  hook removed (slowest check {block.slowest * 1000:.2f} ms)")
            block = None

    try:
        while True:
            now = time.monotonic()
            hwnd, app, title = front_window()
            url, source = "", "not a browser"
            if app in BROWSERS:
                start = time.perf_counter()
                url, source = bar.read(hwnd, title)
                slowest_read = max(slowest_read, time.perf_counter() - start)
            short = short_id(url)

            if short and short != last_short:
                shorts_seen += 1
                changes_while_blocked += block is not None
                say(f"  SHORT #{shorts_seen}: {short}")
                last_short = short

            if want_block:
                on_shorts_since = (on_shorts_since or now) if short else None
                if on_shorts_since and block_end is None and now - on_shorts_since >= 3:
                    block = WheelBlock(hwnd)  # install first, then announce, so nothing slips through
                    block_end = now + BLOCK_SECONDS
                    say(f">>> BLOCKING THE WHEEL FOR {BLOCK_SECONDS} SECONDS. Try to scroll now.")
                    winsound.Beep(880, 150)
                running = block_end is not None and now < block_end
                if block and (not running or not short or block.hwnd != hwnd):
                    stop_block()
                if running and short and not block:
                    block = WheelBlock(hwnd)
                if block_end is not None and not running:
                    say(f">>> BLOCK OVER. Wheel events blocked: {blocked}. "
                        f"Video changes while blocked: {changes_while_blocked}. The wheel works again.")
                    winsound.Beep(440, 300)
                    want_block = False

            if now >= next_print:
                next_print = now + 1
                say(f"{app} | {title!r}\n         url:   {url or '-'} [{source}, slowest read {slowest_read * 1000:.0f} ms]")
                for line in media_sessions(manager):
                    print("         media:", line, flush=True)
                slowest_read = 0.0

            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        stop_block()


if __name__ == "__main__":
    main()
