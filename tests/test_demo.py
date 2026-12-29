"""The demo is the same every time, at any hour, and can never touch my real data."""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from backend import credentials, demo, running, startup
from backend.planner.planner import Planner
from backend.planner.schedule import MISSED, PLANNED, SESSION, Task, day_of
from backend.server import get_settings
from backend.store import Store

ROOT = Path(__file__).parents[1]
minute = 60


@pytest.fixture(autouse=True)
def short_waits(monkeypatch):
    """What ADA_DEMO=1 does to these two when ADA starts. See timing.py."""
    monkeypatch.setattr("backend.planner.schedule.STEP", 60)
    monkeypatch.setattr("backend.planner.planner.ANSWER_SECONDS", 30)


def look(store, now):
    """The day as anyone sees it: titles, states, and minutes from now."""
    planner = Planner(store, clock=lambda: now)
    return sorted((round((b.start - now) / minute), round((b.end - now) / minute), planner.plan.tasks[b.task].title, b.state) for b in planner.plan.blocks)


@pytest.mark.parametrize("clock", ["00:00", "02:10", "08:00", "12:30", "17:59", "19:55", "23:30", "23:59"])
def test_the_day_is_the_same_at_any_hour(tmp_path, clock):
    now = datetime.fromisoformat(f"2026-12-29T{clock}").timestamp()
    store = Store(tmp_path)
    demo.make_day(store, now)
    day = look(store, now)
    assert day == [(-150, -100, "Linear algebra notes", "done"), (-41, 4, "Micrograd", PLANNED), (9, 49, "OS revision", PLANNED),
                   (54, 84, "Lab report", PLANNED)]
    late = Store(tmp_path / "late")
    demo.make_day(late, now + 47)  # it ends four minutes after the start, not after the minute began
    assert [b.end for b in Planner(late, clock=lambda: now + 47).plan.blocks if b.reminded] == [now + 47 + 240]
    moments, said = [now], []
    planner = Planner(store, clock=lambda: moments[0], run=lambda job: job(), show=lambda kind, data: said.append(kind))
    assert {day_of(b.start, planner.hours()) for b in planner.plan.blocks} == {day_of(now, planner.hours())}  # one page shows all of it
    assert planner.look()["warnings"] == []
    for moments[0] in range(int(now), int(now) + 300):  # I don't answer "Did you finish?"
        planner.tick()
    micrograd = [b for b in planner.plan.blocks if planner.plan.tasks[b.task].title == "Micrograd"]
    assert [b.state for b in micrograd] == [MISSED, PLANNED]
    assert round((micrograd[1].start - now) / minute) == 89 and "Moved to" in planner.plan.tasks[micrograd[1].task].reason
    assert planner.message()["undo"]


def test_what_i_say_in_the_video_lands_today_even_at_nine_in_the_evening(tmp_path):
    now = datetime.fromisoformat("2026-12-29T21:00").timestamp()
    store = Store(tmp_path)
    demo.make_day(store, now)
    planner = Planner(store, clock=lambda: now + 60)
    planner.add([Task("DSA", SESSION, "2026-12-29", 60), Task("Notes", SESSION, "2026-12-29", 30)])
    starts = {planner.plan.tasks[b.task].title: f"{datetime.fromtimestamp(b.start):%d %H:%M}" for b in planner.plan.blocks}
    assert starts["DSA"] == "29 22:29" and starts["Notes"] == "29 23:34"


