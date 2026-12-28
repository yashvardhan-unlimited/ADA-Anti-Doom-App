"""Everything ADA reads from Windows: the app in front, the page in the browser, and what is playing.

Import this only on the watcher thread: comtypes sets up COM for the thread that imports it.
"""
import sys
sys.coinit_flags = 0  # lets COM work without a window loop. Must be set before comtypes is imported.

import ctypes
import os
import re
import time
from ctypes import wintypes
from datetime import datetime, timezone
from typing import NamedTuple

import comtypes
import comtypes.client
from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)

from . import rules
from .running import program_name
from .window import last_input

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen import UIAutomationClient as UIA

BROWSERS = {"chrome.exe", "msedge.exe", "brave.exe"}
TAB_CLASSES = ("Tab", "EdgeTab", "BraveTab")
CLOSE_CLASSES = ("TabCloseButton", "EdgeTabCloseButton")
NEW_TAB_CLASSES = ("TabStripControlButton", "EdgeNewTabButton", "BraveNewTabButton", "NewTabButton")
UIA_TIMEOUT_MS = 1000

# If saved UI elements go stale, UI Automation raises COMError, and comtypes raises ValueError for empty ones.
UIA_ERRORS = (comtypes.COMError, ValueError, OSError)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
user32.GetForegroundWindow.restype = wintypes.HWND
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
kernel32.GetTickCount.restype = wintypes.DWORD
user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowExW.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]


def front_window():
    """(window handle, program name, window title) of the app in front."""
    return about(user32.GetForegroundWindow())


def about(hwnd):
    """The same for any window."""
    if not hwnd or not user32.IsWindow(hwnd):
        return None, "", ""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    app = program_name(pid.value)
    if app == "applicationframehost.exe":  # the frame around Store apps. The app itself is a window inside it.
        inner = user32.FindWindowExW(hwnd, None, "Windows.UI.Core.CoreWindow", None)
        if inner:
            user32.GetWindowThreadProcessId(inner, ctypes.byref(pid))
            app = program_name(pid.value)
    title = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, title, len(title))
    return hwnd, app, title.value


def window_area(hwnd):
    """The visible frame. GetWindowRect would include invisible borders that reach into the next monitor."""
    rect = wintypes.RECT()
    dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect))
    return rect.left, rect.top, rect.right, rect.bottom


KEYS = {"up": (0x26, 0x01480001), "down": (0x28, 0x01500001)}  # the key, and what Windows tells about its press


def send_key(hwnd, name):
    """One key for this window only. It isn't real input, so it can't end up in another app."""
    key, details = KEYS[name]
    user32.PostMessageW(hwnd, 0x0100, key, details)
    user32.PostMessageW(hwnd, 0x0101, key, details | 0xC0000000)


def idle_seconds():
    """How long ago the last key or mouse input was."""
    return ((kernel32.GetTickCount() - last_input()) & 0xFFFFFFFF) / 1000  # the counter wraps after 49 days


class PowerStatus(ctypes.Structure):
    _fields_ = [("plugged", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("percent", ctypes.c_ubyte), ("saver", ctypes.c_ubyte),
                ("left", wintypes.DWORD), ("full", wintypes.DWORD)]


def power():
    """(is it plugged in, percent), or (None, None) without a battery."""
    now = PowerStatus()
    if not kernel32.GetSystemPowerStatus(ctypes.byref(now)) or now.plugged > 1 or now.percent > 100:
        return None, None
    return now.plugged == 1, now.percent


# --- Who hears the microphone. Windows' sound system knows (Core Audio). ADA only reads its list and never opens a microphone for this. ---

def _skip(count):
    return [comtypes.COMMETHOD([], comtypes.HRESULT, f"unused{n}") for n in range(count)]  # methods that ADA doesn't need, in their place


def _gives(name, kind, *more):
    return comtypes.COMMETHOD([], comtypes.HRESULT, name, *more, (["out"], ctypes.POINTER(kind)))


class SoundSession(comtypes.IUnknown):
    _iid_ = comtypes.GUID("{BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D}")  # IAudioSessionControl2
    _methods_ = [_gives("GetState", ctypes.c_int), *_skip(10), _gives("GetProcessId", wintypes.DWORD)]


class SoundSessions(comtypes.IUnknown):
    _iid_ = comtypes.GUID("{E2F5BB11-0570-40CA-ACDD-3AA01277DEE8}")  # IAudioSessionEnumerator
    _methods_ = [_gives("GetCount", ctypes.c_int), _gives("GetSession", ctypes.POINTER(comtypes.IUnknown), (["in"], ctypes.c_int))]


class SoundManager(comtypes.IUnknown):
    _iid_ = comtypes.GUID("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}")  # IAudioSessionManager2
    _methods_ = [*_skip(2), _gives("GetSessionEnumerator", ctypes.POINTER(SoundSessions))]


class SoundDevice(comtypes.IUnknown):
    _iid_ = comtypes.GUID("{D666063F-1587-4E43-81F1-B948E807363F}")  # IMMDevice
    _methods_ = [_gives("Activate", ctypes.POINTER(comtypes.IUnknown), (["in"], ctypes.POINTER(comtypes.GUID)), (["in"], wintypes.DWORD), (["in"], ctypes.c_void_p))]


class SoundDevices(comtypes.IUnknown):
    _iid_ = comtypes.GUID("{0BD7A1BE-7A1A-44DB-8397-CC5392387B5E}")  # IMMDeviceCollection
    _methods_ = [_gives("GetCount", wintypes.UINT), _gives("Item", ctypes.POINTER(SoundDevice), (["in"], wintypes.UINT))]


class SoundSystem(comtypes.IUnknown):
    _iid_ = comtypes.GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")  # IMMDeviceEnumerator
    _methods_ = [_gives("EnumAudioEndpoints", ctypes.POINTER(SoundDevices), (["in"], ctypes.c_int), (["in"], wintypes.DWORD))]


def listeners(flow=1):
    """The names of the other programs that use a microphone right now. flow 0: the speakers, only to try this out."""
    system = comtypes.CoCreateInstance(comtypes.GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), interface=SoundSystem)
    devices, found = system.EnumAudioEndpoints(flow, 1), set()  # 1: those that are plugged in
    for n in range(devices.GetCount()):
        sessions = devices.Item(n).Activate(ctypes.byref(SoundManager._iid_), 23, None).QueryInterface(SoundManager).GetSessionEnumerator()
        for k in range(sessions.GetCount()):
            session = sessions.GetSession(k).QueryInterface(SoundSession)
            if session.GetState() == 1 and session.GetProcessId() not in (0, os.getpid()):  # 1: it runs. 0: Windows' own sounds
                found.add(program_name(session.GetProcessId()))
    return found


