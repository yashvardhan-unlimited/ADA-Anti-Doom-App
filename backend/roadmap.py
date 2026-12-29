"""Turns a goal into a plan of weeks, and feeds it to the timetable, seven days at a time.

Sarvam 105B only writes the first draft (sarvam/roadmap_llm.py). Everything here is plain code: it finds the times, counts what is done,
and spreads what I missed. The timetable is the truth about open work, and a plan only remembers which tasks belong to it.
"""
import logging
import math
import re
import uuid
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, BaseModel, Field

from . import sarvam
from .goals import Text
from .planner.api import Day, ask_sarvam
from .planner.guess import _day
from .planner.planner import Refused
from .planner.rearrange import length
from .planner.schedule import (CHECK, DONE, MISSED, OPEN, PLANNED, SESSION, Block, Task, as_day, day_of, day_range, gaps, is_busy,
                               round_up)
from .sarvam import roadmap_llm

AHEAD = 7            # so many days are in the timetable
LEAST, LONGEST = 10, 90  # minutes at a stretch
MOST_DAYS = 26 * 7
MOST_PLANS = 10
VIDEOS = re.compile(r"\b(?:playlist|videos?|lectures?|episodes?|youtube)\b", re.I)


# --- What a plan looks like in the store ---

def _fives(minutes):
    """The timetable goes in steps of 5 minutes."""
    return -(-minutes // 5) * 5



Minutes = Annotated[int, Field(ge=5, le=6000), AfterValidator(_fives)]
Daily = Annotated[int, Field(ge=15, le=480), AfterValidator(_fives)]
Name = Annotated[Text, Field(max_length=60)]


class Part(BaseModel):
    task: str
    minutes: int
    done: str = ""        # the day I did it


class NewTopic(BaseModel):
    title: Annotated[Text, Field(max_length=120)]
    minutes: Minutes
    week: int = Field(ge=0, le=60)


class Topic(NewTopic):
    id: str
    mine: str = ""        # the day I ticked it here, and not in the timetable
    parts: list[Part] = []


class NewRoad(BaseModel):
    goal: Text
    name: Name
    minutes: Daily        # for each day
    until: Day
    topics: list[NewTopic] = Field(min_length=1, max_length=200)


class Road(NewRoad):
    id: str
    since: Day            # counted from here, with `had` minutes done before
    had: int = 0
    asked: dict[str, int] = {}  # minutes that ADA put on each day, without the extra ones
    looked: str = ""      # the last day that was brought up to date
    note: str = ""
    topics: list[Topic]


class Draft(BaseModel):
    goal: Text
    know: str = Field("", max_length=1000)
    minutes: Daily
    until: Day
    syllabus: str = Field("", max_length=8000)
    videos: int | None = Field(None, ge=1, le=500)
    video_minutes: int | None = Field(None, ge=1, le=600)


class Goal(BaseModel):
    goal: Text


class Change(BaseModel):
    until: Day | None = None
    topic: str | None = None
    done: bool = False


# --- Counting ---

def _did(topic, before=None):
    """Minutes of this topic that are done, before this day or in all."""
    counts = lambda day: bool(day) and (before is None or day < before)
    if counts(topic.mine):
        return topic.minutes
    return min(topic.minutes, sum(p.minutes for p in topic.parts if counts(p.done)))


_done = lambda topic: _did(topic) >= topic.minutes
_all_done = lambda road, before=None: sum(_did(t, before) for t in road.topics)
_left = lambda road: sum(t.minutes for t in road.topics) - _all_done(road)
_half = lambda road: road.minutes // 10 * 5  # the most extra minutes for one day: never more than 1.5 times mine
nice = lambda day: f"{as_day(day).day} {as_day(day):%B}"


def _behind(road, today):
    """Minutes that ADA put on the days before today and I didn't do."""
    days = max(0, min((today - road.since).days, 2 * MOST_DAYS))
    asked = sum(road.asked.get(str(road.since + timedelta(days=n)), road.minutes) for n in range(days))
    return max(0, min(asked - (_all_done(road, str(today)) - road.had), _left(road)))


def _learn(road, plan, hours):
    """What I ticked off in the timetable, or unticked."""
    for topic in road.topics:
        for part in topic.parts:
            task = plan.tasks.get(part.task)
            if task:
                part.done = "" if task.state != DONE else part.done or str(day_of(task.finished, hours) if task.finished else as_day(task.day))


def _open(road, plan):
    """(topic, part, task) for all work that still stands in the timetable"""
    return [(topic, part, plan.tasks[part.task]) for topic in road.topics for part in topic.parts
            if part.task in plan.tasks and plan.tasks[part.task].state == OPEN]


def _on_day(plan, task, hours):
    planned = plan.of(task.id, PLANNED) or plan.of(task.id, CHECK)
    return day_of(planned[0].start, hours) if planned else as_day(task.day)


def _stays(plan, task, now, first, hours):
    """I chose its time, it is running, ADA waits for my answer about it, or it is on a day before `first`, which is not over yet."""
    blocks = plan.of(task.id, PLANNED)
    if plan.of(task.id, CHECK) or any(b.start <= now for b in blocks) or task.start is not None and any(b.end > now for b in blocks):
        return True
    return bool(blocks) and day_of(now, hours) <= day_of(blocks[0].start, hours) < first


def _take_out(plan, tasks):
    """What I missed stays in the history of its day."""
    seen = {t.id for t in tasks if plan.of(t.id, MISSED)}
    gone = {t.id for t in tasks} - seen
    plan = plan.without(lambda b: b.task in gone or b.task in seen and b.state != MISSED)
    plan = replace(plan, tasks={key: t for key, t in plan.tasks.items() if key not in gone})
    return plan.with_task(*(replace(t, state=MISSED, missed=False, asking=False) for t in tasks if t.id in seen))


# --- Into the timetable ---

def _free(plan, day, now, hours, after=0):
    busy = [b for b in plan.blocks if is_busy(plan, b, now)]
    return [(start, end) for start, end in gaps(day, busy, hours, max(now, after)) if end - start >= LEAST * 60]


def _piece(left, room):
    """How much of a topic goes next. Never leaves a crumb."""
    size = min(left, room, LONGEST)
    if 0 < left - size < LEAST:
        size = left - LEAST
    return size if size >= LEAST or size == left else 0


def _fill(road, plan, now, hours, first, again):
    """The timetable with this plan's work for the seven days from `first`. It never moves anything else.

    again: put my open work in new places, because its order or its lengths changed. Or else it stays, and only what is missing comes along."""
    today, behind = day_of(now, hours), _behind(road, day_of(now, hours))
    over = [task for topic, part, task in _open(road, plan) if _done(topic) or not plan.of(task.id, PLANNED, CHECK)
            or again and not _stays(plan, task, now, first, hours)]
    plan = _take_out(plan, over)
    planned, last = {}, max((t.week for t in road.topics), default=0)
    for topic, part, task in _open(road, plan):
        day = _on_day(plan, task, hours)
        planned[day] = planned.get(day, 0) + part.minutes
        topic_left = planned.setdefault(topic.id, 0)
        planned[topic.id] = topic_left + part.minutes
    queue = [[t, t.minutes - _did(t) - planned.get(t.id, 0)] for t in road.topics if not _done(t)]
    for day in (first + timedelta(days=n) for n in range(AHEAD)):
        if day > road.until:
            break
        extra = min(_half(road), behind) if day >= today else 0
        behind -= extra
        did = _all_done(road) - _all_done(road, str(day)) if day == today else 0
        have, after = planned.get(day, 0) + did, 0
        room = road.minutes + extra - have
        for item in queue:
            topic = item[0]
            while item[1] > 0 and room >= LEAST:
                size, free = _piece(item[1], room), _free(plan, day, now, hours, after)
                if not size or not free:
                    break
                start, end = next((gap for gap in free if gap[1] - gap[0] >= size * 60), max(free, key=lambda gap: gap[1] - gap[0]))
                size = _piece(item[1], min(size, int(end - start) // 300 * 5))
                if not size:
                    break
                task = Task(topic.title, SESSION, str(day), size, notes=f"{road.name}, week {topic.week + 1}" if last else road.name)
                block = Block(task.id, start, start + size * 60)
                plan, after = plan.with_task(task).with_block(block), block.end
                topic.parts.append(Part(task=task.id, minutes=size))
                item[1] -= size
                room -= size
                have += size
            if item[1] > 0:
                break  # one topic after the other
        road.asked[str(day)] = min(road.minutes, have)
    return plan


# --- Does it fit? ---

def _fits(road, plan, now, hours, begin):
    """"" if what is left fits before the end, or the day to offer as a later one. None: not even in a year."""
    left, catching = _left(road), _behind(road, day_of(now, hours))
    if left <= 0:
        return ""
    mine = {task.id for _, _, task in _open(road, plan)}
    others = replace(plan, blocks=tuple(b for b in plan.blocks if b.task not in mine))
    usual = fast = 0
    offer = None
    for day in (begin + timedelta(days=n) for n in range(365)):
        free = sum(int(end - start) // 300 * 5 for start, end in _free(others, day, now, hours))
        extra = min(_half(road), catching)
        usual, fast, catching = usual + min(road.minutes, free), fast + min(road.minutes + extra, free), catching - extra
        if day <= road.until and fast >= left:
            return ""
        if usual >= left:
            offer = str(max(day, road.until))
            break
    return offer


def _first_day(road, plan, now, hours):
    """Today, if there is still room for a whole day's work. Or else tomorrow, and today doesn't count as missed."""
    today = day_of(now, hours)
    return today if sum(end - start for start, end in _free(plan, today, now, hours)) >= road.minutes * 60 else today + timedelta(days=1)


def _sentence(road, plan, now, hours, behind):
    """What to tell me about today, firm but kind."""
    today = day_of(now, hours)
    if not behind:
        return ""
    placed = sum(part.minutes for _, part, task in _open(road, plan) if _on_day(plan, task, hours) == today)
    longer, missed, day = placed - road.minutes, 0, today - timedelta(days=1)
    while day >= road.since and road.asked.get(str(day), road.minutes) and _all_done(road, str(day + timedelta(days=1))) == _all_done(road, str(day)):
        missed, day = missed + 1, day - timedelta(days=1)
    why = "You missed yesterday" if missed == 1 else f"You missed the last {missed} days" if missed else f"You're {length(behind) if behind >= 60 else f'{behind} minutes'} behind"
    if longer <= 0:
        return f"{why}. Today has no room for more, so the next days take it."
    return f"{why}, so today is {longer} minutes longer."


class Roadmaps:
    """My goals with a plan. It only uses the lock of the timetable, so "Delete my data" waits for it too."""

    def __init__(self, planner):
        self.planner, self.store, self.clock = planner, planner.store, planner.clock

    # --- Reading and writing ---

    def _roads(self):
        found = []
        for raw in self.store.get("roadmaps", []):
            try:
                found.append(Road(**raw))
            except Exception:  # from a newer ADA, or damaged. It stays in the store as it is
                logging.warning("goal plans: one can't be read")
        return found

    def _find(self, road_id):
        for road in self._roads():
            if road.id == road_id:
                return road
        raise HTTPException(404, "That plan is gone.")

    def _keep(self, road):
        kept, raw = road.model_dump(mode="json"), self.store.get("roadmaps", [])
        same = [isinstance(one, dict) and one.get("id") == road.id for one in raw]
        self.store.set("roadmaps", [kept if is_it else one for one, is_it in zip(raw, same)] if any(same) else [*raw, kept])

    def _write(self, road, first, again, text=""):
        """Bring the timetable and the plan up to date: both, or neither."""
        before = self.store.get("roadmaps")

        def make(plan, now, hours):
            _learn(road, plan, hours)
            new = _fill(road, plan, now, hours, first, again)
            self._keep(road)  # before the timetable: without its tasks a plan is still right, but tasks without their plan would come twice
            return new
        try:
            self.planner.put(make, text)
        except Exception:
            self.store.set("roadmaps", before or [])
            raise

    # --- What I do ---

    def use(self, new):
        with self.planner.lock:
            if len(self.store.get("roadmaps", [])) >= MOST_PLANS:
                raise Refused(f"You have {MOST_PLANS} plans already. Delete one first.")
            plan, now, hours = self.planner.plan, self.clock(), self.planner.hours()
            today = day_of(now, hours)
            if not today <= new.until <= today + timedelta(days=MOST_DAYS):
                raise Refused("The end has to be in the next 26 weeks.")
            values = new.model_dump()
            road = Road(**{**values, "topics": [{**topic, "id": uuid.uuid4().hex[:12]} for topic in values["topics"]]}, id=uuid.uuid4().hex[:12], since=today)
            road.since = begin = _first_day(road, plan, now, hours)
            later = _fits(road, plan, now, hours, begin)
            if later != "":
                needs = f"This plan needs {length(_left(road))}. With {road.minutes} minutes a day that doesn't fit before {nice(new.until)}."
                return {"id": None, "later": later, "text": needs if later else needs + " Choose more minutes a day, or delete some lines."}
            road.looked = str(today)
            self._write(road, begin, True, f"{road.name}: the next {AHEAD} days are in your timetable.")
            return {"id": road.id, "later": "", "text": ""}

    def change(self, road_id, change):
        with self.planner.lock:
            road, plan, now, hours = self._find(road_id), self.planner.plan, self.clock(), self.planner.hours()
            today = day_of(now, hours)
            _learn(road, plan, hours)
            if change.topic:
                topic = next((t for t in road.topics if t.id == change.topic), None)
                if not topic:
                    raise HTTPException(404, "That line is gone.")
                topic.mine = str(today) if change.done else ""
                if not change.done:  # its finished work stays in my history, but doesn't count for this any more
                    topic.parts = [p for p in topic.parts if not p.done]
            if change.until:
                if not today <= change.until <= today + timedelta(days=2 * MOST_DAYS):
                    raise Refused("Choose a later day.")
                road.until, road.since, road.asked, road.note = change.until, today, {}, ""
                road.had = _all_done(road, str(today))
            self._write(road, today, True, f"{road.name}: the timetable follows your change.")

    def remove(self, road_id):
        with self.planner.lock:
            road = self._find(road_id)
            self.planner.put(lambda plan, now, hours: _take_out(plan, [task for _, _, task in _open(road, plan)]), f"The plan for {road.name} is deleted.")
            self.store.set("roadmaps", [one for one in self.store.get("roadmaps", []) if not isinstance(one, dict) or one.get("id") != road_id])

    # --- What ADA does by herself ---

    def tick(self):
        """Often. Whatever goes wrong here stays here: the lock and the timetable go on."""
        try:
            with self.planner.lock:
                for road in self._roads():
                    self._look_after(road)
        except Exception:
            logging.exception("goal plans")

    def _look_after(self, road):
        plan, now, hours = self.planner.plan, self.clock(), self.planner.hours()
        today = day_of(now, hours)
        _learn(road, plan, hours)
        off = self._off(road, plan, now, hours)
        if road.looked < str(today):
            behind = _behind(road, today)
            road.looked = str(today)
            self._write(road, max(today, road.since), behind > 0 or off is not None)
            road.note = _sentence(road, self.planner.plan, now, hours, behind)
            later = _fits(road, self.planner.plan, now, hours, max(today, road.since))
            if later != "":
                road.note = f"{road.name} can't be finished by {nice(road.until)} any more. Choose a later end."
            self._keep(road)
            if road.note:
                text = road.note if road.note.startswith(road.name) else f"{road.name}: {road.note}"
                self.planner.tell(text)
                self.store.set("roadmap_news", [*self.store.get("roadmap_news", []), text][-3:])
        elif off is not None:  # the timetable moved what I missed today to a day that is full, or I pressed Undo
            self._write(road, off, True)

    def _off(self, road, plan, now, hours):
        """The first day from today that ADA has to fill again, or None: it has more than 1.5 times my minutes, or a topic stands there twice after an Undo.
        What I put there myself doesn't count, or ADA would plan again every minute."""
        today, days, topics = day_of(now, hours), {}, {}
        for topic, part, task in _open(road, plan):
            day, moves = _on_day(plan, task, hours), not _stays(plan, task, now, today, hours)
            for found, key, most in ((days, day, road.minutes + _half(road)), (topics, topic.id, topic.minutes - _did(topic))):
                one = found.setdefault(key, [0, False, day, most])
                found[key] = [one[0] + part.minutes, one[1] or moves, min(one[2], day), most]
        return min((max(day, today) for minutes, moves, day, most in [*days.values(), *topics.values()] if minutes > most and moves), default=None)

    def news(self):
        """What to tell me once, or None."""
        with self.planner.lock:
            found = self.store.get("roadmap_news", [])
            if found:
                self.store.set("roadmap_news", [])
            return "\n".join(found) or None

    # --- What the page shows ---

    def look(self):
        with self.planner.lock:
            return {"roads": [self._row(road) for road in self._roads()]}

    def _row(self, road):
        plan, now, hours = self.planner.plan, self.clock(), self.planner.hours()
        _learn(road, plan, hours)
        done, total = sum(map(_done, road.topics)), len(road.topics)
        percent = done * 100 // total
        today = day_of(now, hours)
        later = _fits(road, plan, now, hours, max(today, road.since))
        note = f"{road.name} can't be finished by {nice(road.until)} any more. Choose a later end." if later != "" else road.note if done < total and "any more" not in road.note else ""
        start, end = day_range(today, hours)
        return {"id": road.id, "goal": road.goal, "name": road.name, "minutes": road.minutes, "until": str(road.until), "done": done, "of": total, "percent": percent,
                "line": f"{road.name}: {done} of {total} topics, {percent}%", "note": note, "later": later or "",
                "today": sum(part.minutes for _, part, task in _open(road, plan) if any(start <= b.start < end for b in plan.of(task.id, PLANNED))),
                "topics": [{"id": t.id, "title": t.title, "minutes": t.minutes, "week": t.week, "done": _done(t)} for t in road.topics]}


# --- The page's part ---

def questions(goal, today):
    """What ADA has to ask, at most three things. A playlist's length comes first, because she never guesses that."""
    until, _ = _day(goal, today)
    until = until if until and until > today else None
    asked = ["videos"] * bool(VIDEOS.search(goal)) + ["know", "minutes"] + ["until"] * (not until)
    if len(asked) > 3:
        asked.remove("know")
    return {"ask": asked, "until": str(until or "")}


def add_routes(app, roads, make=roadmap_llm.make_plan):
    """make(...) asks Sarvam for a draft. Nothing is saved before I press "Use this plan"."""
    today = lambda: day_of(roads.clock(), roads.planner.hours())

    @app.get("/api/roadmaps")
    def look():
        return roads.look()

    @app.post("/api/roadmaps/questions")
    def ask(new: Goal):
        return questions(new.goal, today())

    @app.post("/api/roadmaps/draft")
    def draft(new: Draft):
        days = (new.until - today()).days  # from tomorrow, so today is a day to spare
        if not 1 <= days <= MOST_DAYS:
            raise Refused("The end has to be in the next 26 weeks, and not today.")
        if VIDEOS.search(new.goal) and not (new.videos and new.video_minutes):
            raise Refused("How many videos are there, and about how long is each? ADA doesn't guess that.")
        videos = (new.videos, new.video_minutes) if new.videos and new.video_minutes else None
        if videos:
            work = new.videos * new.video_minutes
            needs = math.ceil(work / new.minutes / roadmap_llm.FULL)
            if needs > days:
                raise Refused(f"{new.videos} videos of {new.video_minutes} minutes are {length(work)}. With {new.minutes} minutes a day "
                              f"you need until {nice(today() + timedelta(days=needs))}. Choose a later end or more minutes.")
        found = ask_sarvam("Making a plan", lambda: make(new.goal, new.know, new.minutes, days, new.syllabus, videos))
        return {**found[0], "by": sarvam.who(found)}

    @app.post("/api/roadmaps")
    def use(new: NewRoad):
        return roads.use(new)

    @app.put("/api/roadmaps/{road_id}")
    def change(road_id: str, new: Change):
        roads.change(road_id, new)

    @app.delete("/api/roadmaps/{road_id}")
    def remove(road_id: str):
        roads.remove(road_id)
