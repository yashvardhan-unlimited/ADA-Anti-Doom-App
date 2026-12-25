"""What happens to the day when something is missed. Pure functions, like schedule.py.

`rearrange` can follow choices made by a model, but the rules here always have the last word.
"""
import math
from dataclasses import replace
from datetime import datetime
from typing import NamedTuple

from .schedule import (CHECK, DEADLINE, DONE, DROPPED, MAX_MOVES, MISSED, MOMENT, OPEN, PLANNED, SESSION, STEP, Block,
                       allowed, day_of, gaps, is_busy, lacking, missing, movable, overlaps, settle,
                       smallest, work_left)


class Broken(Exception):
    """A choice that my rules don't allow."""


class Choice(NamedTuple):
    action: str           # move, shorten or drop
    task: str
    reason: str = ""
    start: float = None   # for move
    minutes: int = None   # for shorten


class Change(NamedTuple):
    task: str
    kind: str             # moved, shortened, dropped, missed, no_room or asking
    start: float = None
    minutes: int = None


# --- Words ---

def clock(moment):
    """8 PM, 8:30 PM"""
    return datetime.fromtimestamp(moment).strftime("%I:%M %p").lstrip("0").replace(":00", "")


def when(moment, now, hours):
    days = (day_of(moment, hours) - day_of(now, hours)).days
    if days == 0:
        return clock(moment)
    name = {1: "tomorrow", -1: "yesterday"}.get(days) or datetime.fromtimestamp(moment).strftime(
        "%a" if 0 < days < 7 else "%d %b").lstrip("0")
    return f"{name} {clock(moment)}"


def length(minutes):
    hours, minutes = divmod(int(minutes), 60)
    return " ".join([f"{hours}h"] * bool(hours) + [f"{minutes}m"] * bool(minutes or not hours))


def describe(change, plan, now, hours):
    title = plan.tasks[change.task].title
    return {
        "moved": lambda: f"{title} moved to {when(change.start, now, hours)}",
        "shortened": lambda: f"{title} shortened to {length(change.minutes)}",
        "dropped": lambda: f"{title} dropped",
        "missed": lambda: f"{title} missed",
        "no_room": lambda: f"No room for {length(change.minutes)} of {title}",
        "asking": lambda: f"{title} needs your decision",
    }[change.kind]()


def summary(changes, plan, now, hours):
    """One line about everything that changed. The missed tasks come first."""
    lines = list(dict.fromkeys(describe(c, plan, now, hours) for c in changes))
    more = len(lines) - 3
    return ". ".join(lines[:3] + [f"{more} more {'change' if more == 1 else 'changes'}"] * (more > 0)) + "."


# --- Missing something ---

def miss(plan, block):
    """Mark one block as missed. Its task then waits for a new place, unless it can't have one."""
    task = plan.tasks[block.task]
    plan = plan.with_block(replace(block, state=MISSED))
    if task.state != OPEN:
        return plan
    if task.kind == MOMENT:
        return plan.with_task(replace(task, state=MISSED))
    return plan.with_task(replace(task, missed=True))


def starts(plan, task_id, now):
    return [b.start for b in plan.of(task_id, PLANNED) if b.start > now or b.end > now]


def compare(before, after, now):
    """The list of changes between two plans."""
    changes = []
    waiting = lambda t: not before.tasks[t.id].missed  # missed tasks first
    for task in sorted((t for t in after.tasks.values() if t.id in before.tasks), key=waiting):
        old = before.tasks[task.id]
        if task.state == DROPPED != old.state:
            changes.append(Change(task.id, "dropped"))
        elif task.asking and not old.asking:
            changes.append(Change(task.id, "asking"))
        elif task.state == MISSED != old.state:
            changes.append(Change(task.id, "missed"))
        elif task.state == OPEN:
            was, now_at = starts(before, task.id, now), starts(after, task.id, now)
            new = [s for s in now_at if s not in was]
            if new:
                changes.append(Change(task.id, "moved", start=new[0]))
            if task.length < old.length:
                changes.append(Change(task.id, "shortened", minutes=task.length))
            if missing(after, task) and not task.asking and (old.missed or now_at != was):
                changes.append(Change(task.id, "no_room", minutes=missing(after, task)))
    return changes


# --- The rules ---

