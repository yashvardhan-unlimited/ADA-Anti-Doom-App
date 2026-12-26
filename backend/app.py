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
from logging.handlers import RotatingFileHandler
from typing import NamedTuple

import pystray
import uvicorn
from PIL import Image, ImageDraw, ImageFont

from . import rules, sarvam, startup, window
from .blocker import InputBlocker
from .cards import DISTRACTION, ENTRY, GROUP, KEEP, LOCK, NOTICE, NUDGE, QUESTION, REMINDER, UNSURE, Card, Deck
from .feed import Decision, Feed
from .focus.groups import site_of
from .focus.tracker import Tracker, position_text
from .planner.planner import Planner
from .planner.rearrange import clock as time_text
from .planner.schedule import DEADLINE, MOMENT
from .sarvam import planner_llm
from .server import PORT, create_app, get_settings
from .store import Store, data_dir
from .timing import ANSWER_SECONDS, MORE_SECONDS, SNOOZE_SECONDS, minutes_text
from .ui import Overlay, clock, next_line
from .videos import Judge, clean_title, video_id
from .voice import Voice, change_line, line, nudge_line, reminder_line

DASHBOARD_URL = f"http://127.0.0.1:{PORT}/"
POLL_SECONDS = 0.1
QUIT_WAIT_MS = 2 * 60 * 1000
CARD_SECONDS = 5
QUESTION_SECONDS = 12  # a question needs longer than a notice
PLANNER_SECONDS = 30   # I may be reading something when a task starts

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
    key: str       # the app or website, as the focus tracker names it


PRIVATE = "private window"


