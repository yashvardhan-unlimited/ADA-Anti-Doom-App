"""Keeps my tasks and their times, reminds me, and rearranges the day when I miss something.

schedule.py and rearrange.py decide. This file remembers, watches the clock and talks to the rest of ADA.
"""
import logging
import sqlite3
import threading
import time
from dataclasses import asdict, fields, replace
from datetime import timedelta

from .. import background, lines
from ..sarvam import describe, who
from ..cards import NOTICE, QUESTION, REMINDER
from ..timing import (ANSWER_SECONDS, DEMO, MOMENT_SECONDS, MORE_SECONDS, PREPARE_SECONDS, SHORTEST_TASK,
                      SNOOZE_SECONDS)
from . import view
from .rearrange import Broken, Change, compare, miss, overdue, ready, rearrange, told, when
from .schedule import (CHECK, DEADLINE, DONE, DROPPED, MISSED, MOMENT, OPEN, PLANNED, SESSION, Block, Hours, Plan, Task,
                       add_copies, as_day, day_of, day_start, in_turn, missing, movable, new_id, own_order, settle,
                       smallest, stamp, work_left)
from .spare import tightest


class Refused(Exception):
    """Something I asked for that can't be done. The text is shown to me."""


def _known(kind, data):
    names = {f.name for f in fields(kind)}
    return kind(**{k: v for k, v in data.items() if k in names})


def pack(plan):
    return {"tasks": [asdict(t) for t in plan.tasks.values()], "blocks": [asdict(b) for b in plan.blocks]}


def unpack(tasks, blocks):
    return Plan({t["id"]: _known(Task, t) for t in tasks}).with_block(*(_known(Block, b) for b in blocks))


