"""Friends: a small board for people who accepted each other. The online part is dashboard/friends.sql, which also counts the points.

It is a guest here. It has a thread and a connection of its own, only borrows the sign-in that sync.py has at the moment, and
never renews it. So if anything here fails or hangs, the lock, the timetable and sync don't notice.
What it sends: for each of the last 8 days which minutes I studied, how many tasks I finished and how often I scrolled.
"""
import logging
import re
import threading
import time
from collections import deque
from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

import httpx
from pydantic import BaseModel, Field

from .focus import engine
from .planner.planner import Refused
from .planner.schedule import DONE

EVERY, OFF_EVERY = 300, 3600   # seconds between two looks. If Friends is off, another laptop of mine may turn it on
SOON, LONGEST_WAIT = 20, 1800  # while I look at the page, and after errors
DAYS = 8                       # today and the 7 days before
NEAR = 60                      # minutes. Whoever is further away than this isn't worth a message
HIDDEN_LETTERS = re.compile("[\x00-\x1f\x7f-\x9f\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff]")

SIGN_IN = "Sign in to your ADA account first."
NOT_NOW = "ADA can't reach Friends just now. Try again in a minute."
CLOCK = "The date on this laptop looks wrong, so your numbers of today may be missing."
NOT_THERE = "Friends isn't available for this account yet."
WAIT = "That were 10 codes in an hour. Please wait a little."
FULL = "One of you has 20 friends already, and that is the most."


def points(minutes, tasks, scrolls):
    """The same rule as ada_points in friends.sql, for the preview before anything is online. A test compares the two."""
    return max(0, min(minutes, 360) + 20 * min(tasks, 5) - 2 * max(scrolls - 10, 0))


def clean_name(name):
    name = " ".join(HIDDEN_LETTERS.sub(" ", name).split())
    if not 2 <= len(name) <= 20:
        raise Refused("A name has 2 to 20 letters.")
    if "@" in name:
        raise Refused("Please don't use an email address as your name. Your friends would see it.")
    return name


def clean_code(code):
    code = re.sub(r"[\s-]", "", code).upper()
    if not re.fullmatch("[2-9A-HJ-NP-Z]{10}", code):
        raise Refused("A friend code has 10 letters and digits, such as ABCDE-23456.")
    return code


def remark(found, here):
    """What the robot could say now: (line, its blanks), or None. here: today's date. Never a word about who is last, and nothing that sounds like blame."""
    me, days = found["me"], found["days"]
    monday = here - timedelta(here.weekday())
    this = [days.get((monday + timedelta(n)).isoformat()) for n in range(here.weekday() + 1)]
    last = [days.get((monday + timedelta(n - 7)).isoformat()) for n in range(here.weekday() + 1)]
    total = lambda week, what: sum(day[what] for day in week if day)
    today = this[-1] or {"minutes": 0, "tasks": 0, "scrolls": 0, "points": 0}
    left = 360 - today["minutes"]   # more than this gives no points, so nobody is sent there

    mine, others = me["week"]["points"], found["board"]
    is_last = bool(others) and mine < min(one["week"]["points"] for one in others)
    whole = here.weekday() and all(last[:-1]) and all(this[:-1])  # full days only, or every morning would look like a bad week
    bad_week = whole and total(this[:-1], "points") < total(last[:-1], "points")
    if not is_last and not bad_week:
        lost = max(0, -(min(today["minutes"], 360) + 20 * min(today["tasks"], 5) - 2 * max(today["scrolls"] - 10, 0)))  # the first minutes only make up for scrolls
        ahead = [(one["week"]["points"] - mine + lost, one) for one in others if one["week"]["points"] > mine and one["today"]["minutes"] >= 30]
        need, one = min(ahead, key=lambda found: found[0], default=(0, None))
        if one and need <= min(NEAR, left):
            return "friends.catch_up", {"name": one["name"], "minutes": one["today"]["minutes"], "need": need}

    if whole and (less := total(last[:-1], "scrolls") - total(this[:-1], "scrolls")) >= 3:
        return "friends.scrolled_less", {"count": less}
    if whole and (more := total(this[:-1], "minutes") - total(last[:-1], "minutes")) >= 10:
        return "friends.studied_more", {"minutes": more}
    if all(last) and today["minutes"] and 0 < (need := total(last, "minutes") - total(this, "minutes")) <= min(NEAR, left):
        return "friends.own_week", {"need": need}
    if me["streak"] >= 3 and (today["minutes"] >= 25 or today["tasks"]):
        return "friends.streak", {"count": me["streak"]}
    return None