class App:
    def __init__(self):
        self.store = Store()
        self.feed = Feed(self.store.get("shorts"))
        self.blocker = InputBlocker()
        self.tracker = Tracker(self.store)
        self.view = None            # set by the watcher
        self.cards = queue.Queue()  # new cards from other threads, on their way to the deck
        self.deck = Deck()
        self.judge = Judge(self.store)
        self.voice = Voice(data_dir() / "audio")
        self.planner = Planner(
            self.store, self.tracker, show=lambda kind, data: self.cards.put(Card(kind, None, data)),
            say=lambda *what: self.speak_plan(self.voice.say, *what),
            prepare=lambda *what: self.speak_plan(self.voice.prepare, *what),
            on_task=lambda: self.speak(self.voice.prepare), choose=self.choose)
        self.quit_at = None
        self.stopping = threading.Event()

    # --- Watcher thread ---

    def watch(self):
        from . import windows  # imported here so that COM belongs to this thread
        self.windows = windows
        self.reader = windows.BrowserReader()
        self.media = windows.Media()
        self.next_pause = self.next_record = 0.0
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
        if window.is_ours(hwnd):
            app = "ada.exe"  # also when it runs from source, as pythonw.exe
        page = self.reader.read(hwnd) if app in self.windows.BROWSERS else None
        if page:
            decision = self.look_at_page(hwnd, title, page)
        else:
            decision = Decision()
            self.blocker.release()
            self.view = View(hwnd, self.windows.window_area(hwnd), False, False, None, "", app) if hwnd else None

        if self.tracker.session and time.monotonic() >= self.next_record:
            self.next_record = time.monotonic() + 1
            try:
                self.record(app, title, page, decision)
            except Exception:
                logging.exception("recording")  # the lock must keep working without the focus tracker

    def record(self, app, window_title, page, decision):
        """One second of a study session."""
        now, view = time.time(), self.view
        # A browser page I couldn't read might be an incognito one, so its title isn't saved.
        fields = {"title": "" if app in self.windows.BROWSERS else window_title}
        if page:
            shorts = "" if not view.on_shorts else "direct" if decision.direct else "feed"
            if view.key == PRIVATE:  # nothing that says what I watched
                app, fields = PRIVATE, {"shorts": shorts}
            else:
                playing, position, finished = self.media.progress(view.title) if view.video else (False, None, False)
                fields = {"site": view.key, "title": view.title or window_title, "video": view.video or "",
                          "shorts": shorts, "playing": playing, "position": position, "finished": finished}
        self.tracker.record(now, self.windows.idle_seconds(), app, **fields)

        if view and not view.video and view.key != PRIVATE and self.tracker.should_ask(view.key, now):
            self.cards.put(Card(GROUP, view))
        paused = self.tracker.nudge(now, lambda title: self.media.progress(title)[0])
        if paused:
            self.cards.put(Card(NUDGE, view, paused))
            where = position_text(paused.position)
            self.speak(self.voice.say, lambda settings, task: nudge_line(settings, task, where))

    def look_at_page(self, hwnd, title, page):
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
        key = PRIVATE if self.reader.is_private(hwnd) else site_of(page.url)
        self.view = View(hwnd, page.area, on_shorts, decision.covered, video_id(page.url), clean_title(title), key)
        if decision.card:
            self.cards.put(Card(LOCK if decision.locked else ENTRY, self.view))
        card = self.judge_video(page.tab, self.view, decision.direct)
        if card:
            self.cards.put(Card(card, self.view))
        if decision.covered and time.monotonic() >= self.next_pause:
            self.next_pause = time.monotonic() + 0.5
            self.media.pause(title)
        return decision

    def judge_video(self, tab, view, direct):
        """Check the video with Prism if it should be checked. Returns the card to show, or None."""
        wanted = view.video and not view.covered and (direct or not view.on_shorts)
        if not wanted or view.key == PRIVATE:  # incognito titles never leave this laptop
            self.judge.leave(tab)
            return None
        return self.judge.see(tab, view.video, view.title, lambda: self.media.channel(view.title),
                              self.task_title(), time.monotonic())

    # --- Any thread ---

    def task_title(self):
        return self.store.get("task", {}).get("title", "")

    def speak(self, how, words=line):
        """how = self.voice.say, or self.voice.prepare to have the line ready before it is needed."""
        settings = get_settings(self.store)
        if settings["voice"]:
            how(*words(settings, self.task_title()))

    def speak_plan(self, how, kind, data):
        words = reminder_line if kind == REMINDER else change_line
        self.speak(how, lambda settings, task: words(settings, data))

    @staticmethod
    def choose(plan, now, hours):
        return planner_llm.choose(plan, now, hours) if sarvam.read_key() else []

    # --- Planner thread ---

    def keep_time(self):
        while not self.stopping.wait(1):
            try:
                self.planner.tick()
            except Exception:
                logging.exception("planner")  # the lock must keep working without the planner
                self.stopping.wait(30)

    # --- Tk thread ---

    def follow(self):
        wait = 50
        try:
            self.update_windows()
        except Exception:
            logging.exception("windows")
            wait = 1000
        self.root.after(wait, self.follow)  # whatever happens, or the cover would never come back

    def update_windows(self):
        """Keep the windows in step with what the watcher sees."""
        view, now = self.view, now_ms()
        state = rules.fresh(self.feed.state, now)
        task = self.task_title()
        while not self.cards.empty():
            self.deck.add(self.cards.get())
        if view and view.covered and state["locked_until"]:
            self.deck.hide()
            self.overlay.show_cover(view, task, state["locked_until"])
        else:
            self.overlay.hide_cover()
            if not self.overlay.card:  # answered, or its time ran out
                self.deck.closed()
            card = self.deck.next(self.still_there)
            if card:
                self.show_card(*card, task, state)
            elif not self.deck.showing:
                self.overlay.hide_card()

        if self.quit_at and (now >= self.quit_at or not state["locked_until"]):
            self.root.quit()

    def still_there(self, card):
        """Am I still on the page that this card is about?"""
        if card.kind == QUESTION:
            return self.planner.question(card.data) is not None
        if card.kind == REMINDER:
            return self.planner.reminder(card.data) is not None
        if card.kind in KEEP:
            return True
        kind, now, then = card.kind, self.view, card.view
        if not now or now.hwnd != then.hwnd or now.covered:
            return False
        if kind == GROUP:
            return now.key == then.key
        return now.on_shorts if kind in (LOCK, ENTRY) else now.video == then.video

    def show_planner_card(self, kind, data):
        view, planner = self.view, self.planner
        if kind == NOTICE:
            undo = [("Undo", lambda: self.press(planner.undo, data["undo"]))] if data["undo"] else []
            why = data["why"][:1].upper() + data["why"][1:]
            by = f"Chosen by {data['by']}" if data["by"] else ""
            self.overlay.show_card(view, data.get("title", "Your day changed"), data["text"],
                                   "\n".join(filter(None, [why, by])), [("OK", lambda: None), *undo], PLANNER_SECONDS)
            return
        found = planner.question(data) if kind == QUESTION else planner.reminder(data)
        if not found:  # settled a moment ago
            return
        if kind == REMINDER:
            task, block = found
            moment = task.kind == MOMENT
            detail = time_text(block.start) if moment else f"{time_text(block.start)} to {time_text(block.end)}"
            first = ("Done", lambda: self.begin(task, block)) if moment else ("Start", lambda: self.begin(task, block))
            self.overlay.show_card(view, f"Time for {task.title}", detail, task.notes[:120], [
                first, (f"In {minutes_text(SNOOZE_SECONDS)}", lambda: self.press(planner.snooze, block.id))], PLANNER_SECONDS)
            return
        what, task, block = found
        if what == "decide":
            answer = lambda choice: lambda: self.press(planner.decide, task.id, choice)
            self.overlay.show_card(view, f"{task.title} keeps moving", "I moved it 3 times already.", "What should happen now?",
                                   [("Do it now", answer("now")), ("Make it smaller", answer("smaller")),
                                    ("Drop it", answer("drop"))], PLANNER_SECONDS)
        else:
            answer = lambda said: lambda: self.press(planner.answer, block.id, said)
            part = "This part of the work" if task.kind == DEADLINE else "Planned for"
            self.overlay.show_card(view, f"Did you finish {task.title}?",
                                   f"{part}: {time_text(block.start)} to {time_text(block.end)}",
                                   f"Still working: {minutes_text(MORE_SECONDS)} more.",
                                   [("Yes", answer("yes")), ("Still working", answer("more")), ("No", answer("no"))],
                                   min(2 * PLANNER_SECONDS, ANSWER_SECONDS))

    def press(self, action, *args):
        """A button of a planner card. The timetable may have changed since the card came up."""
        try:
            action(*args)
        except Exception as why:
            logging.warning("card: %s", type(why).__name__)

    def begin(self, task, block):
        if task.link:
            webbrowser.open(task.link)
        if task.kind == MOMENT:
            self.press(self.planner.tick_off, block.id)
        elif not self.tracker.session:
            self.tracker.start(time.time())

    def show_card(self, kind, view, data, task, state):
        if kind in (QUESTION, REMINDER, NOTICE):
            self.show_planner_card(kind, data)
            return
        start = ("Start task", lambda: self.start_task(view.hwnd))
        study = lambda: self.judge.correct(view.video, True)
        distraction = lambda: self.judge.correct(view.video, False)
        if kind == DISTRACTION:
            self.overlay.show_card(view, "This looks like a distraction", view.title, next_line(task),
                                   [start, ("This is for study", study)], CARD_SECONDS)
        elif kind == UNSURE:
            self.overlay.show_card(view, "Is this for study?", view.title, "I'll remember your answer.",
                                   [("Yes, study", study), ("No", distraction)], QUESTION_SECONDS)
        elif kind == GROUP:
            choose = lambda group: lambda: self.tracker.set_group(view.key, group)
            self.overlay.show_card(view, f"What is {view.key.removesuffix('.exe')} for?", "I'll ask only once.",
                                   "You can change it on the dashboard.",
                                   [("Study", choose("study")), ("Practice", choose("practice")),
                                    ("Break", choose("break")), ("Distraction", choose("distraction"))],
                                   QUESTION_SECONDS)
        elif kind == NUDGE:
            paused = data
            text, _ = nudge_line({"name": "", "language": "english"}, task, position_text(paused.position))
            link = f"https://www.youtube.com/watch?v={paused.video}&t={int(paused.position or 0)}s"
            self.overlay.show_card(view, "Ready to continue?", text.removesuffix(" Continue?"), paused.title,
                                   [("Continue", lambda: webbrowser.open(link)), ("Not now", lambda: None)],
                                   QUESTION_SECONDS)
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

    def session_text(self, _item):
        return "Stop studying" if self.tracker.session else "Start studying"

    def toggle_session(self, icon, _item):
        (self.tracker.stop if self.tracker.session else self.tracker.start)(time.time())
        icon.update_menu()

    def draw_icon(self):
        locked = rules.is_locked(self.feed.state, now_ms())
        image = Image.new("RGBA", (64, 64))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((0, 0, 63, 63), 14, fill="#2f3860" if locked else "#ffb84d")
        draw.text((32, 32), str(rules.scrolls_left(self.feed.state, now_ms())), anchor="mm",
                  fill="#f1f3fb" if locked else "#241700", font=ImageFont.truetype("segoeuib.ttf", 48))
        return image

    def run_tray(self, icon):
        icon.visible = True
        shown = None
        while not self.stopping.wait(1):
            text = self.status()
            if (text, self.tracker.session) != shown:
                shown = (text, self.tracker.session)
                icon.icon, icon.title = self.draw_icon(), f"ADA: {text}"
                icon.update_menu()

    # --- Start and stop ---

    def forget(self):
        self.voice.forget()
        for log in data_dir().glob("ada.log*"):
            log.write_text("")  # ADA still has it open

    def wait_for(self, server, open_dashboard, tries=100):
        """Open the dashboard once it is there, or say why it isn't."""
        if server.started:
            if open_dashboard:
                window.show(DASHBOARD_URL)
        elif tries:
            self.root.after(100, self.wait_for, server, open_dashboard, tries - 1)
        else:
            self.cards.put(Card(NOTICE, None, {
                "title": "The dashboard can't open", "text": f"Another program uses port {PORT}.", "undo": None, "by": "",
                "why": "The Shorts limit still works. Close that program, then quit ADA and start it again."}))

    def run(self, open_dashboard=False):
        api = create_app(self.store, self.tracker, lambda: self.speak(self.voice.prepare), self.planner,
                         on_forget=self.forget)
        config = uvicorn.Config(api, host="127.0.0.1", port=PORT, log_config=None)
        server = uvicorn.Server(config)
        threading.Thread(target=server.run, daemon=True).start()
        self.speak(self.voice.prepare)
        watcher = threading.Thread(target=self.watch, daemon=True)
        watcher.start()
        threading.Thread(target=self.keep_time, daemon=True).start()
        icon = pystray.Icon("ADA", self.draw_icon(), "ADA", pystray.Menu(
            pystray.MenuItem(self.status, None, enabled=False),
            pystray.MenuItem("Open ADA", lambda: window.show(DASHBOARD_URL), default=True),
            pystray.MenuItem(self.session_text, self.toggle_session),
            pystray.MenuItem(self.quit_text, self.ask_to_quit)))
        icon.run_detached(self.run_tray)

        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = lambda *error: logging.error("window", exc_info=error)
        self.overlay = Overlay(self.root, self.start_task, self.close_tab)
        self.follow()
        self.wait_for(server, open_dashboard)
        try:
            self.root.mainloop()
        finally:
            self.stopping.set()
            window.close(DASHBOARD_URL)
            watcher.join(3)
            self.tracker.stop(time.time())
            icon.stop()
            server.should_exit = True


def main(open_dashboard=True):
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels at any display scaling
    kernel32.CreateMutexW(None, False, "ADA-Anti-Doom-App" + ("" if PORT == 8765 else f"-{PORT}"))
    if ctypes.get_last_error() == 183:  # ADA is already running
        if open_dashboard:
            window.show(DASHBOARD_URL)
        return
    folder = data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    log = RotatingFileHandler(folder / "ada.log", maxBytes=1_000_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(handlers=[log], level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    startup.refresh()
    App().run(open_dashboard)