def broken_rules(before, after, now, hours):
    """Every way in which ADA's own change from `before` to `after` breaks my rules. Empty means it's fine."""
    broken = []
    old_pairs = {frozenset((a.id, b.id)) for a, b in overlaps(before, now)}
    for a, b in overlaps(after, now):
        if frozenset((a.id, b.id)) not in old_pairs:
            broken.append(f"{after.tasks[a.task].title} and {after.tasks[b.task].title} overlap")
    old_blocks = {(b.task, b.start, b.end) for b in before.blocks if b.state == PLANNED}
    for b in after.blocks:
        if b.state == PLANNED and (b.task, b.start, b.end) not in old_blocks and not allowed(after, b, hours, now):
            broken.append(f"{after.tasks[b.task].title} is in the past, outside free hours or after its due time")
    for old in before.tasks.values():
        new = after.tasks.get(old.id)
        if new is None:
            broken.append(f"{old.title} disappeared")
            continue
        if old.state != OPEN:
            continue
        moved = starts(before, old.id, now) != starts(after, old.id, now)
        if old.fixed and not old.missed and (new != old or moved):
            broken.append(f"{old.title} is fixed")
        if new.state == DROPPED and old.priority != "low":
            broken.append(f"{old.title} may not be dropped")
        if new.length < old.length and old.priority != "medium":
            broken.append(f"{old.title} may not be shortened")
        if new.length < old.length and new.length < smallest(old):
            broken.append(f"{old.title} would be too short")
        if moved and old.moves >= MAX_MOVES and new.state == OPEN:
            broken.append(f"{old.title} was moved {MAX_MOVES} times already")
    return broken


# --- Following a model's choices ---

def apply(plan, choice, now, hours):
    """The plan after one choice, or Broken."""
    task = plan.tasks.get(choice.task)
    if not task or task.state != OPEN or task.asking:
        raise Broken("There is no such task")
    if task.fixed:
        raise Broken(f"{task.title} is fixed")
    others = plan.without(lambda b: b.task == task.id and movable(plan, b, now))
    if choice.action == "drop":
        if task.priority != "low":
            raise Broken(f"{task.title} may not be dropped")
        return others.with_task(replace(task, state=DROPPED, missed=False, reason=choice.reason))
    if choice.action == "shorten":
        if task.kind != SESSION or task.priority != "medium":
            raise Broken(f"{task.title} may not be shortened")
        if not choice.minutes or not smallest(task) <= choice.minutes < task.length:
            raise Broken(f"{task.title} can't be {choice.minutes} minutes")
        return others.with_task(replace(task, short=choice.minutes, reason=choice.reason))
    if choice.action == "move":
        if task.moves >= MAX_MOVES:
            raise Broken(f"{task.title} was moved too often")
        if task.kind == DEADLINE:  # its missing work goes there, the rest stays
            others = plan if missing(plan, task) else others
        minutes = min(missing(others, task), 90 if task.kind == DEADLINE else math.inf)
        if not choice.start or not minutes:
            raise Broken("Nothing to move")
        if task.repeat != "never" and day_of(choice.start, hours).isoformat() != task.day:
            raise Broken(f"{task.title} repeats, so it stays on its day")
        block = Block(task.id, choice.start, choice.start + minutes * 60)
        start = datetime.fromtimestamp(choice.start)
        if (start.minute * 60 + start.second) % STEP or not fits(others, block, now, hours):
            raise Broken(f"{task.title} doesn't fit there")
        day = day_of(choice.start, hours).isoformat() if task.kind == SESSION else task.day
        return others.with_task(replace(task, day=day, reason=choice.reason)).with_block(block)
    raise Broken(f"Unknown action {choice.action}")


def fits(plan, block, now, hours):
    """Allowed, and with my gap around it."""
    around = [b for b in plan.blocks if is_busy(plan, b, now)]
    day = day_of(block.start, hours)
    free = gaps(day, around, hours, now, plan.tasks[block.task].due or math.inf)
    return allowed(plan, block, hours, now) and any(s <= block.start and block.end <= e for s, e in free)


# --- The whole thing ---

def ready(plan, now, hours):
    """Missed tasks before looking for a place: some can't have one, and some moved too often already."""
    today = day_of(now, hours).isoformat()
    for t in [t for t in plan.tasks.values() if t.missed and t.state == OPEN]:
        t = replace(t, start=None)  # a chosen start time that has passed doesn't count any more
        plan = plan.with_task(t)
        if t.due is not None and t.due <= now:
            plan = plan.with_task(replace(t, missed=False))  # `overdue` handles it
        elif t.repeat != "never" and t.kind == SESSION and t.day < today:
            plan = plan.with_task(replace(t, missed=False, state=MISSED))  # today has its own copy
        elif t.moves >= MAX_MOVES:
            plan = plan.with_task(replace(t, missed=False, asking=True))
        elif t.kind == SESSION and t.day < today:
            plan = plan.with_task(replace(t, day=today))
    return plan