def test_resetting_brings_back_the_same_start(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    now = datetime.fromisoformat("2026-12-29T15:00").timestamp()
    folder = demo.folder()
    found = []
    for n in range(3):
        assert demo.empty()
        store = Store(folder)
        demo.make_day(store, now)
        settings = store.dump()["settings"]
        found.append((look(store, now), {**settings, "goals": [{**goal, "id": ""} for goal in settings["goals"]]}, store.get("shorts")))
        store.set("shorts", {"until": 5})  # a lock, a finished task, another name and a voice file stay behind
        store.set("settings", {**get_settings(store), "name": "Someone"})
        planner = Planner(store, clock=lambda: now)
        planner.finish(next(iter(planner.plan.tasks)))
        (folder / "audio").mkdir()
        (folder / "audio" / "x.wav").write_bytes(b"x")
        store.back_up()
        store.db.close()
    assert found[0] == found[1] == found[2] and found[0][2] is None


def test_where_the_window_was_and_its_microphone_answer_stay(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    demo.folder().mkdir()
    for name in ("window.place", "ada.db", "ada.log"):
        (demo.folder() / name).write_text("x")
    (demo.folder() / "window").mkdir()
    assert demo.empty() and sorted(p.name for p in demo.folder().iterdir()) == ["window", "window.place"]


def test_the_demo_never_opens_changes_or_deletes_my_real_data(tmp_path):
    """The real ada.py with only ADA_DEMO=1, even if somebody points it at my own folder. main() is left out."""
    mine = tmp_path / "ADA"
    store = Store(mine)
    store.set("settings", {"name": "Real"})
    store.db.close()
    for name in ("audio", "backups", "window"):
        (mine / name).mkdir(exist_ok=True)
        (mine / name / "mine.txt").write_text("mine")
    before = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in mine.rglob("*") if p.is_file()}
    code = """
import sys, runpy, sqlite3, json, builtins
opened = []
sys.addaudithook(lambda event, args: opened.append(str(args[0])) if event in ("open", "sqlite3.connect", "os.remove", "os.rename", "os.rmdir", "shutil.rmtree") else None)
from backend import demo
demo.ready = lambda: True   # don't look for a running ADA
import backend
class App: main = staticmethod(lambda open_dashboard: None)
sys.modules["backend.app"] = App
sys.argv = ["ada.py"]
runpy.run_path("ada.py", run_name="__main__")
from backend import store, credentials, startup, server, sync
print(json.dumps([str(store.data_dir()), credentials.NAME, startup.NAME, server.PORT, sync.SECRET, opened]))
"""
    ran = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60,
                         env={**os.environ, "PYTHONIOENCODING": "utf-8", "ADA_DEMO": "1", "LOCALAPPDATA": str(tmp_path), "ADA_DATA_DIR": str(mine), "ADA_PORT": "8765"})
    assert ran.returncode == 0, ran.stderr
    folder, key, start, port, secret, opened = json.loads(ran.stdout)
    assert folder == str(tmp_path / "ADA demo") and port != 8765
    assert "test copy" in key and "test copy" in start and secret != "ADA sync"  # my key, my entry in Windows and my sign-in are others
    assert (tmp_path / "ADA demo" / "ada.db").exists()
    assert not [path for path in opened if path.lower().startswith(str(mine).lower() + "\\")]
    assert before == {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in mine.rglob("*") if p.is_file()}


@pytest.fixture
def ports(monkeypatch):
    """ports[number] = what the program there says about itself."""
    found, stopped = {}, []
    monkeypatch.setattr(running, "ask", lambda port: found.get(int(port)))
    monkeypatch.setattr(running, "listener", lambda port: 4242 if int(port) in found else None)
    monkeypatch.setattr(running, "program_name", lambda pid: "pythonw.exe")
    monkeypatch.setattr(running, "stop", lambda pid: stopped.append(pid) or found.pop(int(demo.PORT), None) or True)
    monkeypatch.setattr(demo, "tell", lambda text: stopped.append(text))
    return found, stopped


def test_it_asks_me_to_quit_my_own_ada_and_doesnt_do_it_itself(ports):
    found, stopped = ports
    found[8765] = {"scrolls_left": 3}
    assert not demo.ready() and len(stopped) == 1 and "Quit" in stopped[0]


def test_a_demo_that_still_runs_makes_room_for_the_new_one(ports):
    found, stopped = ports
    found[int(demo.PORT)] = {"scrolls_left": 0, "demo": True}
    assert demo.ready() and stopped == [4242]


def test_something_else_on_the_port_is_left_alone(ports):
    found, stopped = ports
    found[8765] = {"hello": 1}
    found[int(demo.PORT)] = {"scrolls_left": 0, "demo": False}
    assert demo.ready() and stopped == []
