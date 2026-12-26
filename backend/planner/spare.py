"""How long I can still do something else before my tasks are in danger. Pure functions, like schedule.py."""
from typing import NamedTuple

from .schedule import DEADLINE, MAX_DAYS, MOMENT, OPEN, PLANNED, _days, day_of, free_time, gaps, work_left


class Job(NamedTuple):
    task: str       # its id
    seconds: float  # the work that is left
    start: float    # where the timetable has it
    end: float      # it has to be ready by then
    fixed: bool     # I chose its time


class Spare(NamedTuple):
    task: str       # its id
    stop: float     # I have to start now or at this moment


def jobs(plan, now, hours, studied=lambda start, end: 0):
    """The work that is waiting. studied(start, end): seconds I really worked in a block that is running now."""
    found = []
    for task in plan.tasks.values():
        if task.state != OPEN or task.asking or task.kind == MOMENT:
            continue
        blocks = [b for b in plan.of(task.id, PLANNED) if b.end > now]
        did = sum(min(studied(b.start, now), b.end - b.start) for b in blocks if b.start < now)
        if task.kind == DEADLINE:
            if task.due > now:
                found.append(Job(task.id, work_left(plan, task) * 60 - did, blocks[0].start if blocks else task.due, task.due, False))
        elif blocks:
            b = blocks[0]
            last = free_time(day_of(b.start, hours), hours)[1]
            end = b.end if task.fixed else min(max(last, b.end), task.due or last)
            found.append(Job(task.id, b.end - b.start - did, b.start, end, task.fixed))
    return [job for job in found if job.seconds > 0]


def latest(end, seconds, free):
    """The latest start for this much work before `end`, using only the free (start, end) stretches. None: it doesn't fit."""
    for a, b in reversed(free):
        b = min(b, end)
        if b <= a:
            continue
        if seconds <= b - a:
            return b - seconds
        seconds -= b - a
    return None


def tightest(plan, now, hours, studied=lambda start, end: 0):
    """The first moment at which I have to stop everything else, and for which task. None if nothing is waiting.

    For each deadline, for each time that I chose, and for the end of today: free time until then, minus the work until then.
    """
    waiting = jobs(plan, now, hours, studied)
    today = day_of(now, hours)
    fixed = [b for b in plan.blocks if b.state == PLANNED and b.end > now and b.end > b.start and plan.tasks[b.task].fixed]
    found = [Spare(job.task, max(now, job.end - job.seconds)) for job in waiting if job.fixed]
    ends = {job.end for job in waiting if not job.fixed
            and (plan.tasks[job.task].kind == DEADLINE or day_of(job.start, hours) == today)}
    for end in ends:
        until = sorted((job for job in waiting if not job.fixed and job.end <= end), key=lambda job: (job.end, job.start))
        days = _days(today, min((day_of(end, hours) - today).days, MAX_DAYS) + 1)
        free = [stretch for day in days for stretch in gaps(day, fixed, hours, now, end)]
        start = latest(end, sum(job.seconds for job in until), free)
        found.append(Spare(until[0].task, now if start is None else start))
    return min(found, key=lambda spare: spare.stop, default=None)
