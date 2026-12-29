"""ADA for Windows: starts everything and connects the parts.

Threads: Tk (this file's run), the watcher, the web server, the tray icon, and the input hooks when locked.
"""
import ctypes
import gc
import logging
import os
import queue
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from ctypes import wintypes
from logging.handlers import RotatingFileHandler
from typing import NamedTuple

import pystray
import uvicorn
from PIL import ImageDraw, ImageFont

from . import lines, logo, pet, pet_talk, rules, running, sarvam, startup, themes, ui, voices, window
from .alarms import RING_SECONDS, Alarms
from .blocker import InputBlocker
from .cards import ASIDE, DISTRACTION, ENTRY, FRIENDS, GOALS, GROUP, GUARD, KEEP, LOCK, NOTICE, NUDGE, QUESTION, REMINDER, UNSURE, Card, Deck
from .day import Day
from .feed import Decision, Feed
from .focus.groups import TYPES, is_neutral, site_of
from .focus.engine import AWAY_SECONDS
from .focus.screen import Screen
from .focus.tracker import Tracker, position_text
from .friends import Friends
from .goals import Goals
from .health import WINDOW, Errors, Keeper, Part, checks, online
from .guard import MORE_MINUTES, SPARE, STOP, WAIT_MINUTES, Guard
from .pet_senses import Senses, doing_of, is_night, is_pdf
from .pet_window import Pet, is_fullscreen
from .planner.planner import Planner
from .planner.rearrange import clock as time_text
from .planner.schedule import DEADLINE, MOMENT
from .sarvam import planner_llm
from .sarvam.meter import Meter
from .server import PORT, Settings, create_app, get_robot, get_settings, lock_seconds
from .store import NewerData, Store, data_dir
from .sync import Sync
from .talk import Talk
from .timing import ANSWER_SECONDS, MORE_SECONDS, NUDGE_GAP_SECONDS, SNOOZE_SECONDS
from .updates import Updates
from .ui import Overlay, clock, next_line, say
from .videos import DISTRACTION as FUN, Judge, clean_title, video_id
from .voice import SCREEN_USE, Voice, change_line, guard_line, line, mic_in_use, nudge_line, paused_line, reminder_line

DASHBOARD_URL = f"http://127.0.0.1:{PORT}/"
POLL_SECONDS = 0.1
BACK_EVERY, BACK_SECONDS = 0.8, 3  # one slide back takes 0.4 seconds
PLAYER_SECONDS = 2  # a page that is still loading has no video yet
QUIT_WAIT_MS = 2 * 60 * 1000
CARD_SECONDS = 5
QUESTION_SECONDS = 12  # a question needs longer than a notice
PLANNER_SECONDS = 30   # I may be reading something when a task starts
HAPPY_SECONDS = 2
STALE_SECONDS = 3      # the watcher or the Guard hangs, so its cover goes away
TITLE_BAR = 40         # of the app that is covered. It stays free, so I can always leave or close it
COPY_EVERY = 600       # seconds between two looks if today's copy of my data is there
ROOM = 50_000_000      # bytes. With less, the disk counts as full
FROZEN_SECONDS = 60    # the windows stopped moving, so only a new start helps
PET_REST_SECONDS = 30  # after an error the robot stays away for so long

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def now_ms():
    return int(time.time() * 1000)


class View(NamedTuple):
    """What the watcher sees right now, for the windows to follow."""
    hwnd: int
    area: tuple
    on_shorts: bool
    covered: tuple  # the part of the screen to cover, or None
    video: str     # the YouTube video or Short on screen, or None
    title: str     # its title
    key: str       # the app or website, as the focus tracker names it
    pdf: bool = False


PRIVATE = "private window"
FUN_TYPES = ("games", "movies", "social")
ABOUT_TASKS = {QUESTION, REMINDER, NOTICE, GUARD}  # 105B may read all of these cards when I reply. Of the others only the title
# What the Guard's thread finds out for the robot, once per second
QUIET = {"doing": "", "music": False, "risk": False, "call": False, "night": False, "plugged": None, "percent": None, "streak": 0}


