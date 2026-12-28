"""Turns tasks into a timetable.

Pure functions: tasks, free hours, blocks and the current time go in, and a new plan comes out.
No database, network or clock. Moments in time are seconds since 1970, and lengths are in minutes.
"""
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from uuid import NAMESPACE_OID, uuid4, uuid5

from ..timing import STEP_SECONDS as STEP

MOMENT, SESSION, DEADLINE = "moment", "session", "deadline"
PLANNED, DONE, CHECK, MISSED = "planned", "done", "check", "missed"  # the states of a block
OPEN, DROPPED = "open", "dropped"                                    # a task is open, done, missed or dropped
RANK = {"high": 0, "medium": 1, "low": 2}

SHORTEST, LONGEST = 25, 90   # minutes in one block of deadline work
MAX_MOVES = 3                # ADA may move a task this often before it has to ask
LATER_DAYS = 7               # how far ahead a session may be pushed
MAX_DAYS = 60                # how far ahead deadline work is planned

new_id = lambda: uuid4().hex[:12]
copy_id = lambda series, day: uuid5(NAMESPACE_OID, f"{series} {day}").hex[:12]  # the same on all my laptops, or each would add its own copy


@dataclass(frozen=True)
class Hours:
    """My free time. An end before the start means the next morning."""
    weekday: tuple = ("09:00", "23:30")
    weekend: tuple = ("09:00", "23:30")
    gap: int = 10  # minutes between two blocks


@dataclass(frozen=True)
class Task:
    title: str
    kind: str
    day: str                  # "2026-12-26". A session never starts before this day
    minutes: int = 0          # the length, or the work a deadline needs
    start: float = None       # chosen by me, so it's fixed
    due: float = None
    priority: str = "medium"
    link: str = ""
    notes: str = ""
    not_before: float = None
    repeat: str = "never"     # or daily, weekdays, weekly
    series: str = ""          # the same for every copy of a repeating task
    origin: str = ""          # the day this copy was made for. It stays when the copy moves
    state: str = OPEN
    short: int = None         # the length after ADA shortened it
    moves: int = 0            # how often ADA moved it by itself
    reason: str = ""          # why ADA moved it
    missed: bool = False      # it needs a new place
    asking: bool = False      # moved too often: I have to decide
    finished: float = None    # when I completed it
    deleted: bool = False     # a copy of a repeating task that I deleted. Nobody sees it any more
    alarm: bool = False       # ring when it starts, and don't only show a card
    id: str = field(default_factory=new_id)

    @property
    def length(self):
        return self.short or self.minutes

    @property
    def fixed(self):
        return self.kind == MOMENT or (self.kind == SESSION and self.start is not None)


@dataclass(frozen=True)
class Block:
    """One stretch of time for one task. A moment has a block without length."""
    task: str
    start: float
    end: float
    state: str = PLANNED
    moved: bool = False       # ADA put it here after something was missed
    remind_at: float = None   # when to remind me. None: at the start
    reminded: bool = False
    asked: float = None       # when ADA asked if I finished
    id: str = field(default_factory=new_id)

    @property
    def minutes(self):
        return round((self.end - self.start) / 60)


@dataclass(frozen=True)
class Plan:
    tasks: dict = field(default_factory=dict)  # by id, in the order I added them
    blocks: tuple = ()

    def of(self, task_id, *states):
        return [b for b in self.blocks if b.task == task_id and (not states or b.state in states)]

    def with_task(self, *tasks):
        return replace(self, tasks={**self.tasks, **{t.id: t for t in tasks}})

    def with_block(self, *blocks):
        """Adds blocks, or replaces the ones with the same id."""
        ids = {b.id for b in blocks}
        kept = [b for b in self.blocks if b.id not in ids]
        return replace(self, blocks=tuple(sorted([*kept, *blocks], key=lambda b: (b.start, b.end))))

    def without(self, unwanted):
        return replace(self, blocks=tuple(b for b in self.blocks if not unwanted(b)))


# --- Days and free hours ---

def as_day(value):
    return value if isinstance(value, date) else date.fromisoformat(value)


def stamp(day, clock):
    """as_day + "18:30" -> seconds since 1970"""
    hour, minute = map(int, clock.split(":"))
    return datetime.combine(as_day(day), datetime.min.time()).replace(hour=hour, minute=minute).timestamp()