class Friends:
    def __init__(self, store, sync, tracker, planner, quiet=lambda: False, show=lambda line, blanks: None, clock=time.time, http=None):
        """quiet(): may the robot speak now? show(line, blanks): it does."""
        self.store, self.sync, self.tracker, self.planner = store, sync, tracker, planner
        self.quiet, self.show, self.clock, self.http = quiet, show, clock, http
        self.working = threading.Lock()   # one round at a time
        self.fresh = deque(maxlen=5000)   # when I scrolled. The lock's thread only puts it here, and can't fail or wait
        self.found, self.whose, self.trouble = None, None, ""  # the newest answer, and of which account
        self.tried, self.wait, self.wanted = 0.0, 0, False

    def scrolled(self):
        self.fresh.append(self.clock())

    # --- What this laptop knows ---

    def _own(self):
        """{"laptop": a random name, "on", "scrolls": {day: how many}}"""
        return self.store.get("friends") or {"laptop": uuid4().hex[:6], "on": False, "scrolls": {}}

    def _save_scrolls(self):
        own = self._own()
        while self.fresh:
            day = date.fromtimestamp(self.fresh.popleft()).isoformat()
            if own["on"]:
                own["scrolls"][day] = own["scrolls"].get(day, 0) + 1
        first = (date.fromtimestamp(self.clock()) - timedelta(DAYS)).isoformat()
        own["scrolls"] = {day: count for day, count in own["scrolls"].items() if day >= first}
        if own["on"]:
            self.store.set("friends", own)

    def _numbers(self, days):
        """The last days on this laptop, as friends.sql wants them. Nothing here holds a lock that the watcher needs."""
        today, own = date.fromtimestamp(self.clock()), self._own()
        starts = {}   # day -> its midnight
        for n in range(days + 1):
            day = today - timedelta(days - 1 - n)
            starts[day] = datetime(day.year, day.month, day.day).timestamp()
        first, *_, end = starts.values()
        seconds = {}  # (day, minute) -> seconds of study in it
        for session in self.store.sessions_since(first):
            for part in self.tracker._timeline(self.store.events(session)):
                if part.state not in engine.EFFECTIVE or part.end <= first:
                    continue
                at = max(part.start, first)
                while at < min(part.end, end):
                    day = date.fromtimestamp(at)
                    minute = int((at - starts[day]) // 60)
                    until = min(part.end, starts[day] + (minute + 1) * 60, starts[day + timedelta(1)])
                    seconds[day, minute] = seconds.get((day, minute), 0) + until - at
                    at = until
        done = [date.fromtimestamp(task.finished) for task in list(self.planner.plan.tasks.values()) if task.state == DONE and task.finished]
        found = []
        for day in list(starts)[:-1]:
            bits = sum(1 << (1439 - minute) for (of, minute), long in seconds.items() if of == day and long >= 30 and minute < 1440)
            found.append({"day": day.isoformat(), "studied": f"{bits:0360x}", "tasks": min(200, done.count(day)), "scrolls": min(5000, own["scrolls"].get(day.isoformat(), 0))})
        return found

    def preview(self):
        """Exactly what friends would see if I turned it on now: only today counts from then on."""
        [today] = self._numbers(1)
        minutes = int(today["studied"], 16).bit_count()
        numbers = {"minutes": minutes, "tasks": today["tasks"], "scrolls": today["scrolls"]}
        return {"today": numbers, "week": {**numbers, "points": points(**numbers)}, "streak": int(minutes >= 25 or today["tasks"] >= 1)}

    # --- Supabase ---

    def _ask(self, function, **what):
        """Raises Refused with the reason."""
        url, key, token = self.sync.state.get("url"), self.sync.state.get("key"), self.sync.token
        if not url or not self.sync.on:
            raise Refused(SIGN_IN)
        if not token:  # sync gets one within seconds
            raise Refused(NOT_NOW)
        self.http = self.http or httpx.Client(timeout=10, follow_redirects=False)
        try:
            answer = self.http.post(f"{url}/rest/v1/rpc/ada_friends{function}", json=what, headers={"apikey": key, "Authorization": f"Bearer {token}"})
            if answer.status_code == 404:
                raise Refused(NOT_THERE)
            answer.raise_for_status()
            return answer.json() if answer.content else None
        except (httpx.HTTPError, ValueError) as error:
            logging.warning("Friends: %s %s", type(error).__name__, getattr(getattr(error, "response", None), "status_code", ""))
            raise Refused(NOT_NOW) from None

    def _ahead(self):
        """Minutes between this laptop's clock and UTC"""
        return round(datetime.fromtimestamp(self.clock()).astimezone().utcoffset().total_seconds() / 60)

    def _account(self):
        return self.sync.state.get("url"), self.sync.state.get("email")

    def _round(self):
        """Send my numbers and get the board. The caller has `working`."""
        self.tried, self.wanted = self.clock(), False
        whose, ahead = self._account(), self._ahead()
        found = self._ask("", ahead=ahead)
        own = self._own()
        if found["on"] != own["on"] or not self.store.get("friends"):
            self.store.set("friends", own := {**own, "on": found["on"], "scrolls": own["scrolls"] if found["on"] else {}})
        if found["on"] and not found["hidden"]:
            days = [day for day in self._numbers(DAYS) if day["day"] >= found["since"]]
            self._ask("_report", laptop=own["laptop"], days=days, ahead=ahead)
            found = self._ask("", ahead=ahead)
        if whose != self._account():  # I signed out in between
            return
        wrong = found["on"] and found["today"] != date.fromtimestamp(self.clock()).isoformat()
        self.found, self.whose, self.trouble = found, whose, CLOCK if wrong else ""
        self.wait = EVERY if found["on"] else OFF_EVERY

    # --- The clock ---

    def tick(self):
        if self.fresh:
            with self.working:
                self._save_scrolls()
        if not self.sync.on:
            self.found, self.wait = None, 0
            return
        now = self.clock()
        gone = now - self.tried
        new_account = self.found is not None and self.whose != self._account()
        if not (new_account or gone >= self.wait or gone < 0 or self.wanted and gone >= SOON) or not self.sync.token:
            return
        with self.working:
            try:
                self._round()
            except Refused as why:
                self.trouble, self.wait = str(why), min(LONGEST_WAIT, max(60, self.wait * 2)) if str(why) != NOT_THERE else OFF_EVERY
                return
        self._speak()

    def _speak(self):
        found = self.found
        if not found or not found["on"] or found["hidden"] or not found["messages"]:
            return
        today = date.fromtimestamp(self.clock())
        if found["today"] != today.isoformat() or not (said := remark(found, today)) or not self.quiet():
            return
        if self._ask("_tell", ahead=self._ahead()):  # once a day, for all my laptops together
            self.show(*said)

    def run(self, stopping):
        while not stopping.wait(1):
            try:
                self.tick()
            except Exception as error:
                self.wait = max(60, self.wait)
                logging.warning("Friends: %s", type(error).__name__)

    # --- The page ---

    def look(self):
        """What the page shows. It never waits for the internet: the thread gets the news."""
        self.wanted = True
        found = self.found if self.sync.on and self.whose == self._account() else None
        return {"signed_in": self.sync.on, "trouble": self.trouble if self.sync.on else "", "found": found,
                "preview": None if found and found["on"] else self.preview()}

    def do(self, function, **what):
        """Something I pressed. Then the page shows the new state at once."""
        with self.working:
            answer = self._ask(function, **what)
            try:
                self._round()
            except Refused as why:  # it is done, and only the news are missing
                self.found, self.trouble, self.wait = None, str(why), 0
            return answer

    def turn_on(self, name, messages):
        self.do("_set", name=clean_name(name), messages=messages, ahead=self._ahead())

    def add(self, code):
        code = clean_code(code)
        if self.found and code == self.found.get("code"):
            raise Refused("That is your own code. Send it to a friend.")
        if self.do("_ask", code=code)["wait"]:
            raise Refused(WAIT)

    def answer(self, own_id, what):
        if self.do("_answer", id=str(own_id), what=what)["full"]:
            raise Refused(FULL)

    def forget(self):
        """After "Delete my data" """
        self.found, self.trouble = None, ""
        self.fresh.clear()


class Me(BaseModel):
    name: str = Field(max_length=100)
    messages: bool = True


class Code(BaseModel):
    code: str = Field(max_length=40)


class Hide(BaseModel):
    on: bool


class Answer(BaseModel):
    what: Literal["accept", "no", "remove", "block", "unblock"]


def add_routes(app, friends):
    @app.get("/api/friends")
    def look():
        return friends.look()

    @app.put("/api/friends")
    def turn_on(me: Me):
        friends.turn_on(me.name, me.messages)
        return friends.look()

    @app.delete("/api/friends")
    def turn_off():
        friends.do("_off")
        return friends.look()

    @app.post("/api/friends/code")
    def new_code():
        friends.do("_code")
        return friends.look()

    @app.put("/api/friends/hide")
    def hide(what: Hide):
        friends.do("_hide", hide=what.on, ahead=friends._ahead())
        return friends.look()

    @app.post("/api/friends/ask")
    def add(what: Code):
        friends.add(what.code)
        return friends.look()

    @app.post("/api/friends/{own_id}")
    def answer(own_id: UUID, what: Answer):
        friends.answer(own_id, what.what)
        return friends.look()
