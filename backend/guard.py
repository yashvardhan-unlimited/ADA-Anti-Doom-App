"""The Guard: fun is fine while my tasks are safe. It decides what to say about the app or website in front, and when.

No windows and no sound in here. app.py shows its cards and its cover. ADA never closes an app.
"""
import threading
import time
from dataclasses import dataclass
from typing import Literal, NamedTuple

from fastapi import HTTPException
from pydantic import BaseModel, Field, model_validator

from .focus.groups import GROUPS, TYPES, type_of
from .planner.schedule import day_of, day_start
from .timing import NUDGE_GAP_SECONDS

GUARDED = ("social", "chat", "music", "games", "movies", "other")  # Study and Work have no limit
CHECKED = ("social", "games", "movies", "other")                   # what may keep me from a task
ASK_SECONDS = 5 * 60        # an app I use for longer than this, and that ADA doesn't know
CLOSE_SECONDS = 30 * 60     # less spare time than this: say when I need to stop
SETTLE_SECONDS = 60         # a short look at something isn't worth a word
MORE_MINUTES, MORE_TIMES = 5, 2
WAIT_MINUTES = 15
UNLOCK_SECONDS = 30
NEAR, OVER, STOP, SPARE = "near", "over", "stop", "spare"


class Limit(BaseModel):
    """Minutes a day. None: no limit."""
    near: int | None = Field(None, ge=1, le=1440)  # the heads-up
    most: int | None = Field(None, ge=1, le=1440)

    @model_validator(mode="after")
    def in_order(self):
        if self.near and self.most and self.near > self.most:
            self.near = self.most
        return self


Kind = Literal[GUARDED]
Strength = Literal["gentle", "firm", "strict"]
LIMITS = {"social": Limit(near=30, most=45), "games": Limit(near=45, most=60)}


class Rules(BaseModel):
    limits: dict[Kind, Limit] = {}
    apps: dict[str, Limit] = Field({}, max_length=100)  # for one app or website
    strength: dict[Kind, Strength] = {}

    def of(self, kind):
        return self.limits.get(kind) or LIMITS.get(kind) or Limit()


class AppType(BaseModel):
    key: str = Field(min_length=1, max_length=200)
    type: Literal[TYPES]


def get_rules(store):
    return Rules(**store.get("guard", {}))


@dataclass(frozen=True)
class Advice:
    """One card. what: the type or app that the limit is for. task: its id. at: when I have to stop."""
    kind: str
    key: str            # the app or website it is about
    what: str = ""
    seconds: float = 0  # how long I used it today
    most: int = 0
    task: str = ""
    title: str = ""     # the task's name
    at: float = 0
    moves: tuple = None  # what moving the task would change, for lines.changes. None: it can't move
    aloud: bool = False


class Cover(NamedTuple):
    key: str            # the app or website to cover
    what: str
    most: int           # the limit in minutes
    left: int           # how often I can still take 5 more minutes
    unlock_at: float    # when the emergency unlock is done, or 0
    made: float         # a cover that isn't renewed goes away


