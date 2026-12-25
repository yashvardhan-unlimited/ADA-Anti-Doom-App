"""Everything ADA reads from Windows: the app in front, the page in the browser, and what is playing.

Import this only on the watcher thread: comtypes sets up COM for the thread that imports it.
"""
import sys
sys.coinit_flags = 0  # lets COM work without a window loop. Must be set before comtypes is imported.

import ctypes
import re
from ctypes import wintypes
from typing import NamedTuple

import comtypes
import comtypes.client
from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)

from . import rules

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen import UIAutomationClient as UIA

BROWSERS = {"chrome.exe", "msedge.exe", "brave.exe"}
TAB_CLASSES = ("Tab", "EdgeTab", "BraveTab")
UIA_TIMEOUT_MS = 1000

# If saved UI elements go stale, UI Automation raises COMError, and comtypes raises ValueError for empty ones.
UIA_ERRORS = (comtypes.COMError, ValueError, OSError)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]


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


class Page(NamedTuple):
    tab: tuple     # identifies the browser tab
    url: str
    typed: bool    # I opened this Short by typing or pasting its link
    area: tuple    # left, top, right, bottom of the page on screen, without the browser's own bars


class BrowserReader:
    """Reads the page in a Chrome, Edge or Brave window through UI Automation."""

    def __init__(self):
        self.uia = comtypes.client.CreateObject(UIA.CUIAutomation8, interface=UIA.IUIAutomation2)
        self.uia.ConnectionTimeout = self.uia.TransactionTimeout = UIA_TIMEOUT_MS
        by = self.uia.CreatePropertyCondition
        tab_class = by(UIA.UIA_ClassNamePropertyId, TAB_CLASSES[0])
        for name in TAB_CLASSES[1:]:
            tab_class = self.uia.CreateOrCondition(tab_class, by(UIA.UIA_ClassNamePropertyId, name))
        self.is_box = by(UIA.UIA_ClassNamePropertyId, "OmniboxViewViews")
        self.is_page = by(UIA.UIA_AutomationIdPropertyId, "RootWebArea")
        self.is_front_tab = self.uia.CreateAndCondition(
            tab_class, by(UIA.UIA_SelectionItemIsSelectedPropertyId, True))
        self.is_frame = self.uia.CreateOrCondition(
            by(UIA.UIA_ClassNamePropertyId, "BrowserRootView"),
            by(UIA.UIA_ClassNamePropertyId, "BraveBrowserRootView"))
        self.privates = {}  # window -> is it an incognito window? This never changes for a window.
        self.boxes = {}   # window -> address bar. Finding an element is slow, reading it is fast.
        self.tabs = {}    # window -> selected tab
        self.typing = {}  # window -> Short ID in the address bar while I was typing there

    def _find(self, hwnd, condition):
        return self.uia.ElementFromHandle(hwnd).FindFirst(UIA.TreeScope_Descendants, condition) or None

    @staticmethod
    def _value(element):
        return str(element.GetCurrentPropertyValue(UIA.UIA_ValueValuePropertyId) or "")

    def _tab(self, hwnd):
        tab = self.tabs.get(hwnd)
        if tab is None or not tab.GetCurrentPropertyValue(UIA.UIA_SelectionItemIsSelectedPropertyId):
            tab = self.tabs[hwnd] = self._find(hwnd, self.is_front_tab)
        return tuple(tab.GetRuntimeId()) if tab else (hwnd,)  # app windows have no tabs

    def read(self, hwnd):
        """The page in this window, or None if it can't be read right now."""
        for _ in range(2):  # the second try is for when a saved element has gone stale
            try:
                return self._read(hwnd)
            except UIA_ERRORS:
                self.boxes.pop(hwnd, None)
                self.tabs.pop(hwnd, None)
        return None

    def _read(self, hwnd):
        tab = self._tab(hwnd)
        box = self.boxes.get(hwnd) or self._find(hwnd, self.is_box)
        typed = False
        if box:
            self.boxes[hwnd] = box
        if box and not box.CurrentHasKeyboardFocus:
            url = self._value(box)
            typing = self.typing.pop(hwnd, None)
            typed = bool(typing) and typing == rules.short_id(url)
        else:
            # The address bar's text freezes while I'm typing in it, so ask the page itself.
            page = self._find(hwnd, self.is_page)
            if not page:
                return None
            url = self._value(page)
            if box:
                short = rules.short_id(self._value(box))
                self.typing[hwnd] = short if short != rules.short_id(url) else None
        if self._tab(hwnd) != tab:
            return None  # I switched tabs halfway through, so the address may belong to either one
        return Page(tab, url, typed, self._area(hwnd, box))

    def _area(self, hwnd, box):
        rect = wintypes.RECT()
        # The visible frame. GetWindowRect would include invisible borders that reach into the next monitor.
        dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect))
        top = rect.top
        if box and not box.CurrentIsOffscreen:
            bar = box.CurrentBoundingRectangle
            if rect.top <= bar.top < bar.bottom < rect.bottom:  # not in full screen, where the bar is hidden
                top = bar.bottom + (bar.bottom - bar.top) // 4
        return rect.left, top, rect.right, rect.bottom

    def is_private(self, hwnd):
        """Is this an incognito, InPrivate or Private window? If I can't tell, the answer is yes."""
        # ponytail: knows the English names only. Add others if ADA is used with a browser in another language.
        if hwnd not in self.privates:
            try:
                name = self._find(hwnd, self.is_frame).CurrentName
            except (*UIA_ERRORS, AttributeError):
                return True
            self.privates[hwnd] = bool(re.search(r"\((Incognito|InPrivate|Private)\)$", name))
        return self.privates[hwnd]

    def in_text_box(self):
        try:
            kind = self.uia.GetFocusedElement().CurrentControlType
            return kind in (UIA.UIA_EditControlTypeId, UIA.UIA_ComboBoxControlTypeId)
        except UIA_ERRORS:
            return False


class Media:
    """What is playing, from the Windows media session."""

    BROWSER_APPS = ("chrome", "msedge", "brave")
    # Incognito windows hide the real title behind this one.
    # ponytail: English browsers only. In other languages an incognito Short is covered but keeps its sound.
    HIDDEN_TITLE = "A site is playing media"

    def __init__(self):
        self.manager = MediaManager.request_async().get()

    def _browser_sessions(self):
        return [session for session in self.manager.get_sessions()
                if any(name in session.source_app_user_model_id.lower() for name in self.BROWSER_APPS)]

    def channel(self, video_title):
        """Who made this video, or '' if it isn't the one playing. During an ad, Windows reports the ad."""
        for session in self._browser_sessions():
            info = session.try_get_media_properties_async().get()
            if info.title and info.title.strip() == video_title:
                return info.artist
        return ""

    def pause(self, window_title):
        """Pause this window's video, and nothing else: music and calls in other tabs carry on."""
        for session in self._browser_sessions():
            if session.get_playback_info().playback_status != PlaybackStatus.PLAYING:
                continue
            title = session.try_get_media_properties_async().get().title
            if title and (title in window_title or title == self.HIDDEN_TITLE):
                session.try_pause_async().get()