class Planner:
    def __init__(self, store, tracker=None, clock=time.time, show=lambda kind, data: None, say=lambda *what: None,
                 prepare=lambda *what: None, on_task=lambda: None, choose=None, run=background.run,
                 on_done=lambda task: None):
        """show(kind, data) puts a card in the queue. say(kind, data) and prepare(kind, data) handle the voice.
        on_task() is called when the current task changes. choose(plan, now, hours) asks the model for choices.
        """
        self.store, self.tracker, self.clock = store, tracker, clock
        self.show, self.say, self.prepare, self.on_task, self.choose, self.run = show, say, prepare, on_task, choose, run
        self.on_done = on_done  # on_done(task): I ticked it off
        self.lock = threading.RLock()
        self.plan = unpack(*store.load_plan())
        self.unsaved = False    # the disk is full, so the timetable is newer than the file
        self.thinking = False   # a rearrangement is on its way
        self.prepared = set()   # blocks whose spoken reminder is ready
        self.gone = []          # titles of moments missed since the last summary

    # --- Saving ---

    def hours(self):
        s = self.store.get("settings", {})
        base = Hours()
        return Hours(tuple(s.get("weekday") or base.weekday), tuple(s.get("weekend") or base.weekend),
                     s.get("gap", base.gap))

    def _save(self, plan, undo=None, text="", by="", why="", told=()):
        """undo: the timetable to go back to. text: one line about what changed. told: the same for a card in my language.
        All of it or, on a full disk, nothing."""
        more = {} if undo is None else {"before": pack(undo), "message": {"text": text, "by": by, "why": why, "told": told}}
        self.store.save_plan(**pack(plan), **more)
        self.plan, self.unsaved = plan, False

    def _go_on(self, plan, *more):
        """_save() for what ADA does by herself. On a full disk she goes on without saving, and tries again every second. Returns: is it saved?"""
        try:
            self._save(plan, *more)
        except sqlite3.OperationalError as error:
            if not self.unsaved:
                logging.error("the timetable isn't saved: %s", error)
            self.plan, self.unsaved = plan, True
        return not self.unsaved

    def message(self):
        found = self.store.get("plan_message")
        if not found:
            return None
        return {**found, "undo": found["undo"] if found["undo"] == self.store.last_undo() else None}

    def undo(self, row):
        """Go back to the timetable before the last change."""
        with self.lock:
            before = self.store.undo(row)
            if before is None:
                raise Refused("Something else changed since then, so that can't be undone.")
            plan, now = unpack(before["tasks"], before["blocks"]), self.clock()
            # What has ended by now would be missed again at once, so I check those rows myself.
            plan = plan.with_block(*(replace(b, state=CHECK) for b in plan.blocks
                                     if b.state == PLANNED and b.end <= now and plan.tasks[b.task].kind != MOMENT))
            self.store.save_plan(**pack(plan), message={"text": "The earlier timetable is back.", "by": ""}, back_to=row)
            self.plan = plan
            self._set_current()

    def forget(self):
        """My data was deleted."""
        with self.lock:
            self.plan, self.gone, self.prepared = Plan(), [], set()

    def reload(self):
        """The timetable in the store is another one now, from a backup."""
        with self.lock:
            self.forget()
            self.plan = unpack(*self.store.load_plan())

    def merge(self, changed):
        """Another laptop changed these. changed: {id: (task, blocks), or None if it is gone}. My Undo keeps working, without bringing them back."""
        def into(plan):
            tasks = {key: changed[key][0] if changed.get(key) else task for key, task in plan.tasks.items() if changed.get(key, True)}
            new = sorted((found[0] for key, found in changed.items() if found and key not in tasks), key=lambda t: (t.day, t.id))
            return replace(plan, tasks={**tasks, **{t.id: t for t in new}}).without(lambda b: b.task in changed) \
                .with_block(*(b for found in changed.values() if found for b in found[1]))
        with self.lock:
            self.store.change_undo(lambda old: pack(into(unpack(old["tasks"], old["blocks"]))))
            self._save(into(self.plan))

    def tidy(self):
        """After merge(): two tasks at the same time get out of each other's way."""
        with self.lock:
            plan = settle(self.plan, self.clock(), self.hours())
            if plan != self.plan:
                self._save(plan)
            self._set_current()

    # --- My changes ---

    def _check(self, task):
        now = self.clock()
        if not task.title:
            raise Refused("Give the task a name.")
        if task.kind == MOMENT and task.start is None:
            raise Refused(f"What time is {task.title}?")
        if task.kind == SESSION and not task.minutes:
            raise Refused(f"How long will {task.title} take?")
        if task.kind == DEADLINE and not task.due:
            raise Refused(f"When is {task.title} due?")
        if task.kind == DEADLINE and not task.minutes:
            raise Refused(f"How much work does {task.title} need?")
        if task.kind != MOMENT and task.minutes < SHORTEST_TASK:
            raise Refused(f"{task.title} needs at least {SHORTEST_TASK} minutes.")
        if task.kind == SESSION and task.minutes > 24 * 60:
            raise Refused(f"{task.title} can't be longer than a day.")
        if task.start is not None and task.start + task.minutes * 60 <= now - 60:
            raise Refused(f"{task.title} would already be over. Choose a later time.")
        if task.kind == SESSION and task.start is None and as_day(task.day) < day_of(now, self.hours()):
            raise Refused("That day has passed.")
        if task.due and task.due <= now:
            raise Refused(f"The deadline of {task.title} has passed.")
        first = max(task.start or 0, task.not_before or 0, stamp(task.day, "00:00"))
        if task.due and first >= task.due:
            raise Refused(f"{task.title} can't start after its deadline.")
        if task.due and task.start and task.start + task.minutes * 60 > task.due:
            raise Refused(f"{task.title} would end after its deadline.")

    def _finish_change(self, plan, text, order=None, keep=None):
        """Give everything a place, save, and say what happened."""
        now, hours, before = self.clock(), self.hours(), self.plan
        plan = settle(add_copies(plan, now, hours), now, hours, order, keep=keep)
        self._save(plan, before, text(plan) if callable(text) else text)
        self._set_current()

    def _where(self, plan, task_id):
        """'DSA: 5 PM', or why it has no time"""
        now, hours, task = self.clock(), self.hours(), plan.tasks[task_id]
        if missing(plan, task):
            return f"No room for {task.title}. {view.no_room(plan, task, now, hours)}"
        planned = plan.of(task_id, PLANNED)
        return f"{task.title}: {when(planned[0].start, now, hours)}" if planned else f"{task.title} saved"

    def add(self, tasks, then=()):
        """then: the places in the list of what comes after the task before it, because I said so."""
        with self.lock:
            for task in tasks:
                self._check(task)
            tasks = [self._series(t) for t in tasks]
            where = lambda plan: ". ".join(self._where(plan, t.id).rstrip(".") for t in tasks[:3])
            more = f" and {len(tasks) - 3} more" if len(tasks) > 3 else ""
            plan = self.plan.with_task(*tasks)
            for n in then:
                plan = in_turn(plan, tasks[n - 1].id, tasks[n].id, self.clock(), self.hours())
            self._finish_change(plan, lambda plan: f"Added {where(plan)}{more}.")
            return [t.id for t in tasks]

    def _task(self, task_id):
        if task_id not in self.plan.tasks:
            raise Refused("That task is gone.")
        return self.plan.tasks[task_id]

    def _block(self, block_id):
        found = [b for b in self.plan.blocks if b.id == block_id]
        if not found:
            raise Refused("That row is gone.")
        return found[0]

    def edit(self, task_id, new):
        """new: a Task made from the form. Only its own fields count, not what ADA keeps about it."""
        with self.lock:
            old, plan, now = self._task(task_id), self.plan, self.clock()
            if new.minutes == old.length:  # the form shows the shortened length
                new = replace(new, minutes=old.minutes)
            kept = replace(new, id=old.id, series=old.series, state=old.state, short=old.short, moves=old.moves,
                           reason=old.reason, missed=old.missed, asking=old.asking, finished=old.finished,
                           origin=old.origin or old.day if old.series else "")
            when_fields = lambda t: (t.kind, t.day, t.minutes, t.start, t.due, t.not_before)
            if when_fields(kept) == when_fields(old):
                if not kept.title:
                    raise Refused("Give the task a name.")
                task = kept
            else:
                if old.state == DONE:
                    raise Refused("It's done already. Untick it first.")
                task = replace(kept, state=OPEN, short=None, moves=0, reason="", missed=False, asking=False)
                self._check(task)
                planned = plan.of(task_id, PLANNED)
                only_length = when_fields(replace(task, minutes=0)) == when_fields(replace(old, minutes=0))
                if planned and only_length and task.kind == SESSION:  # it stays where it is, and the others make room
                    b = planned[0]
                    plan = plan.with_block(replace(b, end=max(b.start + task.minutes * 60, now)))
                else:
                    same = task.kind == old.kind  # or else a part that's done would count as the whole session
                    plan = plan.without(lambda b: b.task == task_id and not (same and b.state == DONE))
            if task.repeat != old.repeat:
                plan, task = self._repeat_changed(plan, task)
            self._finish_change(plan.with_task(task), lambda plan: f"Saved {self._where(plan, task_id).rstrip('.')}.",
                                keep=task_id)

    @staticmethod
    def _series(task):
        """A new series if this task repeats."""
        return replace(task, series=new_id(), origin=task.day) if task.repeat != "never" else replace(task, series="", origin="")

    def _repeat_changed(self, plan, task):
        """The later copies follow the new choice."""
        later = {t.id for t in plan.tasks.values() if task.series and t.series == task.series and t.day > task.day}
        plan = replace(plan, tasks={k: t for k, t in plan.tasks.items() if k not in later})
        plan = plan.without(lambda b: b.task in later)
        same = [replace(t, repeat="never", series="") for t in plan.tasks.values() if task.series and t.series == task.series]
        return plan.with_task(*same), self._series(task)

    def drop(self, task_id):
        """Off the plan, but it can come back."""
        with self.lock:
            task = self._task(task_id)
            plan = self.plan.without(lambda b: b.task == task_id and b.state != DONE)
            self._save(plan.with_task(replace(task, state=DROPPED, missed=False, asking=False, reason="Dropped by you")),
                       self.plan, f"{task.title} dropped.")
            self._set_current()

    def delete(self, task_id, coming=False):
        """Gone, unless I undo it. coming: also every later copy of a repeating task."""
        with self.lock:
            task, tasks = self._task(task_id), self.plan.tasks
            gone = {task_id} | {t.id for t in tasks.values() if coming and task.series and t.series == task.series and t.day >= task.day}
            plan = self.plan.without(lambda b: b.task in gone)
            plan = replace(plan, tasks={k: t for k, t in tasks.items() if k not in gone})
            if coming:
                plan = plan.with_task(*(replace(t, repeat="never") for t in plan.tasks.values() if task.series and t.series == task.series))
            elif task.series:  # its day stays taken, or ADA would make this copy again. In its place, so the newest copy stays the newest
                empty = replace(task, state=DROPPED, deleted=True, missed=False, asking=False)
                plan = replace(plan, tasks={k: empty if k == task_id else t for k, t in tasks.items()})
            self._save(plan, self.plan, f"{task.title} deleted.")
            self._set_current()

    def restore(self, task_id):
        with self.lock:
            task, now, hours = self._task(task_id), self.clock(), self.hours()
            if task.due and task.due <= now:
                raise Refused(f"The deadline of {task.title} has passed. Add it again with a new one.")
            past = task.start is not None and task.start + task.minutes * 60 <= now
            if past and task.kind == MOMENT:
                raise Refused(f"The time of {task.title} has passed. Add it again with a new one.")
            task = replace(task, state=OPEN, missed=False, asking=False, reason="", short=None, moves=0, finished=None,
                           start=None if past else task.start, day=max(task.day, day_of(now, hours).isoformat()))
            self._finish_change(self.plan.with_task(task), lambda plan: f"Restored {self._where(plan, task_id).rstrip('.')}.")

    def reorder(self, task_id, day, up=None, before=None):
        """Move a flexible task up or down one place, or to just before another one."""
        with self.lock:
            now, hours = self.clock(), self.hours()
            task = self._task(task_id)
            here = {b.task for b in self.plan.blocks if movable(self.plan, b, now) and day_of(b.start, hours) == as_day(day)}
            order = [t.id for t in own_order(self.plan) if t.id in here]
            if task_id not in order:
                raise Refused("It has a fixed time. Change its start instead." if task.fixed else "It can't move any more.")
            place = order.index(task_id)
            order.remove(task_id)
            if up is not None:
                place = max(0, place - 1) if up else place + 1
            else:
                place = order.index(before) if before in order else len(order)
            order.insert(place, task_id)
            first = lambda plan: next((b.start for b in plan.of(task_id, PLANNED)), None)
            self._finish_change(self.plan, lambda plan: (
                self._where(plan, task_id) if first(plan) is None
                else f"{task.title} moved to {when(first(plan), now, hours)}." if first(plan) != first(self.plan)
                else f"{task.title} doesn't fit {'earlier' if up else 'there'}."), order)

    def tick_off(self, block_id, done=True):
        with self.lock:
            block, now, before = self._block(block_id), self.clock(), self.plan
            if not done and block.state != DONE:
                return
            task = replace(before.tasks[block.task], finished=None)
            if done:
                plan = before.with_block(replace(block, state=DONE))
                task = replace(task, missed=False, asking=False)
                if task.kind != DEADLINE or not work_left(plan, task):
                    task = replace(task, state=DONE, finished=now)
                    plan = plan.without(lambda b: b.task == task.id and b.state in (PLANNED, CHECK))
                elif task.state == MISSED:
                    task = replace(task, state=OPEN)
                self._save(plan.with_task(task), before, f"{task.title} done.")
                self.on_done(task)
            else:
                state = PLANNED if block.end > now or (task.kind == MOMENT and block.start > now) else CHECK
                if task.kind == MOMENT and state == CHECK:
                    self._save(before.with_block(replace(block, state=MISSED)).with_task(replace(task, state=MISSED)),
                               before, f"{task.title} not done.")
                else:
                    plan = before.with_block(replace(block, state=state, asked=None)).with_task(replace(task, state=OPEN))
                    self._finish_change(plan, f"{task.title} not done.")
            self._set_current()

    def finish(self, task_id):
        """The whole task is done, also the work that was still planned."""
        with self.lock:
            task, before = self._task(task_id), self.plan
            if task.state == DONE:
                return
            waiting = before.of(task_id, PLANNED, CHECK) or before.of(task_id, MISSED)[-1:]
            plan = before.without(lambda b: b in waiting)
            if waiting:
                plan = plan.with_block(replace(waiting[0], state=DONE))
            self._save(plan.with_task(replace(task, state=DONE, missed=False, asking=False,
                                              finished=self.clock())), before, f"{task.title} done.")
            self.on_done(task)
            self._set_current()

    def reopen(self, task_id):
        """It isn't done after all. Work that finish() took off the timetable gets a place again."""
        with self.lock:
            task = self._task(task_id)
            if task.state != DONE:
                return
            if task.due and task.due <= self.clock():
                raise Refused(f"The deadline of {task.title} has passed. Add it again with a new one.")
            done = self.plan.of(task_id, DONE)
            if done:
                self.tick_off(done[-1].id, False)
            else:
                self.restore(task_id)

    def put(self, make, text=""):
        """For the goal plans. make(plan, now, hours) -> the timetable with their work. It is one change with one Undo, and every rule still holds."""
        with self.lock:
            now, hours, before = self.clock(), self.hours(), self.plan
            plan = make(before, now, hours)
            if plan != before:
                self._save(settle(plan, now, hours), before, text)
                self._set_current()

    def tell(self, text):
        """One line about the last change. Its Undo stays."""
        with self.lock:
            self.store.set("plan_message", {"text": text, "by": "", "why": "", "told": (), "undo": self.store.last_undo()})

    def replan(self):
        """My free hours changed."""
        with self.lock:
            before = self.plan
            plan = settle(before, self.clock(), self.hours())
            if plan != before:
                self._save(plan, before, "The timetable follows your new free hours.")
                self._set_current()

    # --- My answers ---

    def answer(self, block_id, said):
        """said: yes, more or no, to "Did you finish?" """
        with self.lock:
            block, now = self._block(block_id), self.clock()
            task = self.plan.tasks[block.task]
            if block.state not in (PLANNED, CHECK) or block.start > now or task.kind == MOMENT:
                return
            if said == "yes":
                self.tick_off(block_id)
            elif said == "more":
                longer = replace(block, state=PLANNED, end=now + MORE_SECONDS, asked=None)
                self._finish_change(self.plan.with_block(longer), f"More time for {task.title}, until {when(longer.end, now, self.hours())}.")
            else:
                self._save(miss(self.plan, block))
                self._think()

    def decide(self, task_id, choice):
        """choice: now, smaller or drop, for a task that was moved too often."""
        with self.lock:
            task, now = self._task(task_id), self.clock()
            if not task.asking:
                return
            if choice == "drop":
                return self.drop(task_id)
            fresh = replace(task, asking=False, missed=False, moves=0, reason="", start=None,
                            day=max(task.day, day_of(now, self.hours()).isoformat()))
            plan = self.plan
            if choice == "smaller":
                if task.kind == SESSION:
                    fresh = replace(fresh, short=smallest(task))
                else:  # half of the work that is left
                    fresh = replace(fresh, minutes=task.minutes - work_left(plan, task) // 2)
            else:
                minutes = min(missing(plan, fresh), 90 if task.kind == DEADLINE else 24 * 60)
                plan = plan.with_block(Block(task.id, now, now + minutes * 60))
            self._finish_change(plan.with_task(fresh), lambda plan: f"{self._where(plan, task_id).rstrip('.')}.")

    # --- For the Guard ---

    def spare(self):
        """The task that needs me first, and when I have to start: (task, moment), or None if nothing is waiting."""
        with self.lock:
            studied = self.tracker.effective_between if self.tracker else lambda start, end: 0
            found = tightest(self.plan, self.clock(), self.hours(), studied)
            return found and (self.plan.tasks[found.task], found.stop)

    def start_now(self, task_id):
        """Its next block begins now, and the others make room. A time that I chose stays."""
        with self.lock:
            task, now, hours = self._task(task_id), self.clock(), self.hours()
            if task.state != OPEN or task.fixed or any(b.start <= now < b.end for b in self.plan.of(task_id, PLANNED)):
                return
            waiting = self.plan.of(task_id, PLANNED)
            minutes = waiting[0].minutes if waiting else min(missing(self.plan, task), 90)
            if not minutes:
                return
            running = [b for b in self.plan.blocks if b.state == PLANNED and b.start <= now < b.end and not self.plan.tasks[b.task].fixed]
            plan = self.plan.without(lambda b: b in waiting[:1] + running).with_block(Block(task_id, now, now + minutes * 60, reminded=True))
            self._finish_change(plan.with_task(replace(task, day=min(task.day, day_of(now, hours).isoformat()))),
                                f"{task.title} started.", keep=task_id)

    def _postponed(self, task_id):
        """(the timetable with this task on a later day, what changed), or None if it can't wait."""
        now, hours, task = self.clock(), self.hours(), self.plan.tasks.get(task_id)
        if not task or task.state != OPEN or task.kind == MOMENT or task.repeat != "never":
            return None
        tomorrow = day_of(now, hours) + timedelta(days=1)
        later = replace(task, start=None, day=max(task.day, tomorrow.isoformat()), not_before=day_start(tomorrow, hours))
        if later.due and later.due <= later.not_before:
            return None
        plan = settle(self.plan.without(lambda b: b.task == task_id and b.state == PLANNED).with_task(later), now, hours)
        if missing(plan, plan.tasks[task_id]):
            return None
        return plan, told(compare(self.plan, plan, now), plan, now, hours)

    def postponed(self, task_id):
        """What moving this task to a later day would change, for lines.changes. None: it can't move."""
        with self.lock:
            found = self._postponed(task_id)
            return found and found[1]

    def postpone(self, task_id):
        with self.lock:
            found = self._postponed(task_id)
            if not found:
                raise Refused("It can't move to a later day.")
            self._save(found[0], self.plan, lines.changes(lines.ENGLISH, found[1]), told=found[1])
            self._set_current()

    def snooze(self, block_id):
        with self.lock:
            block = self._block(block_id)
            if block.state == PLANNED:
                self._save(self.plan.with_block(replace(block, remind_at=self.clock() + SNOOZE_SECONDS, reminded=False)))

    # --- The current task: the lock card, the voice and the video check all read it ---

    def set_task(self, title, link):
        """Work on something else, until the next block starts. An empty title goes back to the timetable."""
        with self.lock:
            self.store.set("task", {"title": title, "link": link, "by": "me" if title else "plan", "since": self.clock()})
            self._set_current()
        self.on_task()

    def _set_current(self):
        now, was = self.clock(), self.store.get("task", {})
        block = view.current(self.plan, now)
        if was.get("title") and was.get("by", "me") == "me":
            if not block or not was.get("since", 0) < block.start <= now:
                return
        if block:
            task = self.plan.tasks[block.task]
            new = {"title": task.title, "link": task.link, "by": "plan"}
        else:
            new = {"title": "", "link": "", "by": "plan"}
        if (was.get("title", ""), was.get("link", "")) != (new["title"], new["link"]) or was.get("by") != "plan":
            self.store.set("task", new)
            self.on_task()

    # --- The clock ---

    def tick(self):
        """Called every second."""
        with self.lock:
            now, hours = self.clock(), self.hours()
            plan = add_copies(self.plan, now, hours)
            if plan is not self.plan:
                plan = settle(plan, now, hours)
            plan = self._remind(self._ended(plan, now), now)
            if plan != self.plan or self.unsaved:
                self._go_on(plan)
            self._set_current()
            if self.gone or any(t.missed for t in plan.tasks.values()) or overdue(plan, now) is not plan:
                self._think()

    def _ended(self, plan, now):
        """Ask about what has just ended, and decide about what I didn't answer."""
        for b in plan.blocks:
            task = plan.tasks[b.task]
            if b.state != PLANNED or b.end > now or task.state != OPEN:
                continue
            if task.kind == MOMENT:
                if now > (b.remind_at or b.start) + MOMENT_SECONDS:
                    plan = miss(plan, b)
                    self.gone.append(task.title)
            elif b.asked is None and now - b.end <= ANSWER_SECONDS:
                plan = plan.with_block(replace(b, asked=now))
                self.show(QUESTION, b.id)
            elif now - (b.asked or b.end) > ANSWER_SECONDS:
                studied = self.tracker.effective_between(b.start, b.end) if self.tracker else 0
                enough = studied >= (b.end - b.start) / 2
                plan = plan.with_block(replace(b, state=CHECK)) if enough else miss(plan, b)
        return plan

    def _remind(self, plan, now):
        for b in plan.blocks:
            task, at = plan.tasks[b.task], b.remind_at or b.start
            if b.state != PLANNED or b.reminded or task.state != OPEN or now < at - PREPARE_SECONDS:
                continue
            if not now < (at + MOMENT_SECONDS if task.kind == MOMENT else b.end):
                continue
            aloud = task.priority == "high" or task.kind == MOMENT
            if now >= at:
                plan = plan.with_block(replace(b, reminded=True))
                self.show(REMINDER, b.id)
                if aloud:
                    self.say(REMINDER, task.title)
            elif aloud and (b.id, at) not in self.prepared:
                self.prepared.add((b.id, at))
                self.prepare(REMINDER, task.title)
        return plan

    # --- Rearranging ---

    def _think(self):
        if not self.thinking:
            self.thinking = True
            self.run(self._rearrange)

    def _rearrange(self):
        """Off the clock's thread, because the model may take a while."""
        try:
            with self.lock:
                before, now, hours = overdue(self.plan, self.clock()), self.clock(), self.hours()
            choices = []
            if self.choose and any(t.missed for t in ready(before, now, hours).tasks.values()):
                try:
                    choices = self.choose(before, now, hours)
                except Exception as error:  # the rules in rearrange.py can do it alone
                    logging.warning("Sarvam 105B: %s", describe(error))
            with self.lock:
                self._apply(choices)
        except Exception:
            logging.exception("rearranging")
            with self.lock:  # never try the same thing every second
                self._go_on(self.plan.with_task(*(replace(t, missed=False, state=MISSED) for t in self.plan.tasks.values() if t.missed)))
        finally:
            self.thinking = False

    def _apply(self, choices):
        now, hours = self.clock(), self.hours()
        before, still_open = self.plan, overdue(self.plan, now)
        try:
            plan, changes = rearrange(still_open, now, hours, choices)
        except Broken:
            logging.warning("%s broke a rule, so ADA decided", who(choices))
            choices = []
            plan, changes = rearrange(still_open, now, hours)
        late = [Change(t.id, "missed") for t in still_open.tasks.values() if t.state != before.tasks[t.id].state]
        missed = [t for t in before.tasks.values() if t.missed]
        known = {c.task for c in late + changes}
        gone = [*dict.fromkeys(self.gone), *(t.title for t in missed if t.id not in known)]
        self.gone = []
        what = told(late + changes, plan, now, hours) + [["missed", {"task": title}] for title in gone]
        text = lines.changes(lines.ENGLISH, what)
        if not what:
            return
        first = next((c for c in changes if c.kind in ("moved", "dropped", "shortened")), None)
        why = plan.tasks[first.task].reason.partition(": ")[2] if first else ""
        saved = self._go_on(plan, self._as_it_was(before), text, who(choices) if choices else "", why, what)
        self._set_current()
        if late + changes and saved:
            self.show(NOTICE, self.store.get("plan_message"))
        if first:
            at = when(first.start, now, hours) if first.start else ""
            self.say(NOTICE, (first.kind, plan.tasks[first.task].title, at))
        for c in changes:
            if c.kind == "asking":
                self.show(QUESTION, c.task)

    @staticmethod
    def _as_it_was(plan):
        """The timetable to go back to. What was missed becomes "Check this", or it would be missed again at once."""
        for t in plan.tasks.values():
            if t.missed:
                last = plan.of(t.id, MISSED)[-1:]
                plan = plan.with_task(replace(t, missed=False)).with_block(*(replace(b, state=CHECK) for b in last))
        return plan

    # --- For the cards and the dashboard ---

    def question(self, block_or_task):
        """What to ask in a question card: ("finish", task, block), ("decide", task, None), or None if it's settled."""
        with self.lock:
            task = self.plan.tasks.get(block_or_task)
            if task:
                return ("decide", task, None) if task.asking and task.state == OPEN else None
            for b in self.plan.blocks:
                if b.id == block_or_task and b.state == PLANNED and b.asked and self.plan.tasks[b.task].state == OPEN:
                    return "finish", self.plan.tasks[b.task], b
        return None

    def reminder(self, block_id):
        """(task, block) while the reminder still makes sense, or else None."""
        with self.lock:
            for b in self.plan.blocks:
                if b.id == block_id and b.state == PLANNED:
                    task, now = self.plan.tasks[b.task], self.clock()
                    until = b.start + MOMENT_SECONDS if task.kind == MOMENT else b.end
                    return (task, b) if task.state == OPEN and now < until and not (b.remind_at or 0) > now else None
        return None

    def look(self, day=None):
        with self.lock:
            now, hours = self.clock(), self.hours()
            found = view.day_view(self.plan, day or day_of(now, hours), now, hours)
            return {**found, "message": self.message(), "now": now, "thinking": self.thinking, "demo": DEMO}

    def coming(self):
        with self.lock:
            return view.coming(self.plan, self.clock(), self.hours())

    def tasks(self):
        with self.lock:
            now, hours = self.clock(), self.hours()
            return {"today": day_of(now, hours).isoformat(), "tasks": view.task_list(self.plan, now, hours)}

    def week(self, day=None):
        with self.lock:
            now, hours = self.clock(), self.hours()
            return view.week(self.plan, day or day_of(now, hours), now, hours)
