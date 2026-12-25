"""Swallows the wheel and the feed keys over one browser window.

Safety: the hooks exist only while hold() is being called. If the rest of ADA hangs, `until` runs out and
all input passes again. If ADA dies, Windows removes the hooks itself. Keys are only compared with
FEED_KEYS. Nothing is stored.
"""
import ctypes
import threading
import time
from ctypes import wintypes

FEED_KEYS = {0x21, 0x22, 0x26, 0x28}  # Page Up, Page Down, Up, Down
HOLD_SECONDS = 1.5

WH_KEYBOARD_LL, WH_MOUSE_LL = 13, 14
WM_KEYDOWN, WM_MOUSEWHEEL, WM_QUIT = 0x0100, 0x020A, 0x0012
GA_ROOT, VK_CONTROL = 2, 0x11

LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.WindowFromPoint.argtypes = [wintypes.POINT]
user32.WindowFromPoint.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetAsyncKeyState.restype = ctypes.c_short
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE


class InputBlocker:
    def __init__(self):
        self.hwnd = None
        self.keys = True   # False while I'm typing, so the arrow keys work in text boxes
        self.until = 0.0
        self.thread = None

    def swallows_wheel(self, over, ctrl, now):
        return over == self.hwnd and not ctrl and now < self.until

    def swallows_key(self, key, front, ctrl, now):
        return key in FEED_KEYS and self.keys and front == self.hwnd and not ctrl and now < self.until

    def hold(self, hwnd, keys):
        """Block this window for a moment. Call it again and again for as long as it should last."""
        self.hwnd, self.keys, self.until = hwnd, keys, time.monotonic() + HOLD_SECONDS
        if not self.thread:
            ready = threading.Event()
            self.thread = threading.Thread(target=self._run, args=(ready,), daemon=True)
            self.thread.start()
            ready.wait(1)

    def release(self):
        self.until = 0.0
        if self.thread:
            user32.PostThreadMessageW(self.thread.native_id, WM_QUIT, 0, 0)
            self.thread.join(1)
            self.thread = None

    def _run(self, ready):
        def ctrl():
            return user32.GetAsyncKeyState(VK_CONTROL) < 0

        def on_mouse(code, message, data):
            if code == 0 and message == WM_MOUSEWHEEL:
                point = wintypes.POINT.from_address(data)  # the event starts with the pointer position
                over = user32.GetAncestor(user32.WindowFromPoint(point), GA_ROOT)
                if self.swallows_wheel(over, ctrl(), time.monotonic()):
                    return 1
            return user32.CallNextHookEx(None, code, message, data)

        def on_key(code, message, data):
            if code == 0 and message == WM_KEYDOWN:
                key = wintypes.DWORD.from_address(data).value  # the event starts with the key code
                if self.swallows_key(key, user32.GetForegroundWindow(), ctrl(), time.monotonic()):
                    return 1
            return user32.CallNextHookEx(None, code, message, data)

        callbacks = [(WH_MOUSE_LL, HOOKPROC(on_mouse)), (WH_KEYBOARD_LL, HOOKPROC(on_key))]
        module = kernel32.GetModuleHandleW(None)
        hooks = [user32.SetWindowsHookExW(kind, callback, module, 0) for kind, callback in callbacks]
        message = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)  # makes sure release() can reach this thread
        ready.set()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            pass
        for hook in hooks:
            if hook:
                user32.UnhookWindowsHookEx(hook)
