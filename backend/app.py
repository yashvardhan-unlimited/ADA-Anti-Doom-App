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
from .server import PORT, create_app
from .store import Store, data_dir
from .ui import Overlay, clock

DASHBOARD_URL = f"http://127.0.0.1:{PORT}/"
POLL_SECONDS = 0.1
QUIT_WAIT_MS = 2 * 60 * 1000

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


class App:
    def __init__(self):
        self.store = Store()
        self.feed = Feed(self.store.get("shorts"))
        self.blocker = InputBlocker()
        self.view = None            # set by the watcher, None when no browser is in front
        self.cards = queue.Queue()  # filled by the watcher, one entry for each card to show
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

        if decision.block:
            self.blocker.hold(hwnd, keys=not self.reader.in_text_box())
        else:
            self.blocker.release()

        self.view = View(hwnd, page.area, rules.short_id(page.url) is not None, decision.covered)
        if decision.card:
            self.cards.put(self.view)
        if decision.covered and time.monotonic() >= self.next_pause:
            self.next_pause = time.monotonic() + 0.5
            self.media.pause(title)

    # --- Tk thread ---

    def follow(self):
        """Keep the windows in step with what the watcher sees."""
        view, now = self.view, now_ms()
        state = rules.fresh(self.feed.state, now)
        task = self.store.get("task", {}).get("title", "")
        if view and view.covered and state["locked_until"]:
            self.overlay.show_cover(view, task, state["locked_until"])
        else:
            self.overlay.hide_cover()
        if not (view and view.on_shorts):
            self.overlay.hide_card()
        while not self.cards.empty():
            card = self.cards.get()
            if view and view.on_shorts and not view.covered:
                self.overlay.show_card(card, task, state["locked_until"], rules.scrolls_left(state, now))

        if self.quit_at and (now >= self.quit_at or not state["locked_until"]):
            self.root.quit()
        self.root.after(50, self.follow)

    def close_tab(self, hwnd):
        # ADA's windows never take the focus, so the browser is still in front. If it isn't, do nothing.
        if user32.GetForegroundWindow() != hwnd:
            return
        for key, flags in [(0x11, 0), (0x57, 0), (0x57, 2), (0x11, 2)]:  # Ctrl down, W down, W up, Ctrl up
            user32.keybd_event(key, 0, flags, 0)

    def start_task(self, hwnd):
        self.overlay.hide_card()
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
        config = uvicorn.Config(create_app(self.store), host="127.0.0.1", port=PORT, log_config=None)
        server = uvicorn.Server(config)
        threading.Thread(target=server.run, daemon=True).start()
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
