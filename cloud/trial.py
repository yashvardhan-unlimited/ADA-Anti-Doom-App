"""ADA's planner for a visitor of the website. It is the same planner as in the Windows app.

Nothing is kept here: the visitor's browser holds the plan and sends it along each time.
"""
import re
from dataclasses import asdict, replace
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from backend.planner import view
from backend.planner.api import Day, TaskForm
from backend.planner.guess import THEN, follows, guess
from backend.planner.planner import Planner, Refused, unpack
from backend.planner.rearrange import length, miss
from backend.planner.schedule import DEADLINE, MOMENT, PLANNED, SESSION, day_of

MOST_TASKS = 12
A_WHILE = 366 * 86400  # nobody tries ADA with a plan for the year after next
Id = Annotated[str, Field(pattern=r"^[0-9a-f]{12}$")]
Short = Annotated[str, Field(max_length=200)]
Time = Annotated[float, Field(ge=1_577_836_800, le=4_102_444_800, allow_inf_nan=False)]  # from 2020 to 2100


class SavedTask(BaseModel):
    id: Id
    title: str = Field(min_length=1, max_length=120)
    kind: Literal["moment", "session", "deadline"]
    day: Day
    minutes: int = Field(0, ge=0, le=6000)
    start: Time | None = None
    due: Time | None = None
    not_before: Time | None = None
    priority: Literal["high", "medium", "low"] = "medium"
    state: Literal["open", "done", "missed", "dropped"] = "open"
    short: Annotated[int, Field(ge=1, le=6000)] | None = None
    moves: int = Field(0, ge=0, le=10)
    reason: Short = ""
    missed: bool = False
    asking: bool = False
    finished: Time | None = None


class SavedBlock(BaseModel):
    id: Id
    task: Id
    start: Time
    end: Time
    state: Literal["planned", "done", "check", "missed"] = "planned"
    moved: bool = False


class Saved(BaseModel):
    """The plan as the visitor's browser kept it. Anyone can send anything, so every part of it is checked."""
    tasks: list[SavedTask] = Field(min_length=1, max_length=MOST_TASKS)
    blocks: list[SavedBlock] = Field(max_length=200)
    now: Time  # the pretend time

    @model_validator(mode="after")
    def fits_together(self):
        ids = {t.id for t in self.tasks}
        moments = [t for task in self.tasks for t in (task.start, task.due) if t] + [b.end for b in self.blocks]
        if any(b.task not in ids or not 0 <= b.end - b.start <= 86400 for b in self.blocks) \
                or any(abs(m - self.now) > A_WHILE for m in moments):
            raise ValueError("not a plan")
        return self


class Memory:
    """What the planner needs of ADA's database, for the time of one request."""

    def __init__(self, tasks=(), blocks=()):
        self.plan, self.values = (list(tasks), list(blocks)), {}

    def load_plan(self):
        return self.plan

    def save_plan(self, tasks, blocks, before=None, message=None):
        self.plan = tasks, blocks
        if message:
            self.values["plan_message"] = {**message, "undo": None}

    def get(self, name, default=None):
        return self.values.get(name, default)

    def set(self, name, value):
        self.values[name] = value

    last_undo = lambda self: None  # the website has no Undo


def _planner(memory, now, choose=None):
    return Planner(memory, clock=lambda: now, choose=choose, run=lambda job: job())


# --- Words into tasks ---

SENTENCE = re.compile(r"[;\n]+|(?<!\d)\.(?!\w)|(?<=\d)\.(?=\s|$)")
SPLIT = re.compile(rf",+|{THEN}", re.I)
AND = re.compile(r"\b(?:and|aur)\b", re.I)
FILLER = re.compile(r"^(?:i (?:have|need|want) to|mujhe|and|aur|also|to)\b\s*|\s*\b(?:(?:karna|karni|karne|krna|krni)(?: h(?:ai|ain|e))?|h(?:ai|ain))$", re.I)


def _known(part):
    return bool(re.search(r"\w", part)) and guess(part, "2026-01-01", 1_767_225_600, view.Hours())["sure"]


def _bare(line):
    """Without "I have to" and "karni hai"."""
    return FILLER.sub("", FILLER.sub("", line.strip(" .!?-")))


def split(sentence):
    """The words of a sentence as one line for each task."""
    lines = []
    for part in SPLIT.split(sentence):
        whole = AND.split(part)  # "maths and gym" are two tasks, "bread and butter" is one
        lines += whole if len(whole) > 1 and all(map(_known, whole)) else [part]
    return [line[:120] for line in map(_bare, lines) if re.search(r"\w", line)]


def by_rules(text, now):
    """The same forms that Sarvam 105B gives, from the planner's own rules."""
    today, forms = day_of(now, view.Hours()).isoformat(), []
    for sentence in SENTENCE.split(text):
        day = today
        for line in split(sentence):  # "kal maths, gym 7 baje" is all about tomorrow
            forms.append(guess(line, day, now, view.Hours()))
            if "day" in forms[-1]["said"] and forms[-1]["kind"] != DEADLINE:
                day = forms[-1]["day"]
    then = follows(text, [f["title"] for f in forms])
    return [{**f, "title": _bare(f["title"]) or f["title"], "priority": "medium", "repeat": "never", "then": t} for f, t in zip(forms, then)]