def overdue(plan, now):
    """Deadlines that passed with work left."""
    late = [t for t in plan.tasks.values() if t.state == OPEN and t.kind == DEADLINE and t.due <= now
            and work_left(plan, t) and not plan.of(t.id, CHECK)
            and not any(b.end > now - 1 for b in plan.of(t.id, PLANNED))]
    return plan.with_task(*(replace(t, state=MISSED, missed=False, asking=False) for t in late)) if late else plan


def rearrange(before, now, hours, choices=()):
    """(the new plan, the changes). Raises Broken if the choices break a rule. Without choices it never does."""
    plan = ready(before, now, hours)
    for choice in choices:
        plan = apply(plan, choice, now, hours)
    picked = {(b.task, b.start) for b in plan.blocks} - {(b.task, b.start) for b in before.blocks}
    waiting = [t.id for t in plan.tasks.values() if t.missed]
    plan = settle(plan, now, hours, auto=True)
    # A copy of a repeating task that has no room today is just missed: tomorrow has its own.
    for t in lacking(plan):
        if t.missed and t.repeat != "never" and t.kind == SESSION:
            plan = plan.with_task(replace(t, state=MISSED))
    plan = plan.with_task(*(replace(plan.tasks[i], missed=False) for i in waiting))
    if choices:
        if picked - {(b.task, b.start) for b in plan.blocks}:
            raise Broken("There was no room left for the others")
        broken = broken_rules(before, plan, now, hours)
        if broken:
            raise Broken(broken[0])
    changes = compare(before, plan, now)
    return explain(before, plan, changes, choices, now, hours), changes


def explain(before, plan, changes, choices, now, hours):
    """Count the moves, and note on each task why ADA changed it."""
    given = {c.task: c.reason for c in choices if c.reason}
    title = next((before.tasks[c.task].title for c in changes if before.tasks[c.task].missed), "")
    due_first = next((t.title for t in plan.tasks.values() if t.kind == DEADLINE and t.state == OPEN
                      and any(b.start > now and (b.task, b.start) not in {(o.task, o.start) for o in before.blocks}
                              for b in plan.of(t.id, PLANNED))), "")
    moved = {}
    for change in changes:
        task = plan.tasks[change.task]
        was_missed = before.tasks[task.id].missed
        if change.kind == "moved":
            other_day = day_of(change.start, hours) > day_of(now, hours)
            why = (given.get(task.id) or (f"{due_first} is due first" if due_first and due_first != task.title else
                   "no room left today" if other_day else "the next free time" if was_missed else f"to make room for {title}"
                   if title else "the day changed"))
            moved[task.id] = f"Moved to {when(change.start, now, hours)}: {why}"
            plan = plan.with_task(replace(task, moves=task.moves + 1, reason=moved[task.id]))
            old = {b.start for b in before.of(task.id, PLANNED)}
            plan = plan.with_block(*(replace(b, moved=True) for b in plan.of(task.id, PLANNED) if b.start not in old))
        elif change.kind == "shortened":
            why = given.get(task.id) or "the day is too full"
            both = f"{moved[task.id].split(':')[0]}, " if task.id in moved else ""
            text = f"{both}shortened to {length(task.length)}: {why}"
            plan = plan.with_task(replace(task, reason=text[0].upper() + text[1:]))
        elif change.kind == "dropped":
            plan = plan.with_task(replace(task, reason=f"Dropped: {given.get(task.id) or 'no room in the next days'}"))
    return plan


def advice(plan, task, now, hours):
    """What I could give up when a deadline doesn't fit, as one sentence."""
    before_due = [b for b in plan.blocks if is_busy(plan, b, now) and b.start < task.due and b.task != task.id]
    if not before_due:
        return "Add free hours in Settings, or lower the estimate."
    rank = {"low": 0, "medium": 1, "high": 2}
    others = sorted((plan.tasks[b.task] for b in before_due), key=lambda t: rank[t.priority])
    return f"Drop or move {others[0].title} to make room, or lower the estimate."
