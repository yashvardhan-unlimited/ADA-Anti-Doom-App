"""ADA for Windows: starts everything and connects the parts.

Threads: Tk (this file's run), the watcher, the web server, the tray icon, and the input hooks when locked.
"""
import ctypes
import logging
import queue
import threading
import time
import tkinter as tk
import webbrowser
from ctypes import wintypes
from typing import NamedTuple

import pystray
import uvicorn
from PIL import Image, ImageDraw, ImageFont

from . import rules
from .blocker import InputBlocker
from .feed import Feed
from .server import PORT, create_app, get_settings
from .store import Store, data_dir
from .ui import Overlay, clock, next_line
from .videos import DISTRACTION, UNSURE, Judge, clean_title, video_id
from .voice import Voice, line

DASHBOARD_URL = f"http://127.0.0.1:{PORT}/"
POLL_SECONDS = 0.1
QUIT_WAIT_MS = 2 * 60 * 1000
CARD_SECONDS = 5
QUESTION_SECONDS = 12  # a question needs longer than a notice

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetForegroundWindow.restype = wintypes.HWND
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


def now_ms():
    return int(time.time() * 1000)


class View(NamedTuple):
    """What the watcher sees right now, for the windows to follow."""
    hwnd: int
    area: tuple
    on_shorts: bool
    covered: bool
    video: str     # the YouTube video or Short on screen, or None
    title: str     # its title


SHORTS = "shorts"  # the card for entering Shorts and for the lock. The others are named after their label.


