"""The timetable's part of the dashboard API."""
import logging
from datetime import date, datetime, time
from typing import Annotated, Literal

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from pydantic import AfterValidator, BaseModel, BeforeValidator, Field

from .. import sarvam
from ..rules import clean_link
from .planner import Refused
from .schedule import MOMENT, Task, at

MOST_AUDIO = 5_000_000  # bytes
_empty = BeforeValidator(lambda value: None if value == "" else value)  # an empty field in the browser


def _this_century(value):
    """Windows can't count with times before 1970, and nobody plans the year 9999."""
    if value is not None and not 2020 <= value.year < 2100:
        raise ValueError("not a year for a plan")
    return value


Day = Annotated[date, AfterValidator(_this_century)]
Moment = Annotated[datetime | None, _empty, AfterValidator(_this_century)]


class TaskForm(BaseModel):
    """A task the way I fill it in: local dates and times, and nothing about what ADA decided."""
    title: str = Field("", max_length=120)
    kind: Literal["moment", "session", "deadline"] = "session"
    day: Day
    start: Annotated[time | None, _empty] = None
    minutes: Annotated[int | None, _empty] = Field(None, ge=0, le=6000)
    due: Moment = None
    priority: Literal["high", "medium", "low"] = "medium"
    link: str = Field("", max_length=2000)
    notes: str = Field("", max_length=2000)
    not_before: Moment = None
    repeat: Literal["never", "daily", "weekdays", "weekly"] = "never"
    alarm: bool = False

    def task(self, hours):
        link = clean_link(self.link)
        if self.link.strip() and not link:
            raise Refused("That link doesn't look right.")
        moment = self.kind == MOMENT
        return Task(
            title=" ".join(self.title.split()), kind=self.kind, day=self.day.isoformat(),
            minutes=0 if moment else self.minutes or 0,
            start=at(self.day, self.start.strftime("%H:%M"), hours) if self.start and self.kind != "deadline" else None,
            due=self.due.replace(tzinfo=None).timestamp() if self.due and not moment else None,
            priority=self.priority, link=link, notes=self.notes.strip(),
            not_before=self.not_before.replace(tzinfo=None).timestamp() if self.not_before and not moment else None,
            repeat=self.repeat, alarm=self.alarm)


class NewTasks(BaseModel):
    tasks: list[TaskForm] = Field(min_length=1, max_length=30)


class Place(BaseModel):
    day: Day
    up: bool | None = None
    before: str | None = None


class Tick(BaseModel):
    done: bool


class Answer(BaseModel):
    answer: Literal["yes", "more", "no"]


class Decision(BaseModel):
    choice: Literal["now", "smaller", "drop"]


class Words(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class Undo(BaseModel):
    id: int


def add_routes(app, planner, understand, transcribe):
    """understand(text) -> filled-in forms. transcribe(audio, its type) -> text. Both ask Sarvam."""
    def ask(what, job, *args):
        if not sarvam.read_key():
            raise Refused(f"{what} needs a Sarvam key. Add one in Settings.")
        try:
            return job(*args)
        except Exception as error:
            logging.warning("%s: %s", what, sarvam.describe(error))
            raise Refused(sarvam.refusal(error)) from None

    @app.exception_handler(Refused)
    async def refused(request: Request, why: Refused):
        return JSONResponse({"detail": str(why)}, status_code=422)

    @app.get("/api/plan")
    def look(day: Day | None = None):
        return planner.look(day)

    @app.get("/api/tasks")
    def tasks():
        return planner.tasks()

    @app.get("/api/week")
    def week(day: Day | None = None):
        return planner.week(day)

    @app.post("/api/tasks")
    def add(new: NewTasks):
        return {"ids": planner.add([form.task(planner.hours()) for form in new.tasks])}

    @app.post("/api/understand")
    def read(words: Words):
        """Nothing is saved here: I check the tasks first."""
        return {"tasks": ask("Planning from text", understand, words.text)}

    @app.post("/api/hear")
    async def hear(request: Request):
        """A recording of at most 30 seconds becomes text for the box. It is never saved."""
        kind, audio = request.headers.get("content-type", ""), bytearray()
        if not kind.startswith("audio/"):
            raise Refused("That isn't a recording.")
        async for part in request.stream():
            audio += part
            if len(audio) > MOST_AUDIO:
                raise Refused("That recording is too long.")
        if not audio:
            raise Refused("I heard nothing. Try again.")
        return {"text": await run_in_threadpool(ask, "Speaking your plan", transcribe, bytes(audio), kind)}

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

    @app.post("/api/tasks/{task_id}/reopen")
    def reopen(task_id: str):
        planner.reopen(task_id)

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
