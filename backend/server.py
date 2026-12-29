"""The dashboard and its API. Only this laptop can reach it, and only ADA's own page can use the API."""
import base64
import io
import math
import logging
import mimetypes
import os
import sqlite3
import sys
import time
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from PIL import Image
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError, model_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import alarms as alarm_clock
from . import friends as my_friends
from . import goals as my_goals
from . import guard as my_guard
from . import __version__, backup, credentials, lines, pet, pet_art, rules, sarvam, startup, themes, updates, voices
from . import sync as laptops
from .focus.screen import Screen
from .focus.tracker import Tracker
from .health import report
from .pet_moves import LEVELS, MOVES, Motion, steady
from .planner.api import Day, add_routes
from .planner.planner import Planner
from .planner.schedule import Hours
from .running import VERSION
from .store import data_dir
from .sarvam import dictate, document, planner_llm
from .timing import DEMO, LOCK_SECONDS
from .videos import ASIDE, is_aside, label_of

PORT = int(os.environ.get("ADA_PORT") or 8765)  # another port lets a second ADA run for testing
DASHBOARD = Path(__file__).parent / "dashboard"
FILES = ("style.css", "app.js", "plan.js", "tasks.js", "goals.js", "alarms.js", "screen.js", "bot.js", "voice.js", "sync.js", "sync.sql", "friends.js", "friends.sql", "logo.svg")
Clock = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class Task(BaseModel):
    title: str = Field(max_length=120)
    link: str = Field("", max_length=2000)


class Settings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)  # an error may end up in the log, and my name mustn't
    name: str = Field("", max_length=40)
    language: Literal[tuple(lines.LANGUAGES)] = lines.ENGLISH
    voice: bool = True
    speaker: voices.Speaker = ""  # "": ADA's normal voice for the language. See voices.py
    gender: Literal["woman", "man"] = "woman"  # of her normal voice, and how a recorded one speaks of itself
    pace: float = Field(1.0, ge=0.7, le=1.5)
    emotion: Literal[tuple(voices.EMOTIONS)] = "natural"
    # My free hours, from and to. A "to" before the "from" is the next morning.
    weekday: tuple[Clock, Clock] = Hours().weekday
    weekend: tuple[Clock, Clock] = Hours().weekend
    gap: int = Field(Hours().gap, ge=0, le=120)  # minutes between two blocks
    scrolls: int = Field(rules.LIMIT, ge=1, le=20)  # Shorts before the feed locks
    lock_minutes: int = Field(60, ge=5, le=240)
    screen_time: bool = True
    updates: bool = True  # ask GitHub once a day
    calls: int = Field(200, ge=0, le=5000)  # the most Sarvam calls for one day
    theme: Literal[themes.THEMES] = "classic"
    accent: Literal[tuple(themes.ACCENTS)] = "green"


OwnColour = Annotated[str, Field(pattern="^#[0-9a-f]{6}$")]


OLD_SIZES = {"small": 75, "normal": 100, "large": 150}  # before the size was a number


class Robot(BaseModel):
    """The Bot page. The robot's place is kept apart, because it changes whenever I drag it."""
    model_config = ConfigDict(hide_input_in_errors=True)
    show: bool = True
    name: str = Field("ADA", max_length=20)
    body: Literal[tuple(pet_art.BODIES)] | OwnColour = "steel"
    trim: Literal[("same", *pet_art.BODIES)] | OwnColour = "same"
    pattern: Literal[tuple(pet_art.PATTERNS)] = "plain"
    glow: Literal[tuple(pet_art.GLOWS)] = "emerald"
    eyes: Literal[pet_art.EYES] = "square"
    hat: Literal[tuple(pet_art.HATS)] = "arrow"
    extra: Literal[pet_art.EXTRAS] = "none"
    size: Annotated[int, BeforeValidator(lambda size: OLD_SIZES.get(size, size) if isinstance(size, str) else size),
                    Field(ge=pet_art.SMALLEST, le=pet_art.LARGEST)] = 100  # percent
    moves: Literal[tuple(LEVELS)] = "normal"  # how lively it is


    @model_validator(mode="before")
    @classmethod
    def without_a_costume(cls, saved):
        """1.1.0 had costumes. A robot that wore one is the classic one again. Its name, size and moves stay."""
        if isinstance(saved, dict) and saved.get("mask", "none") != "none":
            return {part: value for part, value in saved.items() if part not in ("mask", *pet_art.Design._fields)}
        return saved


