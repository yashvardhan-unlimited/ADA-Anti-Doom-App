"""The timetable as rows for the dashboard. Pure functions."""
from datetime import datetime, timedelta

from .rearrange import advice, length, when
from .schedule import (CHECK, DEADLINE, DONE, DROPPED, MISSED, MOMENT, OPEN, PLANNED, SESSION, Hours, as_day, day_of,
                       day_range, gaps, is_busy, missing, overlaps, work_left)

SHOW_GAP = 15 * 60


def local(moment):
    """What a date and time field in the browser expects."""
    return datetime.fromtimestamp(moment).strftime("%Y-%m-%dT%H:%M") if moment is not None else ""


def as_form(task):
    """The task as its form shows it."""
    return {"title": task.title, "kind": task.kind, "day": task.day, "minutes": task.length or None,
            "start": local(task.start)[11:], "due": local(task.due), "priority": task.priority, "link": task.link,
            "notes": task.notes, "not_before": local(task.not_before), "repeat": task.repeat}


def _due_note(plan, task, now, hours):
    left = work_left(plan, task)
    due = f"due {when(task.due, now, hours)}"
    return f"{due}, {length(left)} of work left" if left else due


def _row(plan, task, now, hours, block=None, status="", note=""):
    return {
        "task": task.id, "block": block.id if block else None, "title": task.title, "kind": task.kind,
        "start": block.start if block else None, "end": block.end if block and task.kind != MOMENT else None,
        "minutes": block.minutes if block and block.minutes else task.length or None,
        "priority": task.priority, "status": status, "fixed": task.fixed, "link": task.link,
        "note": note, "due": _due_note(plan, task, now, hours) if task.kind == DEADLINE else "", "form": as_form(task),
    }


def _status(plan, block, now):
    if block.state != PLANNED:
        return {DONE: "done", MISSED: "missed", CHECK: "check"}[block.state]
    if block.start <= now < block.end or (plan.tasks[block.task].kind == MOMENT and block.start <= now):
        return "now"
    return "asking" if block.end <= now else "moved" if block.moved else "upcoming"


def rows(plan, day, now, hours):
    """(rows still to do, rows done) for one day, in order of time."""
    start, end = day_range(day, hours)
    blocks = [b for b in plan.blocks if start <= b.start < end and plan.tasks[b.task].state != DROPPED]
    todo, done, ghosts, said = [], [], {}, set()
    live = {b.task for b in blocks if b.state == PLANNED}
    for b in blocks:
        task = plan.tasks[b.task]
        says_why = b.moved or (task.short and b.state == PLANNED)
        note = task.reason if says_why and b.task not in said else ""  # once, on the first block that moved
        said |= {b.task} if note else set()
        if b.state == DONE:
            done.append(_row(plan, task, now, hours, b, "done", note))
        elif b.state == MISSED:
            if b.task not in live and not task.asking:  # otherwise the new row says it all
                later = plan.of(b.task, PLANNED)
                gone = "moved" if later else "missed"
                ghosts[b.task] = _row(plan, task, now, hours, b, gone, task.reason if later else "")
        else:
            todo.append(_row(plan, task, now, hours, b, _status(plan, b, now), note))
    todo = sorted([*todo, *ghosts.values()], key=lambda r: r["start"])
    todo += _without_block(plan, as_day(day), now, hours)
    return todo, done


def _without_block(plan, day, now, hours):
    """Tasks that need something from me, or that have no room."""
    today, extra = day_of(now, hours), []
    for task in plan.tasks.values():
        if task.state != OPEN:
            continue
        if task.asking:
            if day == today:
                extra.append(_row(plan, task, now, hours, None, "decide",
                                  "Moved too often. Do it now, make it smaller, or drop it?"))
        elif not task.missed and (left := missing(plan, task)):
            own = max(as_day(task.day), today)
            if day == own or (task.due and day == day_of(task.due, hours)):
                row = _row(plan, task, now, hours, None, "no_room", no_room(plan, task, now, hours))
                extra.append({**row, "minutes": left})
    return extra


def no_room(plan, task, now, hours):
    if task.kind == DEADLINE:
        return f"{length(missing(plan, task))} doesn't fit before it's due. {advice(plan, task, now, hours)}"
    return "It's longer than any free time in the next days. Make it shorter, or add free hours in Settings."


def with_gaps(todo, plan, day, now, hours):
    """The rows with the free time between them."""
    busy = [b for b in plan.blocks if is_busy(plan, b, now)]
    free = [{"free": True, "start": s, "end": e, "minutes": round((e - s) / 60)}
            for s, e in gaps(day, busy, Hours(hours.weekday, hours.weekend, 0), now) if e - s >= SHOW_GAP]
    timed = [r for r in todo if r["start"] is not None]
    return sorted(timed + free, key=lambda r: r["start"]) + [r for r in todo if r["start"] is None]


def warnings(plan, day, now, hours):
    start, end = day_range(day, hours)
    found = []
    for a, b in overlaps(plan, now):
        if start <= b.start < end:
            until = min(a.end, b.end)
            found.append(f"{plan.tasks[a.task].title} and {plan.tasks[b.task].title} overlap from "
                         f"{when(b.start, now, hours)} to {when(until, now, hours)}.")
    return found


def dropped(plan, now, hours, days=7):
    since = (day_of(now, hours) - timedelta(days=days)).isoformat()
    return [{"task": t.id, "title": t.title, "reason": t.reason} for t in plan.tasks.values()
            if t.state == DROPPED and t.day >= since][::-1]


def current(plan, now):
    """The block I'm in, or else the next one. Moments don't count: they aren't something to get back to."""
    blocks = [b for b in plan.blocks if b.state == PLANNED and b.end > now and plan.tasks[b.task].kind != MOMENT]
    running = [b for b in blocks if b.start <= now]
    return max(running, key=lambda b: b.start) if running else blocks[0] if blocks else None


def day_view(plan, day, now, hours):
    todo, done = rows(plan, day, now, hours)
    return {
        "day": as_day(day).isoformat(), "today": day_of(now, hours).isoformat(),
        "rows": with_gaps(todo, plan, as_day(day), now, hours), "done": done,
        "dropped": dropped(plan, now, hours), "warnings": warnings(plan, day, now, hours),
        "sessions": sum(1 for r in todo if r["kind"] == SESSION),
    }
