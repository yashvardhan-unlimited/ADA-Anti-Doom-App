"""The tasks and the timetable as rows for the dashboard. Pure functions."""
from datetime import datetime, timedelta

from .rearrange import advice, length, when
from .schedule import (CHECK, DEADLINE, DONE, DROPPED, MISSED, MOMENT, OPEN, PLANNED, SESSION, Hours, as_day, day_of,
                       day_range, free_time, gaps, is_busy, missing, overlaps, work_left)

SHOW_GAP = 15 * 60
TOO_OFTEN = "Moved too often. Do it now, make it smaller, or drop it?"


def local(moment):
    """What a date and time field in the browser expects."""
    return datetime.fromtimestamp(moment).strftime("%Y-%m-%dT%H:%M") if moment is not None else ""


def as_form(task):
    """The task as its form shows it."""
    return {"title": task.title, "kind": task.kind, "day": task.day, "minutes": task.length or None,
            "start": local(task.start)[11:], "due": local(task.due), "priority": task.priority, "link": task.link,
            "notes": task.notes, "not_before": local(task.not_before), "repeat": task.repeat, "alarm": task.alarm}


def _due_note(plan, task, now, hours):
    left = work_left(plan, task) if task.kind == DEADLINE else 0
    due = f"due {when(task.due, now, hours)}"
    return f"{due}, {length(left)} of work left" if left else due


def _row(plan, task, now, hours, block=None, status="", note=""):
    return {
        "task": task.id, "block": block.id if block else None, "title": task.title, "kind": task.kind,
        "start": block.start if block else None, "end": block.end if block and task.kind != MOMENT else None,
        "minutes": block.minutes if block and block.minutes else task.length or None,
        "priority": task.priority, "status": status, "fixed": task.fixed, "link": task.link,
        "note": note, "due": _due_note(plan, task, now, hours) if task.due else "", "form": as_form(task),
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
                extra.append(_row(plan, task, now, hours, None, "decide", TOO_OFTEN))
        elif not task.missed and (left := missing(plan, task)):
            own = max(as_day(task.day), today)
            if day == own or (task.due and day == day_of(task.due, hours)):
                row = _row(plan, task, now, hours, None, "no_room", no_room(plan, task, now, hours))
                extra.append({**row, "minutes": left})
    return extra


def no_room(plan, task, now, hours):
    if task.due:
        return f"{length(missing(plan, task))} doesn't fit before it's due. {advice(plan, task, now, hours)}"
    return "It's longer than any free time in the next days. Make it shorter, or add free hours in Settings."


MOST_DONE = 50  # completed tasks in the list


def task_list(plan, now, hours):
    """Every task once, in order of time. group: "needs" (something from me), a day, or "done"."""
    today, listed, done, series = day_of(now, hours).isoformat(), [], [], set()
    for task in sorted(plan.tasks.values(), key=lambda t: t.day):
        if task.state == DROPPED:
            continue
        blocks, status, note = plan.of(task.id), "upcoming", ""
        if task.state == DONE:
            block = next((b for b in blocks[::-1] if b.state == DONE), None)
            done.append({**_row(plan, task, now, hours, block, "done"), "group": "done", "finished": task.finished})
            continue
        if task.series and task.repeat != "never":  # one copy says it all: the one that's missed today, or the next
            if task.series in series or (task.state == MISSED and task.day < today):
                continue
            series |= {task.series} if task.state == OPEN else set()
        block = next((b for b in blocks if b.state in (PLANNED, CHECK)), None)
        if task.state == MISSED:
            block, status = next((b for b in blocks[::-1] if b.state == MISSED), None), "missed"
        elif task.asking:
            block, status, note = None, "decide", TOO_OFTEN
        elif missing(plan, task) and not task.missed:
            block, status, note = None, "no_room", no_room(plan, task, now, hours)
        elif block:
            status, note = _status(plan, block, now), task.reason if block.moved else ""
        day = day_of(block.start, hours).isoformat() if block else max(task.day, today)
        needs = status in ("asking", "check", "decide", "no_room", "missed")
        listed.append({**_row(plan, task, now, hours, block, status, note), "group": "needs" if needs else day,
                       "finished": None})
    listed.sort(key=lambda r: (r["group"] != "needs", r["start"] or 0))
    done.sort(key=lambda r: r["finished"] or r["start"] or 0, reverse=True)
    return listed + done[:MOST_DONE]


def week(plan, day, now, hours):
    """Monday to Sunday around this day, with everything that has a time."""
    monday = as_day(day) - timedelta(days=as_day(day).weekday())
    days = []
    for one in (monday + timedelta(days=n) for n in range(7)):
        todo, done = rows(plan, one, now, hours)
        days.append({"day": one.isoformat(), "free": free_time(one, hours),
                     "rows": sorted((r for r in todo + done if r["start"] is not None), key=lambda r: r["start"])})
    return {"days": days, "today": day_of(now, hours).isoformat()}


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
            if t.state == DROPPED and not t.deleted and t.day >= since][::-1]


def current(plan, now):
    """The block I'm in, or else the next one. Moments don't count: they aren't something to get back to."""
    blocks = [b for b in plan.blocks if b.state == PLANNED and b.end > now and plan.tasks[b.task].kind != MOMENT]
    running = [b for b in blocks if b.start <= now]
    return max(running, key=lambda b: b.start) if running else blocks[0] if blocks else None


def coming(plan, now, hours):
    """The next task that hasn't started, and when it does. Moments don't count here either."""
    block = next((b for b in plan.blocks if b.state == PLANNED and b.start > now and plan.tasks[b.task].kind != MOMENT), None)
    return block and {"title": plan.tasks[block.task].title, "when": when(block.start, now, hours),
                      "running": current(plan, now).start <= now}  # is another one going on now?


def day_view(plan, day, now, hours):
    todo, done = rows(plan, day, now, hours)
    return {
        "day": as_day(day).isoformat(), "today": day_of(now, hours).isoformat(),
        "rows": with_gaps(todo, plan, as_day(day), now, hours), "done": done,
        "dropped": dropped(plan, now, hours), "warnings": warnings(plan, day, now, hours),
        "sessions": sum(1 for r in todo if r["kind"] == SESSION),
    }
