"""The demo: a made-up day in a folder of its own, the same each time. It can't reach my real data, key, sign-in or start entry.

ada.py calls keep_apart() before anything else is imported, because the other files read these names when they load."""
import ctypes
import os
import time
from datetime import datetime
from pathlib import Path

PORT, REAL_PORT = "8766", 8765


def folder():
    return Path(os.environ["LOCALAPPDATA"], "ADA demo")


def keep_apart():
    """Whatever was set before doesn't count, so nobody can point the demo at another folder."""
    os.environ.update(ADA_DATA_DIR=str(folder()), ADA_PORT=PORT)


def begin():
    """The same start as always. False: it can't begin, and I know why."""
    if not ready():
        return False
    if not empty():
        tell("The last demo hasn't let go of its files yet. Wait a few seconds, then start it again.")
        return False
    from .store import Store
    store = Store(folder())
    try:
        make_day(store, time.time())
    finally:
        store.db.close()
    return True


def ready():
    """My own ADA would lock the same feed and speak too, so I have to quit it. An older demo makes room by itself."""
    from . import running, window
    if "scrolls_left" in (running.ask(REAL_PORT) or {}):
        tell("Your own ADA is running. Right-click her icon next to the clock, choose Quit, and start the demo again.\n\nYour data stays as it is.")
        return False
    if (running.ask(PORT) or {}).get("demo"):
        pid = running.listener(PORT)
        if pid and running.program_name(pid) in ("ada.exe", "python.exe", "pythonw.exe"):
            running.stop(pid)
    url = f"http://127.0.0.1:{PORT}/"
    for _ in range(30):
        if not window.find(url):
            break
        window.close(url)
        time.sleep(0.1)
    return True


def empty():
    """Everything of the last demo goes, but not where its window was and that it may use the microphone."""
    from .removal import OURS, clear
    return clear(folder(), [name for name in OURS if not name.startswith("window")])


def make_day(store, now):
    from .goals import Goals
    from .planner.planner import Planner
    from .planner.schedule import DEADLINE, DONE, SESSION, Block, Hours, Plan, Task, day_of
    from .server import Settings
    end, now = now + 240, now - now % 60  # "Did you finish?" comes four minutes after the start, to the second
    at = lambda minutes: now + minutes * 60
    # The free time begins about three hours ago and lasts nearly a whole day, so the demo works at midnight too.
    first = datetime.fromtimestamp(at(-180)).hour
    free = f"{first:02}:00", f"{(first - 1) % 24:02}:55"
    store.set("settings", Settings(name="Yash", language="hinglish", weekday=free, weekend=free, gap=5, updates=False, theme="dark").model_dump())
    hours = Hours(free, free, 5)
    today = day_of(now, hours).isoformat()
    task = lambda title, kind=SESSION, **more: Task(title, kind, today, **more)
    notes = task("Linear algebra notes", minutes=50, state=DONE, finished=at(-100))
    missed = task("Micrograd", minutes=45, priority="high")
    planner = Planner(store, clock=lambda: now)
    planner.plan = Plan().with_task(notes, missed).with_block(
        Block(notes.id, at(-150), at(-100), state=DONE), Block(missed.id, at(-41), end, reminded=True))
    planner.add([task("OS revision", minutes=40), task("Lab report", DEADLINE, minutes=60, due=at(26 * 60)), task("Gym", minutes=60, start=at(180))])
    store.set("plan_message", None)
    goals = Goals(store, clock=lambda: now)
    for kind, text in (("week", "Finish 40 DSA problems"), ("month", "Submit the hackathon project"), ("mind", "The lab file is with Rohan")):
        goals.add(kind, text, datetime.fromtimestamp(now).date())
    store.set("goals_said", datetime.fromtimestamp(now).date().isoformat())  # or their card would come up in between


def tell(text):
    ctypes.windll.user32.MessageBoxW(None, text, "ADA demo", 0x10040)  # in front