def free_time(day, hours):
    """(start, end) of my free time that begins on this day."""
    day = as_day(day)
    first, last = hours.weekend if day.weekday() >= 5 else hours.weekday
    end_day = day + timedelta(days=1) if last <= first else day
    return stamp(day, first), stamp(end_day, last)


def day_start(day, hours):
    """Midnight, or the end of last night's free time if that went past midnight."""
    day = as_day(day)
    return max(stamp(day, "00:00"), min(free_time(day - timedelta(days=1), hours)[1], free_time(day, hours)[0]))


def day_range(day, hours):
    return day_start(day, hours), day_start(as_day(day) + timedelta(days=1), hours)


def day_of(moment, hours):
    """The day a moment belongs to. 12:30 AM still belongs to yesterday if my free time goes on until 1 AM."""
    day = datetime.fromtimestamp(moment).date()
    return day if moment >= day_start(day, hours) else day - timedelta(days=1)


def at(day, clock, hours):
    """A time on one of my days: 00:15 is after midnight if that day goes on past it."""
    moment = stamp(day, clock)
    return moment if moment >= day_start(day, hours) else stamp(as_day(day) + timedelta(days=1), clock)


def round_up(moment):
    return -(-moment // STEP) * STEP


def gaps(day, busy, hours, since=0, until=float("inf")):
    """The free (start, end) stretches of one day, leaving my gap around every busy one."""
    start, end = free_time(day, hours)
    start = max(start, day_start(day, hours))
    pause = hours.gap * 60
    free = []
    for b in sorted(busy, key=lambda b: b.start):
        if b.end > start - pause and b.start < end + pause:
            free.append((start, b.start - pause))
            start = max(start, b.end + pause)
    free.append((start, end))
    limited = [(round_up(max(s, since)), min(e, until)) for s, e in free]
    return [(s, e) for s, e in limited if e > s]


# --- What still needs a place ---

def missing(plan, task):
    """Minutes of this task that have no block yet."""
    if task.state != OPEN or task.asking or task.kind == MOMENT:
        return 0
    covered = plan.of(task.id, PLANNED, DONE, CHECK)
    if task.kind == SESSION:
        return 0 if covered else task.length
    return max(0, task.length - sum(b.minutes for b in covered))


def work_left(plan, task):
    """Minutes of deadline work that aren't done yet."""
    return max(0, task.length - sum(b.minutes for b in plan.of(task.id, DONE)))


def movable(plan, block, now):
    """ADA chose this time, and it hasn't started yet."""
    return block.state == PLANNED and block.start > now and not plan.tasks[block.task].fixed


def is_busy(plan, block, now):
    return block.state == PLANNED and block.end > now and block.end > block.start


def overlaps(plan, now=0):
    """Pairs of planned blocks at the same time."""
    busy = [b for b in plan.blocks if is_busy(plan, b, now)]
    return [(a, b) for i, a in enumerate(busy) for b in busy[i + 1:] if b.start < a.end and a.start < b.end]


def allowed(plan, block, hours, now):
    """Is this a place that ADA may choose for this block?"""
    task = plan.tasks[block.task]
    start, end = free_time(day_of(block.start, hours), hours)
    others = (b for b in plan.blocks if b.id != block.id and is_busy(plan, b, now))
    return (block.start >= max(now, start, task.not_before or 0) and block.end <= end
            and as_day(task.day) <= day_of(block.start, hours)
            and (task.due is None or block.end <= task.due)
            and not any(b.start < block.end and block.start < b.end for b in others))


# --- Finding places ---

def _days(first, count):
    return [first + timedelta(days=n) for n in range(count)]


def _place_session(plan, task, days, hours, now, after=0):
    busy = [b for b in plan.blocks if is_busy(plan, b, now)]
    for day in days:
        for start, end in gaps(day, busy, hours, max(now, after, task.not_before or 0), task.due or float("inf")):
            if end - start >= task.length * 60:
                return plan.with_block(Block(task.id, start, start + task.length * 60))
    return None


def _split(left, room):
    """The length of the next block of deadline work, or 0 if this stretch of time is no use."""
    parts = -(-left // LONGEST)
    size = min(left, -(-left // parts // 5) * 5, room)
    if 0 < left - size < SHORTEST:           # never leave a rest that is too short for a block
        size = left if left <= min(room, LONGEST) else left - SHORTEST
    return size if size == left or size >= SHORTEST else 0


def _place_deadline(plan, task, hours, now, after=0):
    """Fills free time before the due time. What doesn't fit stays missing."""
    since = max(now, after, task.not_before or 0, day_start(task.day, hours))
    first = day_of(since, hours)
    days = (day_of(task.due, hours) - first).days + 1
    for day in _days(first, min(max(days, 0), MAX_DAYS)):
        while left := missing(plan, task):
            busy = [b for b in plan.blocks if is_busy(plan, b, now)]
            for start, end in gaps(day, busy, hours, since, task.due):
                size = _split(left, int(end - start) // 60)
                if size:
                    plan = plan.with_block(Block(task.id, start, start + size * 60))
                    break
            else:
                break
    return plan


def _place_all(plan, order, hours, now, in_order=False, push=False, auto=False):
    """Place the tasks one after the other.

    in_order: don't start one before the one ahead of it.
    push: a session that has no room on its day may go to a later day.
    auto: ADA is rearranging by itself, so it may also shorten Medium and drop Low.
    """
    after = 0
    for task in order:
        if not missing(plan, task):
            continue
        had = {b.id for b in plan.blocks}
        first = max(as_day(task.day), day_of(now, hours))
        if task.kind == DEADLINE:
            plan = _place_deadline(plan, task, hours, now, after)
        else:
            placed = _place_session(plan, task, [first], hours, now, after)
            if not placed and push and auto and task.priority == "medium":
                placed = _shorten(plan, task, first, hours, now)
            # A copy of a repeating task stays on its day: tomorrow has its own copy.
            if not placed and push and task.repeat == "never":
                placed = _place_session(plan, task, _days(first, LATER_DAYS + 1), hours, now)
                if not placed and auto and task.priority == "low":
                    placed = plan.with_task(replace(task, state=DROPPED))
            plan = placed or plan
        new = [b for b in plan.blocks if b.id not in had]
        if new and task.kind == SESSION:
            plan = plan.with_task(replace(plan.tasks[task.id], day=day_of(new[0].start, hours).isoformat()))
        if in_order and new and not task.not_before:
            after = new[0].end
    return plan


def smallest(task):
    """ADA never makes a session shorter than this."""
    return min(task.length, max(SHORTEST, -(-task.minutes // 2)))


def _shorten(plan, task, day, hours, now):
    for length in range(task.length - 5, smallest(task) - 1, -5):
        shorter = replace(task, short=length)
        placed = _place_session(plan, shorter, [day], hours, now)
        if placed:
            return placed.with_task(shorter)
    return None


def own_order(plan, now=0):
    """Tasks in the order of the timetable. New ones come last, in the order I added them."""
    def position(task):
        planned = plan.of(task.id, PLANNED) or plan.of(task.id, MISSED)[-1:]
        return min((b.start for b in planned), default=float("inf"))
    return sorted((t for t in plan.tasks.values() if t.state == OPEN and not t.fixed), key=position)


def lacking(plan):
    return [t for t in plan.tasks.values() if not t.fixed and missing(plan, t)]


def settle(plan, now, hours, order=None, auto=False, keep=None):
    """Give every task that has no place one, changing as little as possible.

    order: ids of flexible tasks in the order I want them, which gives them all new times.
    auto: ADA is rearranging by itself, so its stricter rules apply.
    keep: the id of a task that stays where it is, while the others make room.
    """
    settled = _settle(plan, now, hours, order, auto, keep)
    # A block that ended up in the same place is still the same block.
    before = {(b.task, b.start, b.end): b for b in plan.blocks if b.state == PLANNED}
    return replace(settled, blocks=tuple(before.get((b.task, b.start, b.end), b) if b.state == PLANNED else b
                                         for b in settled.blocks))


def in_turn(plan, first, second, now, hours):
    """The plan with `second` after `first`, if my times allow that and nothing else loses its place or its day. Or else the plan as it was."""
    usual = settle(plan, now, hours)
    a, b = plan.tasks[first], plan.tasks[second]
    ends, begins = [x.end for x in usual.of(first, PLANNED)], [x.start for x in usual.of(second, PLANNED)]
    if not ends or not begins or max(ends) <= min(begins) or a.fixed and b.fixed:
        return plan
    if b.fixed:  # find an earlier place for the first
        a = replace(a, due=min(a.due or b.start, b.start))
    else:
        b = replace(b, not_before=max(ends), day=max(b.day, day_of(max(ends), hours).isoformat()))
    tried = settle(plan.with_task(a, b), now, hours)
    day = lambda found, task: {day_of(x.start, hours) for x in found.of(task.id, PLANNED)}
    if any(missing(tried, t) and not missing(usual, t) or t.id != second and day(tried, t) != day(usual, t) for t in tried.tasks.values()):
        return plan
    return tried.with_task(replace(tried.tasks[first], due=plan.tasks[first].due))


def _settle(plan, now, hours, order, auto, keep):
    for t in list(plan.tasks.values()):  # fixed tasks are where I put them
        if t.state == OPEN and t.fixed and not plan.of(t.id):
            plan = plan.with_block(Block(t.id, t.start, t.start + t.length * 60))
    # A block that ADA placed gives way to a fixed one, and to new free hours or a new due time.
    locked = lambda task_id: auto and plan.tasks[task_id].moves >= MAX_MOVES
    for b in sorted(plan.blocks, key=lambda b: b.task == keep):
        if movable(plan, b, now) and not locked(b.task) and not allowed(plan, b, hours, now):
            plan = plan.without(lambda other: other.id == b.id)

    if order is None:
        waiting = [t for t in own_order(plan) if missing(plan, t) and not locked(t.id)]
        for in_order in (True, False):
            tried = _place_all(plan, waiting, hours, now, in_order)
            short_of = [t for t in lacking(tried) if not locked(t.id)]
            if not short_of:
                return tried
    else:
        short_of = list(plan.tasks.values())

    # Not enough room around the others, so they may move too.
    days = {max(t.day, day_of(now, hours).isoformat()) for t in short_of}
    everywhere = order is not None or any(t.kind == DEADLINE for t in short_of)
    affected = {t.id for t in short_of} | {
        b.task for b in plan.blocks if movable(plan, b, now) and not locked(b.task)
        and (everywhere or day_of(b.start, hours).isoformat() in days)}
    own = own_order(plan)
    if order is not None:
        wanted = {task_id: n for n, task_id in enumerate(order)}
        own.sort(key=lambda t: wanted.get(t.id, len(wanted)))
        affected = set(order)
    cleared = plan.without(lambda b: b.task in affected and movable(plan, b, now))
    waiting = [t for t in own if missing(cleared, t) and not locked(t.id) and (order is None or t.id in affected)]
    for in_order in (True, False):
        tried = _place_all(cleared, waiting, hours, now, in_order)
        if not any(missing(tried, t) for t in waiting):
            return tried

    # Space is short: work at risk of missing its due time, then priority, then my own order.
    at_risk = {t.id for t in lacking(tried) if t.kind == DEADLINE}
    waiting.sort(key=lambda t: (t.id not in at_risk, t.due if t.id in at_risk else RANK[t.priority]))
    return _place_all(cleared, waiting, hours, now, push=True, auto=auto)


# --- Repeating tasks ---

def add_copies(plan, now, hours):
    """Make the coming days' copies of repeating tasks. A dropped copy still counts, so it doesn't come back."""
    today = day_of(now, hours)
    have = {(t.series, t.origin or t.day) for t in plan.tasks.values() if t.series}
    latest = {t.series: t for t in sorted(plan.tasks.values(), key=lambda t: t.origin or t.day) if t.series}
    fresh = []
    for task in latest.values():
        if task.repeat == "never":
            continue
        origin = as_day(task.origin or task.day)
        for day in _days(today, 14 if task.repeat == "weekly" else 7):
            if day <= origin or (task.series, day.isoformat()) in have or (task.repeat == "weekdays" and day.weekday() >= 5) \
                    or (task.repeat == "weekly" and day.weekday() != origin.weekday()):
                continue
            shift = (day - as_day(task.day)).days
            later = lambda moment: None if moment is None else moment + shift * 86400
            fresh.append(replace(task, id=copy_id(task.series, day.isoformat()), day=day.isoformat(), start=later(task.start), due=later(task.due),
                                 not_before=later(task.not_before), state=OPEN, short=None, moves=0, reason="",
                                 missed=False, asking=False, deleted=False, origin=day.isoformat(), finished=None))
    return plan.with_task(*fresh) if fresh else plan
