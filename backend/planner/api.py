"""The timetable's part of the dashboard API."""
from datetime import date, datetime, time
from typing import Annotated, Literal

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, BeforeValidator, Field

from ..rules import clean_link
from .planner import Refused
from .schedule import MOMENT, Task, at

_empty = BeforeValidator(lambda value: None if value == "" else value)  # an empty field in the browser


class TaskForm(BaseModel):
    """A task the way I fill it in: local dates and times, and nothing about what ADA decided."""
    title: str = Field("", max_length=120)
    kind: Literal["moment", "session", "deadline"] = "session"
    day: date
    start: Annotated[time | None, _empty] = None
    minutes: Annotated[int | None, _empty] = Field(None, ge=0, le=6000)
    due: Annotated[datetime | None, _empty] = None
    priority: Literal["high", "medium", "low"] = "medium"
    link: str = Field("", max_length=2000)
    notes: str = Field("", max_length=2000)
    not_before: Annotated[datetime | None, _empty] = None
    repeat: Literal["never", "daily", "weekdays"] = "never"

    def task(self, hours):
        link = clean_link(self.link)
        if self.link.strip() and not link:
            raise Refused("That link doesn't look right.")
        moment = self.kind == MOMENT
        return Task(
            title=" ".join(self.title.split()), kind=self.kind, day=self.day.isoformat(),
            minutes=0 if moment else self.minutes or 0,
            start=at(self.day, self.start.strftime("%H:%M"), hours) if self.start and self.kind != "deadline" else None,
            due=self.due.replace(tzinfo=None).timestamp() if self.due and self.kind == "deadline" else None,
            priority=self.priority, link=link, notes=self.notes.strip(),
            not_before=self.not_before.replace(tzinfo=None).timestamp() if self.not_before and not moment else None,
            repeat=self.repeat)


class NewTasks(BaseModel):
    tasks: list[TaskForm] = Field(min_length=1, max_length=30)


class Place(BaseModel):
    day: date
    up: bool | None = None
    before: str | None = None


class Tick(BaseModel):
    done: bool


class Answer(BaseModel):
    answer: Literal["yes", "more", "no"]


class Decision(BaseModel):
    choice: Literal["now", "smaller", "drop"]


class Undo(BaseModel):
    id: int


def add_routes(app, planner):
    @app.exception_handler(Refused)
    async def refused(request: Request, why: Refused):
        return JSONResponse({"detail": str(why)}, status_code=422)

    @app.get("/api/plan")
    def look(day: date | None = None):
        return planner.look(day)

    @app.post("/api/tasks")
    def add(new: NewTasks):
        return {"ids": planner.add([form.task(planner.hours()) for form in new.tasks])}

    @app.put("/api/tasks/{task_id}")
    def edit(task_id: str, form: TaskForm):
        planner.edit(task_id, form.task(planner.hours()))

    @app.delete("/api/tasks/{task_id}")
    def drop(task_id: str, coming: bool = False):
        planner.drop(task_id, coming)

    @app.post("/api/tasks/{task_id}/restore")
    def restore(task_id: str):
        planner.restore(task_id)

    @app.post("/api/tasks/{task_id}/finish")
    def finish(task_id: str):
        planner.finish(task_id)

    @app.post("/api/tasks/{task_id}/place")
    def place(task_id: str, to: Place):
        planner.reorder(task_id, to.day, to.up, to.before)

    @app.post("/api/tasks/{task_id}/decide")
    def decide(task_id: str, decision: Decision):
        planner.decide(task_id, decision.choice)

    @app.post("/api/blocks/{block_id}/done")
    def tick(block_id: str, tick: Tick):
        planner.tick_off(block_id, tick.done)

    @app.post("/api/blocks/{block_id}/answer")
    def answer(block_id: str, answer: Answer):
        planner.answer(block_id, answer.answer)

    @app.post("/api/undo")
    def undo(change: Undo):
        planner.undo(change.id)