class App:
    def __init__(self):
        self.store = Store()
        self.feed = Feed(self.store.get("shorts"))
        self.blocker = InputBlocker()
        self.view = None            # set by the watcher, None when no browser is in front
        self.cards = queue.Queue()  # filled by the watcher: (kind, view)
        self.card_shown = None      # the (kind, view) on screen, or the last one that was
        self.judge = Judge(self.store)
        self.voice = Voice(data_dir() / "audio")
        self.quit_at = None
        self.stopping = threading.Event()

    # --- Watcher thread ---

    def watch(self):
        from . import windows  # imported here so that COM belongs to this thread
        self.windows = windows
        self.reader = windows.BrowserReader()
        self.media = windows.Media()
        self.next_pause = 0.0
        while not self.stopping.wait(POLL_SECONDS):
            try:
                self.look()
            except Exception:
                logging.exception("watcher")
                self.view = None
                self.blocker.release()
                self.stopping.wait(1)
        self.blocker.release()

    def look(self):
        hwnd, app, title = self.windows.front_window()
        page = self.reader.read(hwnd) if app in self.windows.BROWSERS else None
        if not page:
            self.view = None
            self.blocker.release()
            return

        before = self.feed.state
        decision = self.feed.see(page.tab, page.url, now_ms(), page.typed)
        if self.feed.state is not before:
            self.store.set("shorts", self.feed.state)
            if decision.locked:
                self.speak(self.voice.say)

        if decision.block:
            self.blocker.hold(hwnd, keys=not self.reader.in_text_box())
        else:
            self.blocker.release()

        on_shorts = rules.short_id(page.url) is not None
        self.view = View(hwnd, page.area, on_shorts, decision.covered, video_id(page.url), clean_title(title))
        if decision.card:
            self.cards.put((SHORTS, self.view))
        card = self.judge_video(page.tab, self.view, decision.direct)
        if card:
            self.cards.put((card, self.view))
        if decision.covered and time.monotonic() >= self.next_pause:
            self.next_pause = time.monotonic() + 0.5
            self.media.pause(title)

    def judge_video(self, tab, view, direct):
        """Check the video with Prism if it should be checked. Returns the card to show, or None."""
        wanted = view.video and not view.covered and (direct or not view.on_shorts)
        if not wanted or self.reader.is_private(view.hwnd):  # incognito titles never leave this laptop
            self.judge.leave(tab)
            return None
        return self.judge.see(tab, view.video, view.title, lambda: self.media.channel(view.title),
                              self.task_title(), time.monotonic())

    # --- Any thread ---

    def task_title(self):
        return self.store.get("task", {}).get("title", "")

    def speak(self, how):
        """how = self.voice.say, or self.voice.prepare to have the line ready before it is needed."""
        settings = get_settings(self.store)
        if settings["voice"]:
            how(*line(settings, self.task_title()))

    # --- Tk thread ---

    def follow(self):
        """Keep the windows in step with what the watcher sees."""
        view, now = self.view, now_ms()
        state = rules.fresh(self.feed.state, now)
        task = self.task_title()
        if view and view.covered and state["locked_until"]:
            self.overlay.show_cover(view, task, state["locked_until"])
        else:
            self.overlay.hide_cover()
        if self.card_shown and not self.still_there(*self.card_shown):
            self.overlay.hide_card()
        while not self.cards.empty():
            card = self.cards.get()
            if self.still_there(*card):
                self.card_shown = card
                self.show_card(*card, task, state)

        if self.quit_at and (now >= self.quit_at or not state["locked_until"]):
            self.root.quit()
        self.root.after(50, self.follow)

    def still_there(self, kind, then):
        """Am I still on the page that this card is about?"""
        now = self.view
        if not now or now.hwnd != then.hwnd or now.covered:
            return False
        return now.on_shorts if kind == SHORTS else now.video == then.video

    def show_card(self, kind, view, task, state):
        start = ("Start task", lambda: self.start_task(view.hwnd))
        study = lambda: self.judge.correct(view.video, True)
        distraction = lambda: self.judge.correct(view.video, False)
        if kind == DISTRACTION:
            self.overlay.show_card(view, "This looks like a distraction", view.title, next_line(task),
                                   [start, ("This is for study", study)], CARD_SECONDS)
        elif kind == UNSURE:
            self.overlay.show_card(view, "Is this for study?", view.title, "I'll remember your answer.",
                                   [("Yes, study", study), ("No", distraction)], QUESTION_SECONDS)
        else:
            left = rules.scrolls_left(state, now_ms())
            if state["locked_until"]:
                title, detail = "Feed locked", f"The Shorts feed opens again at {clock(state['locked_until'])}."
            else:
                title, detail = "ADA here", f"You have {left} {'scroll' if left == 1 else 'scrolls'} left."
            self.overlay.show_card(view, title, detail, next_line(task),
                                   [start, ("I need this video", lambda: None)], CARD_SECONDS)

    def close_tab(self, hwnd):
        # ADA's windows never take the focus, so the browser is still in front. If it isn't, do nothing.
        if user32.GetForegroundWindow() != hwnd:
            return
        for key, flags in [(0x11, 0), (0x57, 0), (0x57, 2), (0x11, 2)]:  # Ctrl down, W down, W up, Ctrl up
            user32.keybd_event(key, 0, flags, 0)

    def start_task(self, hwnd):
        self.close_tab(hwnd)
        link = rules.clean_link(self.store.get("task", {}).get("link"))
        if link:
            self.root.after(400, webbrowser.open, link)  # after the tab has closed, or Ctrl+W could hit the new one

    # --- Tray thread ---

    def status(self, _item=None):
        state = rules.fresh(self.feed.state, now_ms())
        if state["locked_until"]:
            return f"Feed locked until {clock(state['locked_until'])}"
        left = rules.LIMIT - state["scrolls"]
        return f"{left} {'scroll' if left == 1 else 'scrolls'} left"

    def quit_text(self, _item):
        if self.quit_at:
            return f"Quitting at {clock(self.quit_at)}"
        return "Quit (takes 2 minutes while locked)" if rules.is_locked(self.feed.state, now_ms()) else "Quit"

    def ask_to_quit(self, icon, _item):
        self.quit_at = self.quit_at or now_ms() + QUIT_WAIT_MS  # follow() quits at once if the feed isn't locked
        icon.update_menu()

    def draw_icon(self):
        locked = rules.is_locked(self.feed.state, now_ms())
        image = Image.new("RGBA", (64, 64))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((0, 0, 63, 63), 14, fill="#333e48" if locked else "#ffb84d")
        draw.text((32, 32), str(rules.scrolls_left(self.feed.state, now_ms())), anchor="mm",
                  fill="#f3f6f8" if locked else "#241700", font=ImageFont.truetype("segoeuib.ttf", 48))
        return image

    def run_tray(self, icon):
        icon.visible = True
        shown = None
        while not self.stopping.wait(1):
            text = self.status()
            if text != shown:
                shown = text
                icon.icon, icon.title = self.draw_icon(), f"ADA: {text}"
                icon.update_menu()

    # --- Start and stop ---

    def run(self):
        config = uvicorn.Config(create_app(self.store, on_change=lambda: self.speak(self.voice.prepare)), host="127.0.0.1", port=PORT, log_config=None)
        server = uvicorn.Server(config)
        threading.Thread(target=server.run, daemon=True).start()
        self.speak(self.voice.prepare)
        watcher = threading.Thread(target=self.watch, daemon=True)
        watcher.start()
        icon = pystray.Icon("ADA", self.draw_icon(), "ADA", pystray.Menu(
            pystray.MenuItem(self.status, None, enabled=False),
            pystray.MenuItem("Open dashboard", lambda: webbrowser.open(DASHBOARD_URL), default=True),
            pystray.MenuItem(self.quit_text, self.ask_to_quit)))
        icon.run_detached(self.run_tray)

        self.root = tk.Tk()
        self.root.withdraw()
        self.overlay = Overlay(self.root, self.start_task, self.close_tab)
        self.follow()
        try:
            self.root.mainloop()
        finally:
            self.stopping.set()
            watcher.join(3)
            icon.stop()
            server.should_exit = True


def main():
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels at any display scaling
    kernel32.CreateMutexW(None, False, "ADA-Anti-Doom-App")
    if ctypes.get_last_error() == 183:  # ADA is already running
        webbrowser.open(DASHBOARD_URL)
        return
    folder = data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=folder / "ada.log", level=logging.WARNING,
                        format="%(asctime)s %(levelname)s %(message)s")
    App().run()