class Key(BaseModel):
    key: str


class Startup(BaseModel):
    on: bool


class Correction(BaseModel):
    study: bool


class Session(BaseModel):
    on: bool


def _load(kind, saved):
    """A choice that this ADA doesn't know becomes the normal one, for example one from another version. The others stay."""
    saved = saved if isinstance(saved, dict) else {}
    try:
        found = kind(**saved)
    except ValidationError as error:
        wrong = {one["loc"][0] for one in error.errors()}
        found = kind(**{name: value for name, value in saved.items() if name not in wrong})
    return found.model_dump()


def get_settings(store):
    return _load(Settings, store.get("settings", {}))


def get_robot(store):
    return _load(Robot, store.get("robot", {}))


# What the Bot page can show: the signals for pet.react
MOODS = {
    "watching": {}, "typing": {"typing": True}, "focused": {"typing": True, "focused": True}, "stopped": {"stopped": True}, "music": {"music": True},
    "typing_music": {"typing": True, "music": True}, "reading": {"doing": "reading"}, "lesson": {"doing": "lesson"}, "film": {"doing": "film"},
    "film_late": {"doing": "film", "risk": True}, "game": {"doing": "game"}, "game_late": {"doing": "game", "risk": True}, "late": {"risk": True},
    "suspicious": {"doing": "shorts"}, "scrolling": {"doing": "shorts", "scrolled": True}, "switching": {"dizzy": True}, "yawning": {"idle": pet.YAWN_AFTER},
    "asleep": {"idle": 300}, "back": {"back": True}, "happy": {"done": "task"}, "flag": {"done": "high"}, "proud": {"proud": True},
    "plug": {"power": "plug"}, "low": {"power": "low"}, "night": {"night": True}, "dangling": {"held": True}, "speaking": {"line": "Hi"},
    "thinking": {"working": True}, "stroked": {}}
LONG = {"watching": 5, "film": 6, "reading": 7, "lesson": 8, "film_late": 5, "game_late": 5, "late": 5, "scrolling": 5, "yawning": 4, "typing": 5}
FRAME = 0.1  # seconds