class App:
    def __init__(self):
        self.store = Store()
        self.feed = Feed(self.store.get("shorts"))
        self.blocker = InputBlocker()
        self.tracker = Tracker(self.store)
        self.screen = Screen(self.store)
        self.alarms = Alarms(self.store, missed=self.missed_alarm)
        self.goals = Goals(self.store)
        self.view = None            # set by the watcher
        self.cards = queue.Queue()  # new cards from other threads, on their way to the deck
        self.deck = Deck()
        self.leaving = queue.Queue()  # (window, "pause" or "close"): what I pressed, on its way to the watcher
        self.judge = Judge(self.store)
        # ADA doesn't talk over an alarm, or into a call.
        self.voice = Voice(data_dir() / "audio", in_call=lambda: bool(self.alarms.ringing()) or self.talk.listening or self.own.recording or mic_in_use())
        self.own = voices.OwnVoice(self.store, lambda: self.talk.listening or mic_in_use(), lambda: self.voice.hush(), lambda: self.voice.forget())
        self.planner = Planner(
            self.store, self.tracker, show=self.show_plan,
            say=lambda *what: self.speak_plan(self.voice.say, *what),
            prepare=lambda *what: self.speak_plan(self.voice.prepare, *what),
            on_task=lambda: self.speak(self.voice.prepare), choose=self.choose, on_done=self.cheer)
        self.sync = Sync(self.store, self.planner, self.goals, self.settings_changed, lambda settings: Settings(**settings), day=Day(self.store, self.screen, self.tracker).look)
        self.friends = Friends(self.store, self.sync, self.tracker, self.planner, self.nothing_else_matters, lambda *said: self.cards.put(Card(FRIENDS, None, said)))
        self.guard = Guard(self.store, self.planner, show=self.show_advice, in_call=mic_in_use)
        self.talk = Talk(self.planner, self.tracker, self.begin_now, self.type_in_front,
                         self.voice_settings, self.voice.tell, self.voice.hush, lambda: self.own.recording or mic_in_use())
        self.looked_at = 0.0      # when the watcher last saw the screen
        self.pet, self.pet_rest = None, 0.0  # the robot, and when it may come back after an error
        self.senses, self.mood, self.mood_rest, self.media_too = Senses(), QUIET, 0.0, None
        self.happy_until, self.happy_for = 0.0, "task"
        self.was_locked = None    # None: ADA has just started, so the robot doesn't walk for an old lock
        self.away = 0.0, False    # seconds without input, and if a video plays. From the watcher
        self.page = ""            # what the robot was told to open, for ADA's window
        self.helper = pet_talk.Helper(
            self.planner, self.alarms, self.goals, self.tracker, self.screen, scrolls=self.status,
            kind_of=lambda title: planner_llm.kind_of(title) if sarvam.read_key() else None)
        self.quit_at = None
        self.stopping = threading.Event()
        self.keeper = Keeper(self.stopping, self.part_failed)
        self.errors = Errors(data_dir() / "errors.json")
        self.updates = Updates(self.store, data_dir())
        self.recording = True     # did the last second of screen time go well?
        self.next_copy, self.broken, self.full = 0.0, False, False
        self.moved = self.watched = time.monotonic()  # when the windows last moved, and when that was last checked
        self.server = None
        sarvam.meter = Meter(self.store, lambda: get_settings(self.store)["calls"], self.limit_reached)
        self.use_settings()

    def use_settings(self):
        settings = get_settings(self.store)
        self.feed.limit, self.feed.lock_ms = settings["scrolls"], lock_seconds(settings) * 1000
        self.wears = themes.name_of(settings)
        ui.look.language, ui.look.man = lines.of_cards(settings["language"]), voices.is_man(settings)
        self.robot = get_robot(self.store)
        self.robot["show"] &= self.store.get("settings") is not None  # first the welcome page

    def settings_changed(self):
        self.use_settings()
        self.speak(self.voice.prepare)
        if self.pet and not self.store.get("pet"):
            self.pet.lost = True

    def cheer(self, task):
        self.happy_for = "high" if task.priority == "high" else "task"
        self.happy_until = time.monotonic() + HAPPY_SECONDS

    def scrolls_left(self):
        return self.feed.scrolls_left(now_ms())

    # --- Watcher thread ---

    def open_eyes(self):
        from . import windows  # imported here so that COM belongs to this thread
        windows.start_com()
        self.windows = windows
        self.reader = windows.BrowserReader()
        self.media = windows.Media()
        self.program = ""
        self.next_pause = self.next_record = self.next_key = 0.0
        self.kept_out_since, self.told_at = None, 0.0

    def watch(self):
        self.leave_tabs()
        self.look()

    def let_go(self):
        """After any error: no cover and no blocked input."""
        self.view = None
        self.blocker.release()

    def front_window(self):
        """The app in front. While I type to the robot it is the app behind, or typing there would switch off the lock."""
        found, robot = self.windows.front_window(), self.pet
        over = robot and robot.stand_in
        return self.windows.about(over[1]) if over and found[0] == over[0] else found

    def look(self):
        self.look_at_front()
        self.looked_at = time.monotonic()

    def keep_feed(self):
        """Save the scrolls and the lock. On a full disk the feed still locks, until ADA ends."""
        try:
            self.store.set("shorts", self.feed.state)
        except sqlite3.OperationalError as error:
            logging.error("the lock isn't saved: %s", error)

    def look_at_front(self):
        if self.feed.put_back(now_ms()):
            self.keep_feed()
        hwnd, app, title = self.front_window()
        self.program = app
        if window.is_ours(hwnd):
            app = "ada.exe"  # also when it runs from source, as pythonw.exe
        page = self.reader.read(hwnd) if app in self.windows.BROWSERS else None
        if page:
            decision = self.look_at_page(hwnd, title, page)
        else:
            decision = Decision()
            self.kept_out_since = None
            self.blocker.release()
            self.view = View(hwnd, self.windows.window_area(hwnd), False, None, None, "", app) if hwnd else None

        if time.monotonic() >= self.next_record:
            self.next_record = time.monotonic() + 1
            try:
                self.record_screen(app)
                self.remind_of_goals()
                if self.tracker.session:
                    self.record(app, title, page, decision)
                self.recording = True
            except Exception:
                self.recording = False
                logging.exception("recording")  # the lock must keep working without the focus tracker

    def record_screen(self, app):
        """One second of screen time: only which app or website it was."""
        view, idle = self.view, self.windows.idle_seconds()
        playing = idle >= AWAY_SECONDS and bool(view) and self.is_watching(view, app)
        self.away = idle, playing
        self.screen.record(time.time(), idle, (view.key if view else "") or app, playing)

    def is_watching(self, view, app):
        """Does the video or film in front play? Music in the background doesn't count."""
        if view.video:
            return self.media.progress(view.title)[0]
        return self.guard.kind_of(view.key) == "movies" and self.media.plays(app)

    def remind_of_goals(self):
        """Once a day, as soon as I'm here."""
        if self.windows.idle_seconds() < 60:
            text = self.goals.reminder(ui.look.language)
            if text:
                self.cards.put(Card(GOALS, None, text))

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
        paused = now - self.guard.told_at >= NUDGE_GAP_SECONDS and self.tracker.nudge(now, lambda title: self.media.progress(title)[0])
        if paused:
            self.guard.told_at = now
            self.cards.put(Card(NUDGE, view, paused))
            where = position_text(paused.position)
            self.speak(self.voice.say, lambda settings, task: nudge_line(settings, task, where))

    def count_scroll(self, before):
        """For Friends, and only a number in memory. The lock goes on whatever happens here."""
        try:
            if self.feed.state["scrolls"] > rules.fresh(before, now_ms())["scrolls"]:
                self.friends.scrolled()
        except Exception:
            logging.exception("friends")

    def look_at_page(self, hwnd, title, page):
        before = self.feed.state
        decision = self.feed.see(page.tab, page.url, now_ms(), page.typed)
        if self.feed.state is not before:
            self.keep_feed()
            self.count_scroll(before)
            if decision.locked:
                self.speak(self.voice.say)

        if decision.block:
            self.blocker.hold(hwnd, keys=not self.reader.in_text_box())
        else:
            self.blocker.release()

        on_shorts = rules.short_id(page.url) is not None
        key = PRIVATE if self.reader.is_private(hwnd) else site_of(page.url)
        reel = (rules.short_id(page.url) or "").startswith(rules.REEL)
        cover = self.keep_out(hwnd, page.area, decision.back, reel) if decision.covered else None
        if not decision.covered:
            self.kept_out_since = None
        self.view = View(hwnd, page.area, on_shorts, cover, video_id(page.url), clean_title(title), key, key != PRIVATE and is_pdf(page.url))
        if decision.card:
            self.told_at = time.monotonic()
            self.cards.put(Card(LOCK if decision.locked else ENTRY, self.view))
        elif decision.back and time.monotonic() >= self.told_at + BACK_SECONDS:  # why the next one doesn't come
            self.told_at = time.monotonic()
            self.cards.put(Card(LOCK, self.view))
        card = None if decision.covered else self.judge_video(page.tab, self.view, decision.direct)
        if card:
            self.cards.put(Card(card, self.view))
        if cover and time.monotonic() >= self.next_pause:
            self.next_pause = time.monotonic() + 0.5
            self.media.pause(title)
        return decision

    def keep_out(self, hwnd, page_area, back, reel=False):
        """A Short that I may not watch got through: touchpads, touch and YouTube's arrows can't be blocked in advance.

        ADA slides back to my last one, so the feed just ends there. If that isn't possible, this returns the area to cover."""
        now = time.monotonic()
        if self.kept_out_since is None:
            self.kept_out_since, self.next_key = now, now
        waited = now - self.kept_out_since
        if back and waited < BACK_SECONDS:
            if now >= self.next_key:
                self.next_key = now + BACK_EVERY
                if not self.reader.in_text_box():
                    self.windows.send_key(hwnd, back)
            return None
        if reel:
            return self.reader.reel_area(hwnd, page_area)
        return self.reader.player_area(hwnd) or (page_area if waited >= PLAYER_SECONDS else None)

    def leave_tabs(self):
        """I pressed a button about this browser window. Only this thread can reach the browser."""
        while not self.leaving.empty():
            hwnd, what = self.leaving.get()
            if what == "pause":
                _, app, title = self.windows.about(hwnd)
                self.media.pause(title) if app in self.windows.BROWSERS else self.media.pause_app(app)
            elif self.front_window()[0] == hwnd:  # ADA's windows never take the focus. If I went elsewhere, do nothing
                self.reader.close_tab(hwnd)

    def judge_video(self, tab, view, direct):
        """Check the video with Prism if it should be checked. Returns the card to show, or None."""
        wanted = view.video and (direct or not view.on_shorts)
        if not wanted or view.key == PRIVATE:  # incognito titles never leave this laptop
            self.judge.leave(tab)
            return None
        return self.judge.see(tab, view.video, view.title, lambda: self.media.channel(view.title),
                              self.task_title(), time.monotonic())

    # --- Any thread ---

    def task_title(self):
        return self.store.get("task", {}).get("title", "")

    def voice_settings(self):
        return {**get_settings(self.store), "robot": self.robot["name"], "own_voices": self.own.ids()}

    def preview(self, language, speaker):
        """What ADA says when the feed locks, in a voice that I may choose."""
        return self.voice.preview(*line({**self.voice_settings(), "language": language, "speaker": speaker}, ""))

    def speak(self, how, words=line):
        """how = self.voice.say, or self.voice.prepare to have the line ready before it is needed."""
        settings = self.voice_settings()
        if settings["voice"]:
            how(*words(settings, self.task_title()))

    def show_plan(self, kind, data):
        self.cards.put(Card(kind, None, data))
        if kind == REMINDER:
            self.guard.told_at = time.time()  # one reminder is enough for now
        found = kind == REMINDER and self.planner.reminder(data)
        if found and found[0].alarm:
            self.alarms.ring(data, found[0].title, found[1].start)

    def show_advice(self, advice):
        view = self.view
        if view and view.key == advice.key:
            self.cards.put(Card(GUARD, view, advice))
            if advice.aloud:
                self.speak(self.voice.say, lambda settings, task: guard_line(settings, advice))

    def fun_in_front(self):
        """(the app or website in front, its type). None as the type: unknown, private, or a video that isn't judged yet."""
        view = self.view
        if not view or view.key == PRIVATE:
            return "", None
        kind = self.guard.kind_of(view.key)
        if view.video and kind == "movies":
            label = self.judge.label(view.video)
            if label != FUN and not (label is None and view.on_shorts):
                return view.key, None  # it may be a lesson
        return view.key, kind

    def type_in_front(self):
        """For the talk with ADA: only the type, such as games."""
        view = self.view
        return "ADA" if view and view.key == "ada.exe" else "private" if view and view.key == PRIVATE else self.fun_in_front()[1]

    def missed_alarm(self, alarm, why):
        when = time_text(alarm.get("next") or alarm["at"])
        self.cards.put(Card(NOTICE, None, {"title": say("alarm.missed"), "text": f"{when}  {alarm['label']}".strip(),
                                           "why": say(why, length=lines.length(ui.look.language, RING_SECONDS)), "undo": None, "by": ""}))

    def speak_plan(self, how, kind, data):
        words = reminder_line if kind == REMINDER else change_line
        self.speak(how, lambda settings, task: words(settings, data))

    @staticmethod
    def choose(plan, now, hours):
        language = lines.LANGUAGES[ui.look.language]["english"]
        return planner_llm.choose(plan, now, hours, language) if sarvam.read_key() else []

    # --- Planner thread ---

    def keep_time(self):
        if self.sync.fresh():
            self.planner.tick()
        if time.monotonic() >= self.next_copy:
            self.next_copy = time.monotonic() + COPY_EVERY
            self.look_at_disk()
            if get_settings(self.store)["updates"]:
                self.updates.daily()
            try:
                self.store.back_up()
            except Exception as error:
                logging.exception("today's copy")
                if isinstance(error, sqlite3.DatabaseError) and not isinstance(error, sqlite3.OperationalError) and not self.broken:
                    self.broken = True
                    self.tell("data.title", "data.now")

    def look_at_disk(self):
        """Say it before anything is lost, and once."""
        full = shutil.disk_usage(data_dir()).free < ROOM
        if full and not self.full:
            self.tell("disk.title", "disk.text")
        self.full = full

    # The alarms have a thread of their own, because an alarm mustn't wait for the timetable or for Sarvam.

    def keep_guard(self):
        """A thread of its own too, so that neither the Shorts lock nor an alarm waits for it."""
        view, (key, kind), (idle, playing) = self.view, self.fun_in_front(), self.away
        self.guard.tick(key, kind, idle < AWAY_SECONDS or playing)
        if view and self.guard.cover:
            self.leaving.put((view.hwnd, "pause"))
        elif view and view.key != PRIVATE and self.guard.should_ask(view.key):
            self.cards.put(Card(GROUP, view))
        if self.robot["show"] and time.monotonic() >= self.mood_rest:
            try:
                self.mood = self.find_mood(view, key, kind)
            except Exception:  # the robot is a toy, and the Guard isn't
                logging.exception("the robot's mood")
                self.mood, self.media_too, self.mood_rest = QUIET, None, time.monotonic() + PET_REST_SECONDS

    def find_mood(self, view, key, kind):
        """For the robot: what I'm doing, from what ADA knows anyway. Nothing of it is saved."""
        if not self.media_too:
            from . import windows
            windows.start_com()
            self.media_too = windows.Media()
        media, showing, video = self.media_too, self.deck.showing, view.video if view else None
        plays = media.progress(view.title)[0] if video else kind == "movies" and media.plays(self.program)
        plugged, percent = self.windows.power()
        return {
            "risk": self.guard.presses, "plugged": plugged, "percent": percent,
            "doing": doing_of(bool(view and view.on_shorts or showing and showing.kind == DISTRACTION), key, kind, bool(view and view.pdf), video,
                              self.judge.label(video) if video else None, plays),
            "music": media.music(self.program, kind == "music"), "night": is_night(time.time(), self.planner.hours()), "streak": self.tracker.streak(),
            "call": key != "ada.exe" and (mic_in_use() or mic_in_use(SCREEN_USE))}

    def uncover(self):
        self.guard.cover = None

    def nothing_else_matters(self):
        """May the robot say something about friends? Not in a call, a lock, a study session, at night, or while I'm away. If ADA can't tell: no."""
        try:
            return not (self.tracker.session or rules.is_locked(self.feed.state, now_ms()) or self.guard.cover or self.alarms.ringing() or self.talk.now()
                        or self.away[0] >= 60 or is_night(time.time(), self.planner.hours()) or mic_in_use() or mic_in_use(SCREEN_USE))
        except Exception:
            logging.exception("friends")
            return False

    # --- When something goes wrong ---

    def tell(self, title, text, why="", **blanks):
        """A card about ADA herself."""
        self.cards.put(Card(NOTICE, None, {"title": say(title), "text": say(text, **blanks), "why": say(why, **blanks) if why else "", "undo": None, "by": ""}))

    def part_failed(self, name):
        if name == "page":
            self.tell("trouble.title", "trouble.text", "trouble.why", port=PORT)
        else:
            self.tell("part.title", f"part.{name}", "part.again", length=lines.length(ui.look.language, WINDOW))

    def limit_reached(self):
        self.tell("calls.title", "calls.text", "calls.change", count=get_settings(self.store)["calls"])

    def health(self):
        settings = get_settings(self.store)
        return checks(settings, self.keeper, bool(sarvam.read_key()), sarvam.last, self.voice.trouble, self.recording, online(),
                      sum(sarvam.meter.count().values()) >= settings["calls"])

    def watch_windows(self):
        """Only this thread can take a frozen cover away: by ending ADA, and starting it again."""
        now, before = time.monotonic(), self.watched
        self.watched = now
        if now - before > FROZEN_SECONDS / 2:  # the laptop was asleep, and so were the windows
            self.moved = now
        elif now - self.moved > FROZEN_SECONDS:
            logging.error("the windows are frozen")
            recent = [at for at in self.store.get("restarts", []) if time.time() - at < WINDOW]
            self.store.set("restarts", [*recent, time.time()])
            start_again() if len(recent) < 3 else os._exit(1)

    # --- Tk thread ---

    def follow(self):
        wait = 50
        try:
            wait = self.update_windows() or wait
        except Exception:
            logging.exception("windows")
            wait = 1000
            self.press(lambda: self.overlay.hide_cover())
        self.moved = time.monotonic()
        self.root.after(wait, self.follow)  # whatever happens, or the cover would never come back

    def tidy(self):
        """Python looks for leftovers too rarely, and each closed connection of the page leaves 64 KB. On this thread, because parts of windows may only go here."""
        gc.collect()
        self.root.after(60_000, self.tidy)

    def update_windows(self):
        """Keep the windows in step with what the watcher sees."""
        ui.wear(self.wears)
        view, now = self.view, now_ms()
        state = rules.fresh(self.feed.state, now)
        task = self.task_title()
        self.overlay.show_alarm(self.alarms.ringing(), self.alarms.stop, self.alarms.snooze)
        while not self.cards.empty():
            self.deck.add(self.cards.get())
        talking = self.show_talk(view)
        if talking:
            self.deck.hide()  # the cards wait
        awake = time.monotonic() - self.looked_at < STALE_SECONDS  # a cover that nobody looks after would stay
        if view and view.covered and state["locked_until"] and awake:
            self.deck.hide()
            self.overlay.show_cover(view, task, state["locked_until"])
        elif guarded := self.guard_cover(view):
            self.deck.hide()
            self.show_guard_cover(view, guarded)
        else:
            self.overlay.hide_cover()
            if not self.overlay.card:  # answered, or its time ran out
                self.deck.closed()
            card = None if talking else self.deck.next(self.still_there)
            if card:
                self.overlay.reply = self.reply_to(card)
                self.show_card(*card, task, state)
            elif not self.deck.showing:
                self.overlay.hide_card()

        if self.quit_at and (now >= self.quit_at or not state["locked_until"]):
            self.root.quit()
        return self.update_pet(task, state)

    def show_talk(self, view):
        """The talk with ADA. Returns if there is one. An error in it never keeps a cover from coming."""
        try:
            if self.alarms.ringing():
                self.talk.close(hush=False)  # the alarm took over the sound already
            shown = self.talk.now()
            self.overlay.show_talk(view, shown, self.talk, self.open_settings)
            return bool(shown)
        except Exception:
            logging.exception("talk")
            self.talk.close()
            return False

    def guard_cover(self, view):
        """The Guard's cover for the app in front, or None. It is gone as soon as I'm elsewhere, or if a thread stopped."""
        cover = self.guard.cover
        fresh = cover and time.time() - cover.made < STALE_SECONDS and time.monotonic() - self.looked_at < STALE_SECONDS
        if not fresh or not view or view.key != cover.key:
            return None
        x1, y1, x2, y2 = view.area
        return cover if x2 - x1 >= 200 and y2 - y1 >= 200 else None  # a minimised window has nothing to cover

    def show_guard_cover(self, view, cover):
        what, guard = cover.what, self.guard
        more = say("more_minutes", count=MORE_MINUTES)
        x1, y1, x2, y2 = view.area
        if view.key.endswith(".exe"):
            y1 += round(TITLE_BAR * ui.scale_of(view.hwnd))
        buttons = [(say("lock.back"), lambda: self.start_task(view.hwnd))]
        if cover.left:
            buttons.append((more, lambda: guard.more(what)))
        if not cover.unlock_at:
            buttons.append((say("cover.unlock"), lambda: guard.unlock(what)))
        self.overlay.show_block(
            view, (x1, y1, x2, y2), (*cover[:5], view.hwnd), say("cover.title", what=lines.kind(ui.look.language, what)),
            say("limit.detail", length=lines.length(ui.look.language, cover.most * 60)),
            say("cover.unlock") if cover.unlock_at else say("cover.twice", button=more), buttons, cover.unlock_at)

    def show_advice_card(self, view, advice):
        guard, planner = self.guard, self.planner
        hush = (say("not_today"), lambda: guard.not_today(advice.task if advice.kind in (SPARE, STOP) else advice.what))
        start = [(say("start_now"), lambda: self.start_now(view.hwnd, advice.task))] if advice.task else []
        if advice.kind == SPARE:
            moving = say("spare.cant") if advice.moves is None else say("spare.move", changes=lines.changes(ui.look.language, advice.moves))
            move = [(say("move_task"), lambda: self.press(planner.postpone, advice.task))] if advice.moves else []
            self.overlay.show_card(view, say("spare.title", task=advice.title), moving, "", [
                *start, (say("more_minutes", count=WAIT_MINUTES), guard.wait), *move, hush], PLANNER_SECONDS)
        elif advice.kind == STOP:
            self.overlay.show_card(view, say("stop.title", time=time_text(advice.at), task=advice.title), say("stop.detail"), "",
                                   [(say("ok"), lambda: None), *start, hush], PLANNER_SECONDS)
        else:
            length = lambda seconds: lines.length(ui.look.language, seconds)
            self.overlay.show_card(
                view, say("limit.title", length=length(advice.seconds), what=lines.kind(ui.look.language, advice.what)),
                say("limit.detail", length=length(advice.most * 60)) if advice.most else "", next_line(advice.title) if advice.title else "",
                [(say("ok"), lambda: None), *start, hush], PLANNER_SECONDS)

    def start_now(self, hwnd, task_id):
        """Pause the fun, and begin the task. What was open stays open."""
        if hwnd:
            self.leaving.put((hwnd, "pause"))
        self.press(self.planner.start_now, task_id)
        task = self.planner.plan.tasks.get(task_id)
        if task and task.link:
            webbrowser.open(task.link)
        if not self.tracker.session:
            self.tracker.start(time.time())

    def begin_now(self, task_id):
        """I told ADA to start it. Only fun is paused, and not a lesson."""
        self.start_now(self.view.hwnd if self.view and self.fun_in_front()[1] in FUN_TYPES else 0, task_id)

    def update_pet(self, task, state):
        """The robot. Whatever goes wrong here, the lock and the other windows go on.

        Returns in how many milliseconds it wants to move again."""
        if time.monotonic() < self.pet_rest:
            return
        try:
            robot, locked = self.pet, bool(state["locked_until"])
            if robot and locked and self.was_locked is False:
                robot.walk()
            self.was_locked = locked
            now, mood, line, left = time.monotonic(), self.mood, self.voice.playing, 0 if locked else self.scrolls_left()
            idle, playing = self.away
            front = self.view.key if self.view else ""
            found = self.senses.see(
                now, window.last_input(), self.root.winfo_pointerxy(), "" if front == PRIVATE or is_neutral(front) else front, left=left,
                idle=idle, playing=playing, **{name: mood[name] for name in ("doing", "plugged", "percent", "streak")})
            found["typing"] |= bool(robot and robot.typing)
            act = pet.react(
                on=self.robot["show"], covered=bool(self.overlay.cover or self.overlay.alarm), call=mood["call"],
                fullscreen=bool(robot) and is_fullscreen(robot.screen()), line=line, walking=bool(robot and robot.walking),
                done=self.happy_for if now < self.happy_until else "", held=bool(robot and robot.held), risk=mood["risk"],
                working=sarvam.working() or bool(robot and robot.working), music=mood["music"], night=mood["night"], **found)
            if not robot:
                if act.does == pet.HIDDEN:
                    return
                robot = self.pet = Pet(self.root, lambda: self.store.get("pet"), lambda place: self.store.set("pet", place),
                                       self.helper, self.open_page, self.hide_pet)
            return round(robot.update(act, pet.battery(left, self.feed.limit, locked), line, task, self.robot, self.overlay.card,
                                      bool(self.tracker.session), self.senses.taps, pet.worry(left, self.feed.limit, locked)) * 1000)
        except Exception:
            logging.exception("robot")
            self.pet_rest = time.monotonic() + PET_REST_SECONDS
            broken, self.pet = self.pet, None
            try:
                if broken:
                    broken.close()
            except Exception:
                logging.exception("closing the robot")

    def open_page(self, page):
        """ADA's window asks for the page once per second."""
        self.page = page
        window.show(DASHBOARD_URL)

    def wanted_page(self):
        page, self.page = self.page, ""
        return page

    def hide_pet(self):
        """The Bot page can bring it back."""
        self.store.set("robot", {**get_robot(self.store), "show": False})
        self.use_settings()

    def still_there(self, card):
        """Am I still on the page that this card is about?"""
        if card.kind == QUESTION:
            return self.planner.question(card.data) is not None
        if card.kind == REMINDER:
            return self.planner.reminder(card.data) is not None
        if card.kind == FRIENDS:
            return self.nothing_else_matters()
        if card.kind in KEEP:
            return True
        kind, now, then = card.kind, self.view, card.view
        if not now or now.hwnd != then.hwnd or now.covered:
            return False
        if kind in (GROUP, GUARD):
            return now.key == then.key
        return now.on_shorts if kind in (LOCK, ENTRY) else now.video == then.video

    def show_planner_card(self, kind, data):
        view, planner = self.view, self.planner
        if kind == NOTICE:
            undo = [(say("undo"), lambda: self.press(planner.undo, data["undo"]))] if data["undo"] else []
            why = lines.why(ui.look.language, data["why"])
            by = say("notice.by", who=data["by"]) if data["by"] else ""
            text = lines.changes(ui.look.language, data["told"]) if data.get("told") else data["text"]
            self.overlay.show_card(view, data.get("title") or say("notice.title"), text,
                                   "\n".join(filter(None, [why[:1].upper() + why[1:], by])), [(say("ok"), lambda: None), *undo], PLANNER_SECONDS)
            return
        found = planner.question(data) if kind == QUESTION else planner.reminder(data)
        if not found:  # settled a moment ago
            return
        if kind == REMINDER:
            task, block = found
            moment = task.kind == MOMENT
            detail = time_text(block.start) if moment else say("from_to", start=time_text(block.start), end=time_text(block.end))
            first = (say("done"), lambda: self.begin(task, block)) if moment else (say("start"), lambda: self.begin(task, block))
            self.overlay.show_card(view, say("reminder.title", task=task.title), detail, task.notes[:120], [
                first, (say("in_minutes", length=lines.length(ui.look.language, SNOOZE_SECONDS)), lambda: self.put_off(block.id))], PLANNER_SECONDS)
            return
        what, task, block = found
        if what == "decide":
            answer = lambda choice: lambda: self.press(planner.decide, task.id, choice)
            self.overlay.show_card(view, say("decide.title", task=task.title), say("decide.detail"), say("decide.note"),
                                   [(say("decide.now"), answer("now")), (say("decide.smaller"), answer("smaller")),
                                    (say("decide.drop"), answer("drop"))], PLANNER_SECONDS)
        else:
            answer = lambda said: lambda: self.press(planner.answer, block.id, said)
            part = "finish.part" if task.kind == DEADLINE else "finish.planned"
            self.overlay.show_card(view, say("finish.title", task=task.title),
                                   say(part, start=time_text(block.start), end=time_text(block.end)),
                                   say("finish.more", length=lines.length(ui.look.language, MORE_SECONDS)),
                                   [(say("yes"), answer("yes")), (say("finish.working"), answer("more")), (say("no"), answer("no"))],
                                   min(2 * PLANNER_SECONDS, ANSWER_SECONDS))

    def press(self, action, *args):
        """A button of a planner card. The timetable may have changed since the card came up."""
        try:
            action(*args)
        except Exception as why:
            logging.warning("card: %s", type(why).__name__)

    def put_off(self, block_id):
        self.alarms.stop(block_id)
        self.press(self.planner.snooze, block_id)

    def begin(self, task, block):
        self.alarms.stop(block.id)
        if task.link:
            webbrowser.open(task.link)
        if task.kind == MOMENT:
            self.press(self.planner.tick_off, block.id)
        elif not self.tracker.session:
            self.tracker.start(time.time())

    def show_card(self, kind, view, data, task, state):
        if kind == GOALS:
            self.overlay.show_card(view, say("goals.title"), data, "", [(say("ok"), lambda: None), (say("goals.open"), lambda: window.show(DASHBOARD_URL))],
                                   PLANNER_SECONDS)
            return
        if kind == FRIENDS:
            line, blanks = data
            if "minutes" in blanks:
                blanks = {**blanks, "length": lines.long_length(ui.look.language, blanks["minutes"])}
            self.overlay.show_card(view, say("friends.title"), say(line, **blanks), "", [(say("ok"), lambda: None), (say("goals.open"), lambda: self.open_page("friends"))],
                                   PLANNER_SECONDS)
            return
        if kind in (QUESTION, REMINDER, NOTICE):
            self.show_planner_card(kind, data)
            return
        if kind == GUARD:
            self.show_advice_card(view, data)
            return
        start = (say("start_task"), lambda: self.start_task(view.hwnd))
        study = lambda: self.judge.correct(view.video, True)
        distraction = lambda: self.judge.correct(view.video, False)
        if kind == DISTRACTION:
            self.overlay.show_card(view, say("distraction.title"), view.title, next_line(task),
                                   [start, (say("for_study"), study)], CARD_SECONDS)
        elif kind == ASIDE:
            self.overlay.show_card(view, say("aside.title"), view.title, next_line(task),
                                   [start, (say("helps"), study)], CARD_SECONDS)
        elif kind == UNSURE:
            self.overlay.show_card(view, say("unsure.title"), view.title, say("remember"),
                                   [(say("yes_study"), study), (say("no"), distraction)], QUESTION_SECONDS)
        elif kind == GROUP:
            choose = lambda kind: lambda: self.guard.choose(view.key, kind)
            self.overlay.show_card(view, say("group.title", app=view.key.removesuffix(".exe")), say("group.once"),
                                   say("group.change"),
                                   [(say(f"type.{kind}"), choose(kind)) for kind in TYPES], PLANNER_SECONDS)
        elif kind == NUDGE:
            paused = data
            link = f"https://www.youtube.com/watch?v={paused.video}&t={int(paused.position or 0)}s"
            self.overlay.show_card(view, say("nudge.title"), paused_line(ui.look.language, task, position_text(paused.position)), paused.title,
                                   [(say("nudge.continue"), lambda: webbrowser.open(link)), (say("not_now"), lambda: None)],
                                   QUESTION_SECONDS)
        else:
            left = self.scrolls_left()
            if state["locked_until"]:
                title, detail = say("lock.title"), say("lock.until", time=clock(state["locked_until"]))
            else:
                title, detail = say("entry.title"), say("entry.left_one" if left == 1 else "entry.left_many", count=left)
            self.overlay.show_card(view, title, detail, next_line(task),
                                   [start, (say("need_video"), lambda: None)], CARD_SECONDS)

    def reply_to(self, card):
        """The button "Reply", or None for cards that only a button can answer."""
        about_ada = card.kind == NOTICE and card.data.get("title")
        if card.kind in (GROUP, UNSURE, FRIENDS) or about_ada or not sarvam.read_key():
            return None

        def pressed():
            self.deck.closed()
            if card.kind == QUESTION:  # it comes back if it still needs an answer
                self.deck.waiting.insert(0, card)
            self.talk.start(self.overlay.words if card.kind in ABOUT_TASKS else self.overlay.words.partition("\n")[0])
        return say("talk.reply"), pressed

    def open_settings(self):
        self.talk.close()
        self.open_page("settings")

    def close_tab(self, hwnd):
        """Only the button "Close this tab" comes here. ADA never closes anything by herself."""
        self.leaving.put((hwnd, "close"))

    def start_task(self, hwnd):
        """Pause what plays, and open my task in a new tab, or the timetable. The old tab stays."""
        self.leaving.put((hwnd, "pause"))
        link = rules.clean_link(self.store.get("task", {}).get("link"))
        webbrowser.open(link) if link else self.open_page("plan")

    # --- Tray thread ---

    def status(self, _item=None):
        state = rules.fresh(self.feed.state, now_ms())
        if state["locked_until"]:
            return f"Feed locked until {clock(state['locked_until'])}"
        left = self.scrolls_left()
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
        image = logo.draw(64, arrow=False, plate=logo.GREYS if locked else logo.GREENS)
        left = self.scrolls_left()
        ImageDraw.Draw(image).text((32, 32), str(left), anchor="mm", fill="white",
                                   font=ImageFont.truetype("segoeuib.ttf", 48 if left < 10 else 38))
        return image

    def run_tray(self, icon):
        icon.visible = True
        shown = None
        while not self.stopping.wait(1):
            try:
                self.wears = themes.name_of(get_settings(self.store))  # "Same as Windows" can change at any time
                window.paint(DASHBOARD_URL, self.wears)
                text = self.status()
                if (text, self.tracker.session) != shown:
                    icon.icon, icon.title = self.draw_icon(), f"ADA: {text}"
                    icon.update_menu()
                    shown = (text, self.tracker.session)
            except Exception:
                logging.exception("tray")

    # --- Start and stop ---

    def forget(self):
        self.use_settings()
        self.talk.forget()
        self.voice.forget()
        for log in data_dir().glob("ada.log*"):
            log.write_text("")  # ADA still has it open

    def wait_for_page(self):
        """Open the dashboard once it is there. If it never comes, part_failed() says why."""
        if self.server and self.server.started:
            window.show(DASHBOARD_URL)
        else:
            self.root.after(100, self.wait_for_page)

    def serve(self):
        self.server = uvicorn.Server(uvicorn.Config(self.api, host="127.0.0.1", port=PORT, log_config=None))
        self.server.run()
        if not self.stopping.is_set():
            raise RuntimeError("the web server ended")

    def run(self, open_dashboard=False):
        self.api = create_app(self.store, self.tracker, self.settings_changed, self.planner,
                         on_forget=self.forget, alarms=self.alarms, screen=self.screen, goals=self.goals,
                              wanted=self.wanted_page, guard=self.guard, new_version=self.updates, talk=self.talk.start, health=self.health, errors=self.errors.recent,
                              own=self.own, preview=self.preview, sync=self.sync, friends=self.friends)
        for part in (Part("page", self.serve, every=0, patience=None),
                     Part("lock", self.watch, POLL_SECONDS, self.open_eyes, self.let_go, patience=20),
                     Part("timetable", self.keep_time),
                     Part("alarms", self.alarms.tick),
                     Part("guard", self.keep_guard, clean=self.uncover)):
            self.keeper.add(part)
        self.speak(self.voice.prepare)
        if self.store.restored is not None:
            self.tell("data.title", "data.text" if self.store.restored else "data.none", "data.kept", day="/".join(reversed(self.store.restored.split("-"))))
        icon = pystray.Icon("ADA", self.draw_icon(), "ADA", pystray.Menu(
            pystray.MenuItem(self.status, None, enabled=False),
            pystray.MenuItem("Open ADA", lambda: window.show(DASHBOARD_URL), default=True),
            pystray.MenuItem("Talk to ADA", lambda: self.talk.start()),
            pystray.MenuItem(self.session_text, self.toggle_session),
            pystray.MenuItem(self.quit_text, self.ask_to_quit)))
        icon.run_detached(self.run_tray)

        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = lambda *error: logging.error("window", exc_info=error)
        self.overlay = Overlay(self.root, self.start_task, self.close_tab)
        self.follow()
        self.tidy()
        if open_dashboard:
            self.wait_for_page()
        self.moved = self.watched = time.monotonic()
        self.keeper.add(Part("windows", self.watch_windows, every=5))
        threading.Thread(target=self.keeper.watch, daemon=True).start()
        threading.Thread(target=self.sync.run, args=(self.stopping,), daemon=True).start()
        threading.Thread(target=self.friends.run, args=(self.stopping,), daemon=True).start()
        try:
            self.root.mainloop()
        finally:
            self.stopping.set()
            self.alarms.forget()  # only the sound stops. My list stays
            window.close(DASHBOARD_URL)
            self.keeper.parts["lock"].thread.join(3)
            self.blocker.release()
            self.tracker.stop(time.time())
            icon.stop()
            if self.server:
                self.server.should_exit = True


