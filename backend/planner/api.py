"""The timetable's part of the dashboard API."""
import io
import logging
import re
from datetime import date, datetime, time
from typing import Annotated, Literal

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from pydantic import AfterValidator, BaseModel, BeforeValidator, Field

from .. import sarvam
from ..rules import clean_link
from .guess import guess
from .planner import Refused
from .schedule import MOMENT, Task, at

MOST_AUDIO = 5_000_000  # bytes
MOST_FILE = 15_000_000
MOST_PAGES = 3           # Sarvam wants money for each page
LONGEST_SIDE = 3000      # pixels. Enough to read a timetable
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
    then: bool = False  # it comes after the task before it in the list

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
    tasks: list[TaskForm] = Field(min_length=1, max_length=60)  # as many as a week of classes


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
    day: Day | None = None  # the later day I'm looking at. Words without a day are about it


class Line(BaseModel):
    """A new line of the sheet while I type it. Empty: I haven't chosen that myself."""
    title: str = Field(max_length=120)
    day: Day
    kind: Annotated[Literal["moment", "session", "deadline"] | None, _empty] = None
    start: Annotated[time | None, _empty] = None
    minutes: Annotated[int | None, _empty] = Field(None, ge=0, le=6000)
    due: bool = False
    ask: bool = False  # Sarvam too, if ADA doesn't know the words


class Undo(BaseModel):
    id: int


async def _receive(request, most, too_big):
    """What the page sends, in memory only."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > most:
            raise Refused(too_big)
    return bytes(data)


def for_sarvam(file):
    """(the photo or PDF, its type), ready to send. A photo is drawn again, so its place and time don't go along."""
    if file.startswith(b"%PDF"):
        # ponytail: a PDF can hide its pages in a compressed part. Then only the price on the screen warns me
        if len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", file)) > MOST_PAGES:
            raise Refused(f"That PDF has more than {MOST_PAGES} pages. Choose one with only the timetable.")
        return file, "application/pdf"
    from PIL import Image, ImageOps  # here, because the website uses this file too and has no Pillow
    try:
        photo = ImageOps.exif_transpose(Image.open(io.BytesIO(file), formats=("JPEG", "PNG", "WEBP"))).convert("RGB")
        photo.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
        out = io.BytesIO()
        photo.save(out, "JPEG", quality=90)
    except Exception:  # Pillow has many kinds of errors for a broken file
        raise Refused("ADA can't open that. Choose a JPG, PNG or PDF.") from None
    return out.getvalue(), "image/jpeg"


def add_routes(app, planner, understand, transcribe, kind_of, read_timetable):
    """understand(text, day=...) -> filled-in forms. transcribe(audio, its type) -> text. kind_of(title) -> its type and usual time.
    read_timetable(file, its type) -> forms. All of them ask Sarvam."""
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
        return {"ids": planner.add([form.task(planner.hours()) for form in new.tasks], [n for n, form in enumerate(new.tasks) if n and form.then])}

    @app.post("/api/guess")
    def guess_line(line: Line):
        """The type and time of a new line. Nothing is saved."""
        def ai(title):
            try:
                return kind_of(title)
            except Exception as error:  # the line works without it
                logging.warning("The type of a line: %s", sarvam.describe(error))
        key = bool(sarvam.read_key())
        found = guess(line.title, line.day, planner.clock(), planner.hours(), planner.plan.tasks.values(), ai if line.ask and key else None,
                      {"kind": line.kind, "start": line.start and f"{line.start:%H:%M}", "minutes": line.minutes, "due": line.due})
        return {**found, "sure": found["sure"] or not key}

    @app.post("/api/understand")
    def read(words: Words):
        """Nothing is saved here: I check the tasks first."""
        found = ask("Planning from text", lambda: understand(words.text, day=words.day))
        return {"tasks": found, "by": sarvam.who(found)}

    @app.post("/api/hear")
    async def hear(request: Request):
        """A recording of at most 30 seconds becomes text for the box. It is never saved."""
        kind = request.headers.get("content-type", "")
        if not kind.startswith("audio/"):
            raise Refused("That isn't a recording.")
        audio = await _receive(request, MOST_AUDIO, "That recording is too long.")
        if not audio:
            raise Refused("I heard nothing. Try again.")
        return {"text": await run_in_threadpool(ask, "Speaking your plan", transcribe, audio, kind)}

    @app.post("/api/timetable")
    async def timetable(request: Request):
        """A photo or PDF of my classes becomes forms. Neither the file nor the classes are saved here."""
        file = await _receive(request, MOST_FILE, "That file is too big. Choose one under 15 MB.")
        ready = await run_in_threadpool(for_sarvam, file)
        return {"tasks": await run_in_threadpool(ask, "Reading a timetable", read_timetable, *ready)}

    @app.put("/api/tasks/{task_id}")
    def edit(task_id: str, form: TaskForm):
        planner.edit(task_id, form.task(planner.hours()))

    @app.delete("/api/tasks/{task_id}")
    def delete(task_id: str, coming: bool = False):
        planner.delete(task_id, coming)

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