def _complete(form, now):
    """In the app ADA asks for what is missing. A visitor is only trying her, so here she assumes it, and says so."""
    form, assumed = dict(form), []
    like = guess(form["title"], form["day"], now, view.Hours(), mine={"kind": form["kind"]})
    if form["kind"] == MOMENT and not form["start"]:
        if like["start"]:
            form.update(start=like["start"], day=max(form["day"], like["day"]))
            assumed.append("the time")
        else:  # a call at any time still needs a few minutes
            form["kind"] = SESSION
            form["minutes"] = 15
            assumed.append(length(15))
    if form["kind"] == DEADLINE and not form["due"]:
        form["due"] = f"{day_of(now + 86400, view.Hours())}T23:59"
        assumed.append("due tomorrow night")
    if form["kind"] != MOMENT and not form["minutes"]:
        form["minutes"] = like["minutes"] or 60
        assumed.append(length(form["minutes"]))
    return form, f"{form['title']}: {' and '.join(assumed)}" if assumed else ""


def make(forms, now):
    """A timetable from filled-in forms, for the browser."""
    memory, assumed, refused, passed, tasks, then, before = Memory(), [], [], [], [], [], None
    planner = _planner(memory, now)
    for form in forms[:MOST_TASKS]:
        form, note = _complete(form, now)
        last, before = before, None  # what was refused has nothing after it
        try:
            task = replace(TaskForm(**{k: form[k] for k in ("title", "kind", "day", "start", "minutes", "due", "priority")})
                           .task(planner.hours()), repeat="never")
            planner._check(task)
        except Refused as why:
            refused.append(str(why))
            continue
        then += [len(tasks)] * bool(last and form.get("then"))
        tasks.append(task)
        before = task
        assumed += [note] * bool(note)
        if form.get("passed"):
            passed.append(f"{form['title']}: {form['passed']}")
    if not tasks:
        raise Refused(refused[0] if refused else "ADA found no task in that. Try one of the examples.")
    planner.add(tasks, then)
    notes = refused
    if any(f["repeat"] != "never" for f in forms):
        notes = [*notes, "Here every task happens once. The Windows app repeats them."]
    if len(forms) > MOST_TASKS:
        notes = [*notes, f"This page plans the first {MOST_TASKS} tasks."]
    return {**show(planner, now), "assumed": assumed, "notes": notes, "passed": passed}


def missed(saved, block_id, choose=None):
    """The timetable after I missed a block. The pretend clock goes to the end of it, and what came before counts as done."""
    memory = Memory([{**t.model_dump(), "day": t.day.isoformat()} for t in saved.tasks], [b.model_dump() for b in saved.blocks])
    planner = _planner(memory, saved.now)
    block = planner._block(block_id)
    task = planner.plan.tasks[block.task]
    if block.state != PLANNED or task.state != "open":
        raise Refused("That task has no time in the plan any more.")
    now = max(saved.now, block.end)
    planner = _planner(memory, now, choose)
    for b in planner.plan.blocks:
        if b.id != block_id and b.state == PLANNED and b.end <= now and any(b.id == left.id for left in planner.plan.blocks):
            planner.tick_off(b.id)
    if task.kind == MOMENT:
        planner.plan = miss(planner.plan, block)
        planner.gone.append(task.title)
        planner._think()
    else:
        planner.answer(block_id, "no")
    said = planner.message() or {}
    return {**show(planner, now), "text": said.get("text", ""), "why": said.get("why", ""), "by": said.get("by", "")}


def show(planner, now):
    """What the page draws, and what the browser keeps for the next time."""
    plan, hours = planner.plan, planner.hours()
    days = {day_of(b.start, hours) for b in plan.blocks} | {day_of(now, hours)} | {
        max(view.as_day(t.day), day_of(now, hours)) for t in plan.tasks.values() if t.state == "open"}
    listed = []
    for day in sorted(days):
        todo, done = view.rows(plan, day, now, hours)
        rows = sorted(todo + done, key=lambda r: (r["start"] is None, r["start"] or 0))
        listed.append({"day": day.isoformat(), "rows": [
            {k: r[k] for k in ("task", "block", "title", "kind", "start", "end", "minutes", "priority", "status", "note", "due")} for r in rows]})
    dropped = [f"{d['title']}. {d['reason']}" for d in view.dropped(plan, now, hours)]
    return {"now": now, "today": day_of(now, hours).isoformat(), "days": [d for d in listed if d["rows"]], "dropped": dropped,
            "plan": {"tasks": [asdict(t) for t in plan.tasks.values()], "blocks": [asdict(b) for b in plan.blocks], "now": now}}
