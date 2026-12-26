"""What the robot notices about me, as signals for pet.react. No windows and no clock of its own.

It knows only when the last input was, where the mouse is, and what ADA knows anyway. It never learns which key I pressed,
it never listens to any sound, and it keeps nothing.
"""
import re
from collections import deque
from datetime import datetime, timedelta

from .focus.engine import AWAY_SECONDS
from .focus.groups import READERS
from .planner.schedule import free_time

SETTLE_SECONDS = 2             # a new app counts after so long
SCROLL_SECONDS, BACK_SECONDS, DIZZY_SECONDS = 1.5, 2.4, 2
STRETCH_SECONDS, PROUD_SECONDS, PLUG_SECONDS = 1.8, 5, 6
SWITCHES, SWITCH_SECONDS = 8, 120
FOCUS_SECONDS, BREAK_SECONDS = 600, 60  # so much typing, with pauses that are shorter than this
STREAK_SECONDS = 25 * 60
LOW_PERCENT = 20
MOST_TAPS = 7                  # per second. More can't be seen at 15 pictures per second


class Typing:
    """Am I typing? Windows only says when the last input was, not what. Input with gaps in it, while the mouse rests, is likely typing.

    ponytail: a mouse wheel that turns in steps looks the same. A touchpad doesn't, because it sends input all the time."""
    LOOK, STAY = 1.2, 2.5

    def __init__(self):
        self.last = self.pointer = None
        self.seen = deque()  # (when, was there input) while the mouse rested
        self.taps, self.until = 0.0, 0.0
        self.first = self.latest = self.typed = 0.0  # this stretch of typing: its first and latest input, and how long I typed in it

    def see(self, now, last_input, pointer):
        fresh = self.last not in (None, last_input)
        if pointer != self.pointer:
            self.seen.clear()
        else:
            self.seen.append((now, fresh))
        while self.seen and now - self.seen[0][0] > self.LOOK:
            self.seen.popleft()
        self.last, self.pointer = last_input, pointer

        moments = [when for when, was in self.seen if was]
        gaps = sum(not was and moments[0] < when < moments[-1] for when, was in self.seen) if moments else 0
        keys = gaps * 4 >= len(moments)
        going = now < self.until
        if fresh and keys and len(moments) >= (1 if going else 5):
            if now - self.latest > BREAK_SECONDS:
                self.first, self.typed = moments[0], 0.0
            elif going:
                self.typed += now - self.latest
            self.latest, self.until = now, now + self.STAY
        self.taps = min(MOST_TAPS, len(moments) / self.LOOK / 2) if now < self.until and keys else 0.0  # a key goes down and up
        return now < self.until

    def focused(self, now):
        return now < self.until and now - self.first >= FOCUS_SECONDS


class Senses:
    def __init__(self):
        self.keys = Typing()
        self.until = {}                 # signal -> when it ends
        self.doing, self.wants = None, (None, 0.0)
        self.front, self.switches = "", deque()
        self.left = self.plugged = self.streak = None
        self.last_input, self.input_at, self.slept, self.typed = None, float("-inf"), False, False

    @property
    def taps(self):
        return self.keys.taps

    def see(self, now, last_input, pointer, front="", doing="", left=0, idle=0, playing=False, plugged=None, percent=None, streak=0):
        """front: the app or website, or "" for one that doesn't count. left: scrolls. streak: seconds of study without drifting."""
        begin = lambda signal, seconds: self.until.__setitem__(signal, now + seconds)

        if self.last_input not in (None, last_input):
            self.input_at = now
        self.last_input = last_input
        idle = min(idle, now - self.input_at)
        if idle < 1 and self.slept:
            begin("back", BACK_SECONDS)
        self.slept = idle >= AWAY_SECONDS and not playing

        typing = self.keys.see(now, last_input, pointer)
        if self.typed and not typing and self.keys.typed >= 10:
            begin("stopped", STRETCH_SECONDS)
            self.keys.typed = 0.0
        elif typing:
            self.until.pop("stopped", None)
        self.typed = typing

        if self.doing is None:
            self.doing = doing
        if doing != self.wants[0]:
            self.wants = doing, now
        if now - self.wants[1] >= SETTLE_SECONDS:
            self.doing = doing

        if front and front != self.front:
            if self.front:
                self.switches.append(now)
            self.front = front
        while self.switches and now - self.switches[0] > SWITCH_SECONDS:
            self.switches.popleft()
        if len(self.switches) > SWITCHES:
            self.switches.clear()
            begin("dizzy", DIZZY_SECONDS)

        if self.left is not None and left < self.left:
            begin("scrolled", SCROLL_SECONDS)
        self.left = left
        if plugged and self.plugged is False:
            begin("plug", PLUG_SECONDS)
        self.plugged = plugged
        if self.streak is not None and streak // STREAK_SECONDS > self.streak // STREAK_SECONDS:
            begin("proud", PROUD_SECONDS)
        self.streak = streak

        on = lambda signal: now < self.until.get(signal, 0)
        low = plugged is False and percent is not None and percent <= LOW_PERCENT
        return {"typing": typing, "focused": self.keys.focused(now), "stopped": on("stopped"), "doing": self.doing, "dizzy": on("dizzy"),
                "scrolled": on("scrolled"), "back": on("back"), "proud": on("proud"), "idle": idle, "playing": playing,
                "power": "plug" if on("plug") else "low" if low else ""}


def is_pdf(url):
    """Does this address end in .pdf? Nothing of it is kept."""
    return re.search(r"\.pdf$", re.split(r"[?#]", url)[0], re.I) is not None


def doing_of(shorts=False, key="", kind=None, pdf=False, video=None, label=None, plays=False):
    """What I'm doing, as far as the app or website in front tells. label: what ADA thinks of the video. plays: it isn't paused."""
    if shorts:
        return "shorts"
    if pdf or key in READERS:
        return "reading"
    if kind == "games":
        return "game"
    if video:
        return {"study": "lesson", "distraction": "film"}.get(label, "") if plays else ""
    return "film" if kind == "movies" and plays else ""


def is_night(moment, hours):
    """After my free hours, and late: from 9 PM to 5 AM."""
    now = datetime.fromtimestamp(moment)
    day = now.date() - timedelta(days=now.hour < 5)
    return (now.hour >= 21 or now.hour < 5) and moment >= free_time(day, hours)[1]