def film(robot, mood, k=8, way=None):
    """The pictures of one mood or move, for the Bot page to show one after the other, every FRAME seconds. way: which variation."""
    design, motion, found = pet_art.Design(*(robot[part] for part in pet_art.Design._fields)), Motion(), []
    act, scrolling = pet.react(**MOODS.get(mood, {})), mood == "scrolling"
    seconds = MOVES[mood][0] + 0.5 if mood in MOVES else LONG.get(mood, 3)
    early = 0 if mood in MOVES or mood in ("back", "happy", "flag", "yawning", "stopped", "proud", "plug", "low", "night") else 8  # these begin here, and the others go on already
    for n in range(-early, round(seconds / FRAME)):
        now = 100 + n * FRAME
        if n == 0 and mood in MOVES:
            motion.play(mood, now)
        around = (math.sin(n / 8), math.sin(n / 5) / 2) if mood in ("watching", "suspicious") else (0, 0)
        left = max(0, 4 - max(0, n) // 10) if scrolling else 3
        motion.plan(now, act, around, still=True, purring=mood == "stroked", taps=5 * act.does.startswith("typ"), hold=math.sin(n / 4) * 6 if act.does == pet.HELD else None,
                    worry=pet.worry(left, 4) if scrolling or mood == "suspicious" else 0)
        if way is not None and motion.vary:
            motion.way, motion.vary = way, math.inf
        figure = motion.figure(now)
        if n >= 0:
            found.append(web_picture(pet_art.draw(design, pet.battery(left, 4), steady(figure, k), k), round(motion.up * pet_art.GRID * k)))
    return found


def web_picture(image, up=0):
    """up: how many pixels it jumps."""
    if up:
        image = image.transform(image.size, Image.AFFINE, (1, 0, 0, 0, 1, up))
    file = io.BytesIO()
    image.save(file, "PNG")
    return "data:image/png;base64," + base64.b64encode(file.getvalue()).decode()


def lock_seconds(settings):
    return LOCK_SECONDS if DEMO else settings["lock_minutes"] * 60


def create_app(store, tracker=None, on_change=lambda: None, planner=None, understand=planner_llm.understand,
               transcribe=dictate.write, on_forget=lambda: None, alarms=None, screen=None, goals=None,
               kind_of=planner_llm.kind_of, wanted=lambda: "", guard=None, new_version=None, talk=lambda: None, read_timetable=document.read_timetable, health=lambda: [], errors=lambda: [], own=None, preview=lambda language, speaker: "", sync=None, friends=None):
    """on_change is called after I save my settings, and on_forget after I delete my data.
    wanted() -> the page that I asked the robot to open, once. talk() turns on the microphone. health() and errors(): see health.py.
    own and preview: see voices.py."""
    tracker = tracker or Tracker(store)
    planner = planner or Planner(store, tracker, on_task=on_change)
    alarms = alarms or alarm_clock.Alarms(store)
    screen = screen or Screen(store)
    guard = guard or my_guard.Guard(store, planner)
    new_version = new_version or updates.Updates(store, store.folder)
    own = own or voices.OwnVoice(store)
    goals = goals or my_goals.Goals(store)
    sync = sync or laptops.Sync(store, planner, goals, on_change, lambda settings: Settings(**settings))
    friends = friends or my_friends.Friends(store, sync, tracker, planner)
    # Read once, so a running ADA never shows the page of a newer one that it doesn't understand.
    files = {name: (DASHBOARD / name).read_bytes() for name in ("index.html", "simple.css", *FILES)}
    page = lambda name: Response(files[name], media_type=mimetypes.guess_type(name)[0])
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def only_ada(request: Request, call_next):
        # Another website can't send this header: the browser asks us for permission first, and we never give it.
        if request.url.path.startswith("/api/") and "x-ada-client" not in request.headers:
            return JSONResponse({"detail": "Missing X-ADA-Client header"}, status_code=403)
        reply = await call_next(request)
        reply.headers["X-Frame-Options"] = "DENY"  # or a page could trick me into clicking on ADA inside it
        # The page may be kept but is always checked. My tasks and history never are: "Delete my data" has to be true.
        reply.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
        return reply

    @app.exception_handler(RequestValidationError)
    async def refuse(request, error):
        # FastAPI's own message repeats what was sent, which could be the key.
        return JSONResponse({"detail": "That doesn't look right."}, status_code=422)

    @app.exception_handler(sqlite3.OperationalError)
    async def not_saved(request, error):
        logging.error("not saved: %s", error)
        return JSONResponse({"detail": "Your disk is full, so ADA couldn't save that. Free some space and try again." if "full" in str(error)
                             else "ADA couldn't save that. Please try again."}, status_code=507)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.get("/")
    def dashboard():
        return page("index.html")

    @app.get("/theme.css")
    def theme():
        name = themes.name_of(get_settings(store))
        return Response(themes.css(name).encode() + (b"" if name.startswith("classic") else files["simple.css"]), media_type="text/css")

    @app.get("/{name}")
    def dashboard_file(name: str):
        if name not in FILES:
            raise HTTPException(404)
        return page(name)

    @app.get("/api/status")
    def status():
        now = int(time.time() * 1000)
        state, settings, task = store.get("shorts"), get_settings(store), store.get("task", {}).get("title", "")
        return {
            "version": VERSION,
            "release": __version__,
            "scrolls_left": rules.scrolls_left(state, now, settings["scrolls"]),
            "scroll_limit": settings["scrolls"],
            "locked_until": rules.fresh(state, now)["locked_until"],
            "task": store.get("task", {"title": "", "link": ""}),
            "next": planner.coming(),
            "settings": settings,
            "theme": themes.name_of(settings),
            "robot": get_robot(store),
            "page": wanted(),
            "new": store.get("settings") is None,  # the first run
            "startup": startup.is_on(),
            "demo": DEMO,
            "lock_minutes": lock_seconds(settings) // 60,
            "alarm": alarms.next(),
            "ringing": alarms.ringing(),
            "has_key": bool(sarvam.read_key()),
            "trouble": sarvam.last["trouble"],
            "calls": sarvam.meter.count(),
            "update": new_version.available(),
            "videos": [{"id": v["id"], "title": v["title"], "label": ASIDE if is_aside(store, v, task) else label_of(v)} for v in store.recent_videos()],
        }

    @app.put("/api/task")
    def set_task(task: Task):
        link = rules.clean_link(task.link)
        if task.link.strip() and not link:
            raise HTTPException(422, "That link doesn't look right.")
        planner.set_task(task.title.strip(), link)
        return {"link": link}

    @app.put("/api/settings")
    def set_settings(settings: Settings):
        settings.name = settings.name.strip()
        store.set("settings", settings.model_dump())
        planner.replan()
        on_change()

    @app.put("/api/robot")
    def set_robot(robot: Robot):
        robot.name = " ".join(robot.name.split())
        store.set("robot", robot.model_dump())
        on_change()

    @app.post("/api/robot/film")
    def film_of(robot: Robot, mood: Literal[(*MOODS, *MOVES)]):
        """This design in motion, before or after I choose it. Nothing is saved."""
        return film(robot.model_dump(), mood)

    @app.delete("/api/robot/place")
    def robot_home():
        store.set("pet", None)
        on_change()

    @app.put("/api/key")
    def set_key(body: Key):
        key = sarvam.clean_key(body.key)
        if not 10 <= len(key) <= 500 or any(c.isspace() for c in key):
            raise HTTPException(422, "That doesn't look like a key.")
        credentials.write(key)
        sarvam.last["trouble"] = ""
        on_change()

    @app.put("/api/startup")
    def start_with_windows(choice: Startup):
        startup.turn(choice.on)

    @app.post("/api/forget")
    def forget():
        """Delete my data: timetable, history, voice files, log, settings, key, and starting with Windows.

        Recorded voices go first, because deleting them at Sarvam needs the key. Says so if Sarvam may still have one."""
        left = ""
        try:
            own.delete_all()
        except voices.Refused:
            left = "Everything on this laptop is deleted. But Sarvam didn't answer, so a recorded voice may still be there. You can delete it in your Sarvam account."
        sync.turn_off()  # first, or the other laptops would delete their tasks too
        tracker.stop(time.time())
        with planner.lock, alarms.lock, goals.lock:  # or one of them could write something back in between
            store.forget()
            planner.forget()
            alarms.forget()
        friends.forget()
        credentials.delete()
        sarvam.last["trouble"] = ""
        startup.turn(False)
        new_version.forget()
        on_forget()
        return {"left": left}

    @app.get("/api/backup")
    def save_backup():
        return backup.make(store)

    @app.post("/api/backup")
    def restore_backup(data: Annotated[dict, Body()]):
        def check():
            Settings(**voices.without_old_style(store.get("settings", {}))), Robot(**store.get("robot", {})), planner.reload(), planner.look(), planner.tasks(), tracker.today(time.time()), screen.day(time.time(), None), guard.look()
        tracker.stop(time.time())
        with sync.start_over(), planner.lock, alarms.lock:
            alarms.forget()
            backup.restore(store, data, check)
        store.close_open_sessions()
        on_change()

    @app.get("/api/update")
    def update():
        return {"text": new_version.look()}

    @app.post("/api/update/{what}")
    def get_update(what: Literal["download", "open"]):
        try:
            new_version.download() if what == "download" else new_version.open()
        except (updates.Unsafe, OSError):
            raise HTTPException(422, "ADA couldn't get a safe copy, so she deleted it. You can use the release page instead.")

    @app.get("/api/health")
    def how_it_is():
        return health()

    @app.get("/api/report")
    def problem_report():
        return {"text": report(get_settings(store), health(), errors(), not getattr(sys, "frozen", False), DEMO)}

    @app.post("/api/folder")
    def open_folder():
        """Where ADA keeps its data and its log."""
        os.startfile(data_dir())

    @app.put("/api/videos/{video_id}")
    def correct_video(video_id: str, correction: Correction):
        store.correct_video(video_id, correction.study)

    @app.get("/api/today")
    def today():
        return tracker.today(time.time())

    @app.post("/api/session")
    def session(session: Session):
        (tracker.start if session.on else tracker.stop)(time.time())

    @app.post("/api/talk")
    def talk_to_ada():
        """I pressed the button in the sidebar. The answer is on ADA's own card."""
        talk()

    @app.get("/api/screen")
    def screen_time(day: Day | None = None):
        return screen.day(time.time(), day)

    alarm_clock.add_routes(app, alarms)
    my_guard.add_routes(app, guard)
    my_goals.add_routes(app, goals)
    laptops.add_routes(app, sync)
    my_friends.add_routes(app, friends)
    voices.add_routes(app, own, preview)
    add_routes(app, planner, understand, transcribe, kind_of, read_timetable)
    return app