class Guard:
    def __init__(self, store, planner, clock=time.time, show=lambda advice: None, in_call=lambda: False):
        self.store, self.planner, self.clock, self.show, self.in_call = store, planner, clock, show, in_call
        self.lock = threading.RLock()
        self.since = "", 0.0     # the kind of fun in front, and since when
        self.told_at = float("-inf")  # the last reminder, from anyone in ADA
        self.cover = None
        self.presses = False     # fun is in front, and a limit or a task is close. For the robot

    # --- Today ---

    def _today(self, now):
        """What I pressed and what ADA said today. It is saved, so a restart doesn't give me more minutes."""
        day = day_of(now, self.planner.hours()).isoformat()
        found = self.store.get("guard_day", {})
        return found if found.get("day") == day else {
            "day": day, "said": [], "hushed": [], "more": {}, "until": {}, "unlock": {}, "wait": 0}

    def _note(self, change):
        with self.lock:
            now = self.clock()
            today = self._today(now)
            change(today, now)
            self.store.set("guard_day", today)

    def kind_of(self, key):
        return type_of(key, self.store.get("types", {}), self.store.get("groups", {}))

    def used(self, now):
        """Seconds today for each type, and for each app and website."""
        start, total = day_start(day_of(now, self.planner.hours()), self.planner.hours()), {}
        for a, b, key in self.store.stays(start, now + 1):
            for name in (self.kind_of(key), key):
                total[name] = total.get(name, 0) + b - max(a, start)
        return total

    # --- Once per second ---

    def tick(self, key, kind, here=True):
        """key: the app or website in front. kind: its type, or None if it isn't known. here: I'm using or watching it."""
        with self.lock:
            now = self.clock()
            if kind not in GUARDED or not here:
                self.since, self.cover, self.presses = ("", now), None, False
                return
            if self.since[0] != kind:
                self.since = kind, now
            rules, today, used = get_rules(self.store), self._today(now), self.used(now)
            strength = rules.strength.get(kind, "firm")
            # An app's own limit goes first, then the one of its type.
            limits = [(what, limit) for what, limit in ((key, rules.apps.get(key)), (kind, rules.of(kind))) if limit]
            over = [(what, limit) for what, limit in limits if limit.most and used.get(what, 0) >= limit.most * 60]
            near = [(what, limit) for what, limit in limits if limit.near and used.get(what, 0) >= limit.near * 60]
            self.cover = self._cover(key, over, today, now) if strength == "strict" else None
            self.presses = any(what not in today["hushed"] for what, _ in over + near) or self._task_is_close(kind, today, now)
            if self.cover or now - self.told_at < NUDGE_GAP_SECONDS:
                return
            advice = (self._task_check(key, kind, today, now) or self._limit(OVER, key, over, used, today, now)
                      or self._limit(NEAR, key, near, used, today, now))
            if advice:
                self.told_at = now
                self.show(Advice(**{**advice.__dict__, "aloud": strength != "gentle"}))

    def _task_is_close(self, kind, today, now):
        found = self.planner.spare() if kind in CHECKED and now >= today["wait"] else None
        return bool(found and found[0].id not in today["hushed"] and found[1] - now < CLOSE_SECONDS)

    def _cover(self, key, over, today, now):
        for what, limit in over:
            unlock_at = today["unlock"].get(what, 0)
            if now < today["until"].get(what, 0) or (unlock_at and now >= unlock_at) or self.in_call():
                continue
            return Cover(key, what, limit.most, MORE_TIMES - today["more"].get(what, 0), unlock_at, now)
        return None

    def _limit(self, kind, key, reached, used, today, now):
        """The heads-up comes once a day. The limit comes again until I stop, or say "Not today"."""
        for what, limit in reached:
            if what in today["hushed"] or what in today["unlock"] or now < today["until"].get(what, 0) or (kind == NEAR and what in today["said"]):
                continue
            if what not in today["said"]:
                self._note(lambda day, now: day["said"].append(what))
            waiting = self.planner.spare()
            return Advice(kind, key, what, used[what], limit.most or 0, task=waiting[0].id if waiting else "",
                          title=waiting[0].title if waiting else "")
        return None

    def _task_check(self, key, kind, today, now):
        if kind not in CHECKED or now - self.since[1] < SETTLE_SECONDS or now < today["wait"]:
            return None
        found = self.planner.spare()
        if not found or found[0].id in today["hushed"] or found[1] - now >= CLOSE_SECONDS:
            return None
        task, stop = found
        if stop - now >= 60:  # the planner reads the clock a moment later, so its "now" is a little in the future
            mark = f"stop {task.id}"
            if mark in today["said"]:
                return None
            self._note(lambda day, now: day["said"].append(mark))
            return Advice(STOP, key, task=task.id, title=task.title, at=stop)
        moves = self.planner.postponed(task.id)
        return Advice(SPARE, key, task=task.id, title=task.title, at=stop, moves=moves and tuple(moves))

    def should_ask(self, key):
        """True once ever for each app that ADA doesn't know, after I used it for more than 5 minutes today."""
        with self.lock:
            asked = self.store.get("asked_groups", [])
            if self.kind_of(key) or key in asked or self.used(self.clock()).get(key, 0) <= ASK_SECONDS:
                return False
            self.store.set("asked_groups", [*asked, key])
            return True

    # --- My answers ---

    def not_today(self, what):
        """what: a task, a type or an app"""
        self._note(lambda day, now: day["hushed"].append(what))

    def wait(self):
        """15 more minutes"""
        self._note(lambda day, now: day.update(wait=now + WAIT_MINUTES * 60))

    def more(self, what):
        """5 more minutes, twice a day"""
        def change(day, now):
            if day["more"].get(what, 0) < MORE_TIMES:
                day["more"][what] = day["more"].get(what, 0) + 1
                day["until"][what] = now + MORE_MINUTES * 60
                self.cover = None
        self._note(change)

    def unlock(self, what):
        """The emergency unlock: open again after 30 seconds, for the rest of the day."""
        self._note(lambda day, now: day["unlock"].setdefault(what, now + UNLOCK_SECONDS))

    # --- The page ---

    def look(self):
        with self.lock:
            now, rules = self.clock(), get_rules(self.store)
            used, found = self.used(now), self.planner.spare()
            limits = [(kind, rules.of(kind)) for kind in GUARDED] + list(rules.apps.items())
            return {
                "rows": [{"what": what, "app": what not in GUARDED, "near": limit.near, "most": limit.most, "used": used.get(what, 0),
                          "strength": rules.strength.get(what, "firm")} for what, limit in limits],
                "spare": found and {"title": found[0].title, "stop": found[1], "seconds": max(0, found[1] - now)}}

    def choose(self, key, kind):
        """What this app is. Its group follows, so the focus tracker knows it too."""
        with self.lock:
            self.store.set("types", {**self.store.get("types", {}), key: kind})
            groups = {k: group for k, group in self.store.get("groups", {}).items() if k != key}
            self.store.set("groups", {**groups, key: GROUPS[kind]} if GROUPS[kind] else groups)


def add_routes(app, guard):
    @app.get("/api/guard")
    def look():
        return guard.look()

    @app.put("/api/guard")
    def change(rules: Rules):
        guard.store.set("guard", rules.model_dump())

    @app.put("/api/types")
    def set_type(choice: AppType):
        if guard.kind_of(choice.key) == "neutral":
            raise HTTPException(422, "ADA leaves that one alone.")
        guard.choose(choice.key, choice.type)
