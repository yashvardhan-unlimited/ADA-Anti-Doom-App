"""Talk to ADA: I press, speak and let go. Saaras writes it down, 105B answers, Bulbul says it. No Tk in here.

Whatever 105B suggests, only the steps below can happen, and the planner's own rules check each one. The recording is
never saved, and the last words are only kept in memory.
"""
import logging
import threading
import time
from collections import deque
from dataclasses import replace
from datetime import datetime, timedelta
from typing import NamedTuple

from . import background, lines, microphone, sarvam, voices
from .planner.guess import guess
from .planner.planner import Refused
from .planner.rearrange import compare, told, when
from .planner.schedule import (CHECK, DEADLINE, DONE, MOMENT, OPEN, PLANNED, at, day_of, day_start, gaps,
                               is_busy, missing)
from .planner.api import TaskForm
from .sarvam import companion, saaras
from .timing import SNOOZE_SECONDS

LISTENING, THINKING, ANSWER = "listening", "thinking", "answer"
TURNS = 6                  # how much of the talk 105B gets to know
FORGET_SECONDS = 10 * 60   # after this, a new talk begins
ANSWER_SECONDS = 25        # then the window goes away
ASK_SECONDS = 60           # a question waits longer. No answer changes nothing
MOST_TASKS = 25


class Shown(NamedTuple):
    """What the talk window shows. A new one each time something changes."""
    stage: str
    heard: str = ""
    text: str = ""          # her answer
    fact: str = ""          # what really changed
    choices: tuple = ()     # ((label, step), ...): nothing happens until I press one
    undo: int = None
    settings: bool = False  # offer the Settings page, for the key
    since: float = 0
    until: float = 0        # it goes away then


def situation(planner, tracker, app_type):
    """(what 105B may know, which id stands for which task). Only today, and the type of the app, not its name."""
    with planner.lock:
        plan, now, hours = planner.plan, planner.clock(), planner.hours()
        today, rows = day_of(now, hours), []
        for task in plan.tasks.values():
            blocks = [b for b in plan.blocks if b.task == task.id and b.state in (PLANNED, CHECK, DONE) and day_of(b.start, hours) == today]
            waiting = task.state == OPEN and (task.day == str(today) or task.asking or plan.of(task.id, CHECK)
                                              or task.due and day_of(task.due, hours) == today)
            if task.deleted or not blocks and not waiting or task.state not in (OPEN, DONE):
                continue
            first = next((b for b in blocks if b.state == PLANNED and b.end >= now), blocks[0] if blocks else None)
            state = ("done" if task.state == DONE else "did they finish it?" if first and first.state == CHECK or first and first.end < now
                     else "running now" if first and first.start <= now else "planned" if first else "has no time yet")
            rows.append((first.start if first else float("inf"), task, {
                "title": task.title, "type": task.kind, "priority": task.priority, "state": state,
                **({"time": f"{_clock(first.start)} to {_clock(first.end)}" if first.end > first.start else _clock(first.start)} if first else {}),
                **({"due": when(task.due, now, hours)} if task.due else {})}))
        rows = sorted(rows, key=lambda row: row[0])[:MOST_TASKS]
        free = sum(e - s for s, e in gaps(today, [b for b in plan.blocks if is_busy(plan, b, now)], hours, now))
    ids = {f"t{n}": task.id for n, (_, task, _) in enumerate(rows, 1)}
    return {"tasks": [{"id": name, **row[2]} for name, row in zip(ids, rows)], "free_minutes_left": round(free / 60),
            "app_in_front": app_type or "unknown", "studied_minutes": round(tracker.today(now)["effective"] / 60),
            "study_session_running": bool(tracker.session)}, ids


def _clock(moment):
    return time.strftime("%H:%M", time.localtime(moment))


