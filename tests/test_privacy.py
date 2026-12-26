"""First run, starting with Windows, deleting my data, and demo mode. Uses its own names, never my real ones."""
import os
import subprocess
import sys
import winreg

import pytest
from fastapi.testclient import TestClient

from backend import credentials, startup
from backend.focus.engine import Event
from backend.focus.tracker import Tracker
from backend.server import create_app
from backend.store import Store

RUN = rf"Software\ADA automated test {os.getpid()}"


@pytest.fixture
def mine(monkeypatch):
    monkeypatch.setattr(credentials, "NAME", f"ADA automated test {os.getpid()}")
    monkeypatch.setattr(startup, "RUN", RUN)
    yield
    credentials.delete()
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, RUN)
    except OSError:
        pass


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path)


def client(store, **more):
    return TestClient(create_app(store, **more), base_url="http://127.0.0.1", headers={"X-ADA-Client": "t"})


def test_ada_starts_with_windows_only_if_i_say_so(mine, store):
    api = client(store)
    assert api.get("/api/status").json()["startup"] is False
    api.put("/api/startup", json={"on": True})
    assert api.get("/api/status").json()["startup"] is True
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        assert winreg.QueryValueEx(key, startup.NAME)[0].endswith('ada.py" --startup')
    api.put("/api/startup", json={"on": False})
    api.put("/api/startup", json={"on": False})
    assert api.get("/api/status").json()["startup"] is False


def test_the_packaged_app_starts_itself(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\My apps\ADA.exe")
    assert startup.command() == r'"C:\My apps\ADA.exe" --startup'


def test_deleting_my_data_leaves_nothing_but_the_scroll_count(mine, store, tmp_path):
    forgotten = []
    tracker = Tracker(store)
    api = client(store, tracker=tracker, on_forget=lambda: forgotten.append(True))
    credentials.write("made-up-key-for-tests")
    locked = {"scrolls": 3, "window_start": 1, "locked_until": 2, "seen": []}
    store.set("shorts", locked)
    store.add_video("v1", "A secret video", "", 0.5)
    api.put("/api/settings", json={"name": "Secret name"})
    api.put("/api/startup", json={"on": True})
    api.post("/api/tasks", json={"tasks": [{"title": "Secret task", "kind": "session", "day": "2090-01-01", "minutes": 60}]})
    tracker.start(1000)
    store.add_event(tracker.session, Event(1000, 1600, "secret.exe"))
    assert api.get("/api/status").json()["new"] is False

    assert api.post("/api/forget").status_code == 200
    status = api.get("/api/status").json()
    assert status["new"] and not status["startup"] and status["settings"]["name"] == "" and status["videos"] == []
    assert api.get("/api/plan?day=2090-01-01").json()["rows"][0].get("free") and tracker.session is None
    assert api.get("/api/today").json()["timeline"] == []
    assert credentials.read() == "" and forgotten == [True] and store.get("shorts") == locked
    store.db.close()
    left = b"".join(p.read_bytes() for p in tmp_path.iterdir())
    assert b"ecret" not in left and b"Secret name" not in left


def test_demo_mode_changes_only_the_timings():
    show = "from backend import timing as t; print(t.DEMO, t.LOCK_SECONDS, t.ANSWER_SECONDS, t.STEP_SECONDS)"
    run = lambda **env: subprocess.run([sys.executable, "-c", show], capture_output=True, text=True,
                                       env={**os.environ, **env}).stdout.split()
    assert run(ADA_DEMO="") == ["False", "3600", "300", "300"]
    assert run(ADA_DEMO="1") == ["True", "120", "30", "60"]


def test_starting_with_windows_follows_ada_when_it_moves(mine, monkeypatch):
    monkeypatch.delenv("ADA_DATA_DIR", raising=False)
    startup.refresh()
    assert not startup.is_on()  # still my choice
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Downloads\ADA.exe")
    startup.turn(True)
    monkeypatch.setattr(sys, "executable", r"C:\Apps\ADA.exe")
    startup.refresh()
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        assert winreg.QueryValueEx(key, startup.NAME)[0] == r'"C:\Apps\ADA.exe" --startup'
    monkeypatch.setenv("ADA_DATA_DIR", r"C:\Test")
    monkeypatch.setattr(sys, "executable", r"C:\Test\ADA.exe")
    startup.refresh()  # a copy for testing changes nothing
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        assert winreg.QueryValueEx(key, startup.NAME)[0] == r'"C:\Apps\ADA.exe" --startup'
