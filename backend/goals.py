"""Goals for the week and the month, and things to keep in mind. What stays open comes along."""
import threading
import time
import uuid
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import AfterValidator, BaseModel, Field

from . import lines
from .planner.api import Day

MOST = 500
NEW_DAY = 5  # o'clock. Before that it's still last night


def _period(kind, day):
    """The week or month of this day, as text that sorts in order of time."""
    if kind == "week":
        return (day - timedelta(days=day.weekday())).isoformat()
    return day.isoformat()[:7] if kind == "month" else day.isoformat()


class Goals:
    """Each goal: {id, kind, text, day, done}. day: when it was meant for. done: the day I did it, or ""."""

    def __init__(self, store, clock=time.time):
        self.store, self.clock = store, clock
        self.lock = threading.RLock()  # the page and the reminder both come here

    def _today(self):
        return datetime.fromtimestamp(self.clock()).date()

    def _shown(self, goal, day):
        if goal["kind"] == "mind":
            return goal["done"] in ("", day.isoformat())
        first, last = goal["day"], goal["done"] or max(goal["day"], self._today().isoformat())
        return _period(goal["kind"], date.fromisoformat(first)) <= _period(goal["kind"], day) \
            <= _period(goal["kind"], date.fromisoformat(last))

    def look(self, day=None):
        """My three lists as they are in the week and month of this day."""
        day = day or self._today()
        lists = {kind: [] for kind in ("week", "month", "mind")}
        for goal in self.store.get("goals", []):
            if self._shown(goal, day):
                kind = goal["kind"]
                late = kind != "mind" and _period(kind, date.fromisoformat(goal["day"])) < _period(kind, day)
                lists[kind].append({"id": goal["id"], "text": goal["text"], "done": bool(goal["done"]),
                                    "since": goal["day"] if late else ""})
        return lists

    def add(self, kind, text, day):
        with self.lock:
            goals = self.store.get("goals", [])
            if len(goals) >= MOST:
                raise HTTPException(422, f"You have {MOST} lines. Delete some first.")
            goal = {"id": uuid.uuid4().hex[:12], "kind": kind, "text": text, "day": day.isoformat(), "done": ""}
            self.store.set("goals", [*goals, goal])
            return goal["id"]

    def change(self, goal_id, text=None, done=None):
        with self.lock:
            goal = self._find(goal_id)
            new = {**goal, "text": text or goal["text"]}
            if done is not None:
                new["done"] = self._today().isoformat() if done else ""
            self.store.set("goals", [new if g["id"] == goal_id else g for g in self.store.get("goals", [])])

    def remove(self, goal_id):
        with self.lock:
            self._find(goal_id)
            self.store.set("goals", [g for g in self.store.get("goals", []) if g["id"] != goal_id])

    def _find(self, goal_id):
        for goal in self.store.get("goals", []):
            if goal["id"] == goal_id:
                return goal
        raise HTTPException(404, "That line is gone.")

    def reminder(self, language=lines.ENGLISH):
        """What is still open, once a day, or None."""
        with self.lock:
            now = datetime.fromtimestamp(self.clock())
            today = now.date().isoformat()
            if now.hour < NEW_DAY or self.store.get("goals_said") == today:
                return None
            said = []
            for kind, found in self.look().items():
                texts = [g["text"] if len(g["text"]) <= 60 else g["text"][:57] + "..." for g in found if not g["done"]]
                if texts:
                    more = " " + lines.say(language, "goals.more", count=len(texts) - 2) if len(texts) > 2 else ""
                    said.append(f"{lines.say(language, f'goals.{kind}')}: {', '.join(texts[:2])}{more}")
            if not said:
                return None
            self.store.set("goals_said", today)
            return "\n".join(said)


# --- The page's part ---

Text = Annotated[str, Field(max_length=200), AfterValidator(lambda text: " ".join(text.split())), Field(min_length=1)]


class NewGoal(BaseModel):
    kind: Literal["week", "month", "mind"]
    text: Text
    day: Day


class Change(BaseModel):
    text: Text | None = None
    done: bool | None = None


def add_routes(app, goals):
    @app.get("/api/goals")
    def look(day: Day | None = None):
        return goals.look(day)

    @app.post("/api/goals")
    def add(new: NewGoal):
        return {"id": goals.add(new.kind, new.text, new.day)}

    @app.put("/api/goals/{goal_id}")
    def change(goal_id: str, new: Change):
        goals.change(goal_id, new.text, new.done)

    @app.delete("/api/goals/{goal_id}")
    def remove(goal_id: str):
        goals.remove(goal_id)