def start_again():
    """A new ADA in the place of this one, which can't be saved."""
    frozen = getattr(sys, "frozen", False)
    subprocess.Popen([sys.executable, *([] if frozen else [str(window.ROOT / "ada.py")]), startup.QUIET])
    os._exit(1)  # everything is saved already, and Windows takes away its windows and hooks


def main(open_dashboard=True):
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels at any display scaling
    name = "ADA-Anti-Doom-App" + ("" if PORT == 8765 else f"-{PORT}")
    only_one = kernel32.CreateMutexW(None, False, name)
    if ctypes.get_last_error() == 183:  # ADA is already running
        if not running.make_room(PORT):
            if open_dashboard:
                window.show(DASHBOARD_URL)
            return
        kernel32.CloseHandle(only_one)
        only_one = kernel32.CreateMutexW(None, False, name)
        window.close(DASHBOARD_URL)  # the older one's
        for _ in range(30):
            if not window.find(DASHBOARD_URL):
                break
            time.sleep(0.1)
    folder = data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    log = RotatingFileHandler(folder / "ada.log", maxBytes=1_000_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(handlers=[log], level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    startup.refresh()
    try:
        app = App()
    except NewerData:
        return complain("Your data comes from a newer version of ADA. Nothing was changed. Install the newest ADA to use it.")
    except Exception:
        logging.exception("start")
        return complain(f"ADA couldn't start. Your data is still in {folder}, and ada.log there says why.")
    logging.getLogger().addHandler(app.errors)
    threading.excepthook = lambda found: logging.error("thread", exc_info=found[:3])
    app.run(open_dashboard)


def complain(text):
    """Before ADA has windows of her own."""
    user32.MessageBoxW(None, text, "ADA", 0x10030)  # a warning sign, in front
