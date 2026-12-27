"""What I can tell the robot in one line, and what it does then. No Tk in here.

Words it doesn't know as an order become a line in the timetable, with the same guesses as there.
"""
import logging
import re
import time
from datetime import date, datetime
from typing import NamedTuple

from fastapi import HTTPException

from . import sarvam
from .alarms import next_time
from .planner.api import TaskForm
from .planner.guess import guess
from .planner.planner import Refused
from .planner.rearrange import clock as clock_text
from .planner.rearrange import when
from .planner.schedule import CHECK, DEADLINE, PLANNED, SESSION, day_of

HELP = ('Try "gym 6 pm", "submit report by friday 5 pm", "done gym", "alarm 6:30 am", "start studying", "what\'s next", '
        '"remember exam form" or "open alarms".')
PAGES = {"plan": r"ada|app|timetable|time table|plan|goals?", "tasks": r"(?:all )?tasks?", "alarms": r"alarms?",
         "screen": r"screen ?time", "bot": r"bot|robot", "voices": r"voices?", "settings": r"settings?"}
DAILY = [(r"every ?day|daily|roz", list(range(7)), "every day"), (r"(?:on |every )?weekdays?", list(range(5)), "on weekdays"),
         (r"(?:on |every )?weekends?", [5, 6], "on weekends")]
_STUDY = r"(?:my )?(?:study(?:ing)?(?: session)?|focus(?: session)?|session|padhai)"

# (what it means, the words). The first that fits the whole line wins. A group is what the order is about.
ORDERS = [(what, re.compile(words, re.I)) for what, words in [
    ("undo", r"undo(?: that| it)?"),
    ("help", r"help|hello|hi|hey|what can you do"),
    ("hide", r"hide(?: yourself| robot)?|go away"),
    ("study", rf"(?:start|begin|resume) {_STUDY}|padhai shuru(?: karo)?"),
    ("stop", rf"(?:stop|end|pause) {_STUDY}|padhai (?:band|khatam)(?: karo)?"),
    *((f"open {page}", rf"(?:open|show|go to)(?: me)?(?: the| my)? (?:{words})(?: page)?") for page, words in PAGES.items()),
    ("next", r"(?:what(?:'s| is)? |whats )?(?:next|now|up next|today|planned)(?: today)?|aage kya(?: hai)?|(?:my )?day"),
    ("time", r"(?:how much |what(?:'s| is) )?(?:my |is my )?(?:screen ?time|attention span)(?: today)?"),
    ("scrolls", r"(?:how many )?(?:scrolls?|shorts)(?: do i have| are)?(?: left)?|is (?:the )?feed locked"),
    ("alarm", r"(?:(?:set|add|new|make)(?: an?| the)? )?alarm(?: (.+))?"),
    ("alarm", r"(.+) alarm"),
    ("wake", r"wake me(?: up)?(?: (.+))?"),
    ("goal month", r"month(?:ly|'s)? goal:? (.+)"),
    ("goal week", r"(?:week(?:ly|'s)? )?goal:? (.+)"),
    ("goal mind", r"(?:remember|keep in mind|yaad rakhna|note)(?: that)?:? (.+)"),
    ("done", r"(?:i(?:'ve| have)? )?(?:done(?: with)?|did|finished|completed|tick(?: off)?) (.+)"),
    ("done", r"(.+?) (?:is )?(?:done|finished|completed|ho gay[ai]|kar li?ya)"),
    ("delete", r"(?:delete|remove|cancel) (.+)"),
]]


def read(text):
    """(what I want, what it is about)"""
    text = " ".join(text.split()).rstrip("?!. ")
    for what, words in ORDERS:
        found = words.fullmatch(text)
        if found:
            about = (found[1] or "") if words.groups else ""
            if what == "wake":
                return "alarm", f"wake up {about}".strip()
            return ("open", what.split()[1]) if what.startswith("open ") else (what, about)
    return "add", text


class Answer(NamedTuple):
    text: str
    again: str = ""   # put this back into the box, for me to complete
    page: str = ""    # open this page
    undo: int = None  # the change that Undo takes back
    hide: bool = False