class Page(NamedTuple):
    tab: tuple     # identifies the browser tab
    url: str
    typed: bool    # I opened this Short by typing or pasting its link
    area: tuple    # left, top, right, bottom of the page on screen, without the browser's own bars


def private_name(name):
    """Is this the name of an incognito window? Only those have something in brackets after the browser's own name.

    The word itself depends on the language: "Google Chrome (Incognito)", "Google Chrome (गुप्त)".
    """
    return bool(re.search(r"(Chrome|Edge|Brave)\s*\([^()]+\)$", name))


def pick_reel(shapes, page):
    """The Reel among the areas on a page: the largest upright one that is mostly in view. Else the middle of the page.

    Instagram gives its videos no name that ADA could look for."""
    left, top, right, bottom = page
    height, best = bottom - top, None
    for x1, y1, x2, y2 in shapes:
        w, h = x2 - x1, y2 - y1
        inside = min(y2, bottom) - max(y1, top)
        if h >= height * 0.4 and 0.45 <= w / h <= 0.72 and inside > h / 2 and left <= x1 and x2 <= right:
            if not best or w * h > (best[2] - best[0]) * (best[3] - best[1]):
                best = x1, y1, x2, y2
    if best:
        return best[0], max(best[1], top), best[2], min(best[3], bottom)
    half, middle = min(height * 3 // 4, right - left) // 2, (left + right) // 2
    return middle - half, top, middle + half, bottom


class BrowserReader:
    """Reads the page in a Chrome, Edge or Brave window through UI Automation."""

    def __init__(self):
        self.uia = comtypes.client.CreateObject(UIA.CUIAutomation8, interface=UIA.IUIAutomation2)
        self.uia.ConnectionTimeout = self.uia.TransactionTimeout = UIA_TIMEOUT_MS
        by = self.uia.CreatePropertyCondition

        def any_class(names):
            found = by(UIA.UIA_ClassNamePropertyId, names[0])
            for name in names[1:]:
                found = self.uia.CreateOrCondition(found, by(UIA.UIA_ClassNamePropertyId, name))
            return found
        self.is_tab, self.is_close, self.is_new_tab = map(any_class, (TAB_CLASSES, CLOSE_CLASSES, NEW_TAB_CLASSES))
        # Chrome calls a video a group. Reading all their places at once is much faster than one by one.
        self.is_group = by(UIA.UIA_ControlTypePropertyId, UIA.UIA_GroupControlTypeId)
        self.with_area = self.uia.CreateCacheRequest()
        self.with_area.AddProperty(UIA.UIA_BoundingRectanglePropertyId)
        self.reel = 0.0, None  # when ADA last looked for the Reel, and where it was
        self.is_player = by(UIA.UIA_AutomationIdPropertyId, "shorts-player")
        self.is_box = by(UIA.UIA_ClassNamePropertyId, "OmniboxViewViews")
        self.is_page = by(UIA.UIA_AutomationIdPropertyId, "RootWebArea")
        self.is_front_tab = self.uia.CreateAndCondition(
            self.is_tab, by(UIA.UIA_SelectionItemIsSelectedPropertyId, True))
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
        left, top, right, bottom = window_area(hwnd)
        if box and not box.CurrentIsOffscreen:
            bar = box.CurrentBoundingRectangle
            if top <= bar.top < bar.bottom < bottom:  # not in full screen, where the bar is hidden
                top = bar.bottom + (bar.bottom - bar.top) // 4
        return left, top, right, bottom

    def player_area(self, hwnd):
        """Where the Short is on screen, or None."""
        try:
            player = self._find(hwnd, self.is_player)
            area = player.CurrentBoundingRectangle if player else None
        except UIA_ERRORS:
            return None
        if not area or area.right - area.left < 50 or area.bottom - area.top < 50:
            return None
        return area.left, area.top, area.right, area.bottom

    def reel_area(self, hwnd, page_area):
        """Where the Reel is on screen. Never the whole page, so Instagram's menu stays usable."""
        looked, area = self.reel
        if time.monotonic() - looked >= 0.5:
            shapes = []
            try:
                page = self._find(hwnd, self.is_page)
                found = page and page.FindAllBuildCache(UIA.TreeScope_Descendants, self.is_group, self.with_area)
                for n in range(found.Length if found else 0):
                    box = found.GetElement(n).CachedBoundingRectangle
                    shapes.append((box.left, box.top, box.right, box.bottom))
            except UIA_ERRORS:
                pass
            area = pick_reel([shape for shape in shapes if shape[3] > shape[1]], page_area)
            self.reel = time.monotonic(), area
        return area

    def close_tab(self, hwnd):
        """Close the tab in front, but never the window: the only tab makes room for an empty one. Returns if it did."""
        def press(element):
            element.GetCurrentPattern(UIA.UIA_InvokePatternId).QueryInterface(UIA.IUIAutomationInvokePattern).Invoke()

        def tabs():
            return self.uia.ElementFromHandle(hwnd).FindAll(UIA.TreeScope_Descendants, self.is_tab).Length

        def wait(done):
            for _ in range(8):
                if done():
                    return True
                time.sleep(0.05)
            return False
        try:
            tab = self._find(hwnd, self.is_front_tab)
            close = tab and tab.FindFirst(UIA.TreeScope_Descendants, self.is_close)
            if not close:
                return False
            if tabs() < 2:
                new = self._find(hwnd, self.is_new_tab)
                if new:
                    press(new)
                    wait(lambda: tabs() > 1)
            before = tabs()
            if before < 2:
                return False  # closing it would close the window
            for _ in range(5):  # right after a new tab opens, the browser ignores the first press
                press(close)
                if wait(lambda: tabs() < before):
                    break
            return True
        except UIA_ERRORS:
            return False

    def is_private(self, hwnd):
        """Is this an incognito, InPrivate or Private window? If I can't tell, the answer is yes."""
        if hwnd not in self.privates:
            try:
                name = self._find(hwnd, self.is_frame).CurrentName
            except (*UIA_ERRORS, AttributeError):
                return True
            self.privates[hwnd] = private_name(name)
        return self.privates[hwnd]

    def in_text_box(self):
        try:
            kind = self.uia.GetFocusedElement().CurrentControlType
            return kind in (UIA.UIA_EditControlTypeId, UIA.UIA_ComboBoxControlTypeId)
        except UIA_ERRORS:
            return False


def start_com():
    """For each new thread that uses this file. Importing it does so only for the first one."""
    comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)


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

    def progress(self, video_title):
        """(is it playing, seconds into the video or None, has it finished)"""
        for session in self._browser_sessions():
            title = session.try_get_media_properties_async().get().title
            if not title or title.strip() != video_title:
                continue
            playing = session.get_playback_info().playback_status == PlaybackStatus.PLAYING
            times = session.get_timeline_properties()
            position, length = times.position.total_seconds(), times.end_time.total_seconds()
            if playing:  # Windows hears the position only now and then, so add the time since
                position += (datetime.now(timezone.utc) - times.last_updated_time).total_seconds()
            return playing, position, length > 0 and position >= length - 10
        return False, None, False

    def _of(self, app):
        """What this program plays. "vlc.exe" -> its sessions"""
        name = app.removesuffix(".exe").lower()
        return [session for session in self.manager.get_sessions() if name in session.source_app_user_model_id.lower()]

    def plays(self, app):
        return any(session.get_playback_info().playback_status == PlaybackStatus.PLAYING for session in self._of(app))

    def music(self, front, music_app):
        """Does music play? That is, anything behind the program in front, or that one too if it is for music.

        Only which program it is and if it plays: no titles, and nobody listens to the sound."""
        name = front.removesuffix(".exe").lower()
        return any(session.get_playback_info().playback_status == PlaybackStatus.PLAYING
                   and (music_app or not name or name not in session.source_app_user_model_id.lower()) for session in self.manager.get_sessions())

    def pause_app(self, app):
        for session in self._of(app):
            if session.get_playback_info().playback_status == PlaybackStatus.PLAYING:
                session.try_pause_async().get()

    def pause(self, window_title):
        """Pause this window's video, and nothing else: music and calls in other tabs carry on."""
        for session in self._browser_sessions():
            if session.get_playback_info().playback_status != PlaybackStatus.PLAYING:
                continue
            title = session.try_get_media_properties_async().get().title
            if title and (title in window_title or title == self.HIDDEN_TITLE):
                session.try_pause_async().get()