class Talk:
    def __init__(self, planner, tracker, begin, app_type=lambda: "", settings=lambda: {}, speak=lambda *words: None, hush=lambda: None,
                 in_call=lambda: False, record=microphone.record, hear=saaras.transcribe, think=companion.reply,
                 key=sarvam.read_key, run=background.run):
        """begin(task_id): start it now. speak(text, code, speaker) returns when it is said, and hush() stops it."""
        self.planner, self.tracker, self.begin, self.app_type, self.settings = planner, tracker, begin, app_type, settings
        self.speak, self.hush, self.in_call, self.record, self.hear, self.think = speak, hush, in_call, record, hear, think
        self.key, self.run = key, run
        self.lock = threading.RLock()
        self.shown = None
        self.enough = threading.Event()   # set: the microphone goes off
        self.turn = 0                     # an answer to an older turn doesn't count any more
        self.turns, self.last = deque(maxlen=TURNS), 0.0
        self.by = ""                      # which model answered, if it was the backup

    @property
    def listening(self):
        return bool(self.shown) and self.shown.stage == LISTENING

    # --- What I press ---

    def start(self, card=""):
        """Listen now, also if she is still speaking. card: what the card said that I reply to."""
        with self.lock:
            if self.listening:
                return
            self.hush()
            self.turn += 1
            if time.monotonic() - self.last > FORGET_SECONDS:
                self.turns.clear()
            if card:
                self.turns.append({"you": card})
            if not self.key():
                return self._show(ANSWER, text=self.line("talk.no_key"), settings=True)
            if self.in_call():
                return self._show(ANSWER, text=self.line("talk.call"))
            self.enough = threading.Event()
            self._show(LISTENING, seconds=microphone.SECONDS)
            self.run(self._listen, self.turn, self.enough)

    def send(self):
        """I have said it."""
        self.enough.set()

    def close(self, hush=True):
        with self.lock:
            self.turn += 1
            self.enough.set()
            self.shown = None
        if hush:
            self.hush()

    def choose(self, number):
        """One of the buttons under a question."""
        with self.lock:
            shown = self.shown
            if not shown or number >= len(shown.choices):
                return
            self.hush()
            self._finish(shown.heard, "", shown.choices[number][1])

    def undo(self):
        with self.lock:
            shown = self.shown
            if not shown or shown.undo is None:
                return
            try:
                self.planner.undo(shown.undo)
                self._show(ANSWER, shown.heard, fact=self.line("undo") + " ✓")
            except Refused as why:
                self._show(ANSWER, shown.heard, fact=str(why))

    def forget(self):
        self.close()
        self.turns.clear()

    def now(self):
        """What to show, or None. Called all the time by the windows."""
        shown = self.shown
        if shown and shown.stage == ANSWER and time.monotonic() > shown.until:
            with self.lock:
                self.shown = shown = None if self.shown is shown else self.shown
        return shown

    # --- One turn, in the background ---

    def _listen(self, turn, enough):
        heard = self.by = ""
        try:
            audio = self.record(enough)
            if turn != self.turn:
                return
            self._show(THINKING, turn=turn)
            heard = self.hear(audio, "audio/wav") if audio else ""
            if not any(letter.isalnum() for letter in heard):
                return self._show(ANSWER, text=self.line("talk.nothing"), turn=turn)
            self._show(THINKING, heard, turn=turn)
            today, ids = situation(self.planner, self.tracker, self.app_type())
            settings = self.settings()
            answer = self.think(heard, today, list(self.turns), lines.LANGUAGES[settings["language"]]["english"] + voices.manner(settings))
        except microphone.NoMicrophone:
            return self._show(ANSWER, text=self.line("talk.no_mic"), turn=turn)
        except sarvam.LimitReached:
            return self._show(ANSWER, heard, self.line("calls.title"), turn=turn)
        except ValueError:  # 105B made no sense, twice
            return self._show(ANSWER, heard, self.line("talk.unclear"), turn=turn)
        except Exception as error:
            logging.warning("Talk: %s", sarvam.describe(error))
            refused = getattr(error, "status_code", None) in sarvam.REFUSED
            return self._show(ANSWER, heard, self.line("talk.offline"), sarvam.refusal(error) if refused else "", turn=turn)
        with self.lock:
            if turn != self.turn:
                return
            self.turns += [{"me": heard}, {"you": answer.say}]
            if answer.by not in ("", "Sarvam 105B"):
                self.by = self.line("talk.by", who=answer.by)
            mood = "gentle" if answer.upset else answer.mood
            steps = [step.model_copy(update={"task": ids.get(step.task)}) for step in answer.steps]
            text = answer.say
            if len(steps) == 1 and answer.sure and not self._loses(steps[0]):
                text = self._finish(heard, text, steps[0])
            else:
                self._show(ANSWER, heard, text, choices=tuple((self.label(step), step) for step in steps))
        settings = self.settings()
        if text and turn == self.turn and settings["voice"]:
            self.speak(text, lines.LANGUAGES[settings["language"]]["code"], voices.speaker_of(settings, mood if text == answer.say else ""))

    def _show(self, stage, heard="", text="", fact="", choices=(), undo=None, settings=False, seconds=0, turn=None):
        with self.lock:
            if turn is not None and turn != self.turn:
                return
            now = self.last = time.monotonic()
            self.shown = Shown(stage, heard, text, "\n".join(filter(None, [fact, self.by])), choices, undo, settings, now, now + (seconds or (ASK_SECONDS if choices else ANSWER_SECONDS)))

    # --- What she may do ---

    def line(self, key, **blanks):
        settings = self.settings()
        return lines.say(lines.of_cards(settings["language"]), key, voices.is_man(settings), **blanks)

    def _finish(self, heard, text, step):
        """Do it, and say what really happened. Returns what is left for her to say."""
        before = self.planner.plan
        try:
            label = self.label(step)
            self._do(step)
        except Refused as why:  # what she wanted to say isn't true now
            text = self.line("talk.refused")
            self._show(ANSWER, heard, text, str(why))
            return text
        except Exception as error:
            logging.warning("Talk: %s, %s", step.do, type(error).__name__)
            text = self.line("talk.refused")
            self._show(ANSWER, heard, text)
            return text
        after, now, hours = self.planner.plan, self.planner.clock(), self.planner.hours()
        changed = after is not before
        if step.do == "move_task":
            label = self.label(step, next((b.start for b in after.of(step.task, PLANNED) if b.end > now), None))
        others = told([c for c in compare(before, after, now) if c.task != step.task], after, now, hours) if changed else []
        facts = [f"✓ {label}", lines.changes(lines.of_cards(self.settings()["language"]), others)]
        self._show(ANSWER, heard, text, "\n".join(filter(None, facts)), undo=(self.planner.message() or {}).get("undo") if changed and step.do != "snooze" else None)
        return text

    def label(self, step, start=None):
        """The words on a button, from ADA and not from 105B, so that they always say what the button does.

        start: where a moved task really ended up."""
        now, hours, language = self.planner.clock(), self.planner.hours(), lines.of_cards(self.settings()["language"])
        task = self.planner.plan.tasks.get(step.task)
        title = step.new.title if step.do == "add_task" else task.title if task else ""
        title = title if len(title) <= 40 else title[:39].rstrip() + "…"  # a button is one line
        if step.do == "move_task":
            if not start and step.start:
                start = at(step.day or day_of(now, hours), f"{step.start:%H:%M}", hours)
            return self.line("talk.move", task=title, time=lines.moment(language, when(start, now, hours))) if start else self.line("talk.later", task=title)
        return self.line(f"talk.{step.do}", task=title, length=lines.length(language, SNOOZE_SECONDS))

    def _loses(self, step):
        """Would this drop or shorten something? Then she asks first."""
        if step.do == "drop_task":
            return True
        changes = self.planner.postponed(step.task) if self._postpones(step) else None
        return any(kind not in ("moved", "more_one", "more_many") for kind, _ in changes or ())

    def _postpones(self, step):
        """Moved without a time or a day: the planner chooses."""
        task = self.planner.plan.tasks.get(step.task)
        return bool(step.do == "move_task" and task and not step.start and not step.day and not task.fixed)

    def _do(self, step):
        planner, now, hours = self.planner, self.planner.clock(), self.planner.hours()
        if step.do == "start_study":
            return None if self.tracker.session else self.tracker.start(now)
        if step.do == "stop_study":
            return self.tracker.stop(now) if self.tracker.session else None
        if step.do == "add_task":
            form = step.new.form(datetime.fromtimestamp(now))
            if not form["minutes"] and form["kind"] != MOMENT:
                usual = guess(form["title"], day_of(now, hours), now, hours, planner.plan.tasks.values())
                form["minutes"] = usual["minutes"] or 60
            return planner.add([TaskForm(**form).task(hours)])
        task = planner.plan.tasks.get(step.task)
        if not task or task.state != OPEN:
            raise Refused("That task isn't open any more.")
        if step.do == "start_task":
            return self.begin(task.id)
        if step.do == "done":
            return planner.finish(task.id)
        if step.do == "drop_task":
            return planner.drop(task.id)
        if step.do == "snooze":
            block = next((b for b in planner.plan.of(task.id, PLANNED) if b.start <= now + SNOOZE_SECONDS), None)
            if not block:
                raise Refused("It hasn't started yet.")
            return planner.snooze(block.id)
        return self._move(task, step, now, hours)

    def _move(self, task, step, now, hours):
        if self._postpones(step):
            return self.planner.postpone(task.id)
        today = day_of(now, hours)
        day = step.day or (today if step.start else today + timedelta(days=1))
        clock = f"{step.start:%H:%M}" if step.start else _clock(task.start) if task.fixed else ""
        start = at(day, clock, hours) if clock else None
        if start and start <= now and not step.day:  # "at 6" when it is 7 means tomorrow
            day, start = day + timedelta(days=1), at(day + timedelta(days=1), clock, hours)
        if task.kind == DEADLINE:  # its work is split, so it only gets a new beginning
            new = replace(task, not_before=start or day_start(day, hours))
        else:
            new = replace(task, day=str(day), start=start, not_before=None)
        self.planner.edit(task.id, new)
        if missing(self.planner.plan, self.planner.plan.tasks[task.id]):
            self.planner.undo(self.planner.message()["undo"])
            raise Refused("There is no room for it then.")