class Helper:
    def __init__(self, planner, alarms, goals, tracker, screen, scrolls, kind_of, clock=time.time):
        """scrolls() -> a line about the Shorts limit. kind_of(title) asks Sarvam, and may be None."""
        self.planner, self.alarms, self.goals, self.tracker, self.screen = planner, alarms, goals, tracker, screen
        self.scrolls, self.kind_of, self.clock = scrolls, kind_of, clock

    # --- What is in the timetable ---

    def coming(self):
        """Every open task, the next one first."""
        return [row for row in self.planner.tasks()["tasks"] if row["group"] != "done"]

    def time_of(self, row):
        return when(row["start"], self.clock(), self.planner.hours()) if row["start"] else row["due"]

    def tick(self, row):
        block = next((b for b in self.planner.plan.blocks if b.id == row["block"]), None)
        if block and block.state in (PLANNED, CHECK):
            self.planner.tick_off(block.id)
        else:
            self.planner.finish(row["task"])

    def find(self, words):
        """The open tasks with these words in their name. An exact name counts alone."""
        words = re.sub(r"^(?:the|my) ", "", words.lower()).split()
        rows, name = self.coming(), lambda row: row["title"].lower().split()
        exact = [row for row in rows if name(row) == words]
        return exact[:1] or [row for row in rows if all(any(have.startswith(word) for have in name(row)) for word in words)]

    # --- What I say ---

    def do(self, text):
        """May take a few seconds if it has to ask Sarvam. Never raises."""
        what, about = read(text)
        try:
            if not text.strip():
                return Answer(HELP)
            return getattr(self, "_" + what.split()[0])(about, *what.split()[1:])
        except Refused as why:
            return Answer(str(why))
        except HTTPException as why:
            return Answer(why.detail)
        except Exception:
            logging.exception("robot: %s", what)  # never my words
            return Answer("Something went wrong. Try it in ADA's window.")

    def _changed(self):
        found = self.planner.message() or {"text": "Done.", "undo": None}
        return Answer(found["text"], undo=found["undo"])

    def _help(self, _):
        return Answer(HELP)

    def _hide(self, _):
        return Answer("", hide=True)

    def _open(self, page):
        return Answer("", page=page)

    def _undo(self, _):
        last = (self.planner.message() or {}).get("undo")
        if last is None:
            return Answer("There is nothing to undo.")
        self.planner.undo(last)
        return self._changed()

    def _study(self, _):
        if self.tracker.session:
            return Answer("You are already studying.")
        self.tracker.start(self.clock())
        return Answer("Study session started. Good luck!")

    def _stop(self, _):
        if not self.tracker.session:
            return Answer("No study session is running.")
        self.tracker.stop(self.clock())
        return Answer("Study session stopped.")

    def _next(self, _):
        rows = [row for row in self.coming() if row["start"]][:3]
        return Answer("\n".join(f"{row['title']}, {self.time_of(row)}" for row in rows) or "Nothing is planned.")

    def _time(self, _):
        day = self.screen.day(self.clock())
        if not day["total"]:
            return Answer("No screen time yet today." if day["on"] else "Screen time is off. You can turn it on in Settings.")
        total, span = int(day["total"] // 60), int((day.get("attention_span") or 0) // 60)
        return Answer(f"{total // 60} h {total % 60} min today. Attention span: {span} min.")

    def _scrolls(self, _):
        return Answer(self.scrolls())

    def _goal(self, text, kind):
        self.goals.add(kind, text[:200], datetime.fromtimestamp(self.clock()).date())
        return Answer({"week": "Added to this week's goals.", "month": "Added to this month's goals.", "mind": "I'll keep it in mind."}[kind])

    def _done(self, words):
        found = self.find(words)
        if len(found) != 1:
            return self._which(found, words)
        self.tick(found[0])
        return self._changed()

    def _delete(self, words):
        found = self.find(words)
        if not found:  # "delete duplicates in the csv" is work to do
            return self._add(f"delete {words}")
        if len(found) > 1:
            return self._which(found, words)
        self.planner.delete(found[0]["task"])
        return self._changed()

    @staticmethod
    def _which(found, words):
        if not found:
            return Answer(f"I can't find {words} in your open tasks.")
        return Answer(f"Which one? {', '.join(row['title'] for row in found[:4])}")

    def _alarm(self, text):
        days, often = [], ""
        for words, on, name in DAILY:
            found = re.search(rf"\b(?:{words})\b", text, re.I)
            if found:
                days, often, text = on, name, f"{text[:found.start()]} {text[found.end():]}"
                break
        text, now, hours = re.sub(r"^\s*for\b", "", text, flags=re.I).strip(), self.clock(), self.planner.hours()
        named = re.search(r"[a-z]{3,}", re.sub(r"\b(?:tomorrow|today|subah|raat|kal|baje|at|on|in the|morning|evening|night|noon|midnight|"
                                               r"(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b", "", text, flags=re.I))
        found = guess(text if named else f"wake up {text}", day_of(now, hours), now, hours)
        if not found["start"] or "start" not in found["said"]:
            return Answer("What time should it ring?", again=f"alarm {text} at ".replace("  ", " "))
        label = found["title"] if named else ""
        rings = next_time(found["start"], days, now)
        if "day" in found["said"] and not days and date.fromtimestamp(rings) != date.fromisoformat(found["day"]):
            return Answer(f"I can only set the next {clock_text(rings)}, which is {when(rings, now, hours)}. "
                          "For a later day, add a task and turn on its alarm.")
        self.alarms.save({"time": found["start"], "label": label[:80], "days": days, "sound": 1})
        at = f"{often} at {clock_text(rings)}" if often else when(rings, now, hours)
        return Answer(f"Alarm set: {label + ', ' if label else ''}{at}.")

    def _add(self, text):
        now, hours = self.clock(), self.planner.hours()
        asked = re.search(r"\s(?:at|by)$", text)  # I sent the question back without an answer
        found = guess(text[:asked.start()] if asked else text, day_of(now, hours), now, hours, self.planner.plan.tasks.values(), self._ai)
        if found["needs"] and not (asked and found["kind"] == SESSION):
            due = found["kind"] == DEADLINE
            return Answer(f"{'When is it due' if due else 'What time'}? Finish the line and press Enter.",
                          again=f"{found['title']} {'by' if due else 'at'} ")
        self.planner.add([TaskForm(**{field: found[field] for field in ("kind", "day", "start", "minutes", "due")},
                                   title=found["title"][:120]).task(hours)])
        return self._changed()

    def _ai(self, title):
        try:
            return self.kind_of and self.kind_of(title)
        except Exception as error:  # the line works without it
            logging.warning("The type of a line: %s", sarvam.describe(error))
