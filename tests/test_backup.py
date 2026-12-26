"""Save a backup, restore it, and look for updates."""
import copy
import io
import json
import re
from pathlib import Path
from urllib.error import HTTPError, URLError

import pytest
from fastapi.testclient import TestClient

import backend
from backend import server, updates
from backend.alarms import Alarms
from backend.planner.planner import Planner
from backend.server import create_app
from backend.store import Store

ADA = {"X-ADA-Client": "test"}
LOCK = {"window_start": 5, "count": 3, "locked_until": 99}


def ada(folder):
    store = Store(folder)
    app = create_app(store, planner=Planner(store), alarms=Alarms(store, sound=lambda *a, **k: None))
    page = TestClient(app, base_url="http://127.0.0.1:8765", headers=ADA)
    page.store = store
    return page


@pytest.fixture
def full(tmp_path):
    page = ada(tmp_path / "one")
    page.put("/api/settings", json={"name": "Yash", "theme": "light", "scrolls": 5, "weekday": ["00:00", "23:59"], "weekend": ["00:00", "23:59"]})
    page.put("/api/robot", json={"mask": "iron", "size": 180})
    assert page.post("/api/tasks", json={"tasks": [{"title": "Micrograd", "day": "2099-01-05", "start": "10:00", "minutes": 60, "link": "https://example.com/a"}]}).status_code == 200
    page.post("/api/alarms", json={"time": "06:30", "label": "Wake up", "days": [0, 1]})
    page.post("/api/goals", json={"kind": "week", "text": "Finish unit 3", "day": "2099-01-05"})
    page.store.add_stay(1000.0, "code.exe")
    page.store.add_video("abc", "A title", "A channel", 0.9)
    page.store.set("shorts", LOCK)
    return page


def state(page):
    return {name: page.get("/api/" + name).json() for name in ("alarms", "goals?day=2099-01-05", "tasks")} | {"dump": page.store.dump()}


def test_a_backup_on_another_laptop(full, tmp_path):
    saved = full.get("/api/backup").json()
    other = ada(tmp_path / "two")
    other.store.set("shorts", {"window_start": 6, "count": 1, "locked_until": 7})
    other.post("/api/tasks", json={"tasks": [{"title": "Old", "day": "2099-01-05", "start": "12:00", "minutes": 30}]})
    assert other.post("/api/backup", json=saved).status_code == 200
    status = other.get("/api/status").json()
    assert (status["settings"]["name"], status["theme"], status["robot"]["mask"], status["robot"]["size"]) == ("Yash", "light-green", "iron", 180)
    assert state(other)["alarms"] == state(full)["alarms"] and state(other)["goals?day=2099-01-05"] == state(full)["goals?day=2099-01-05"]
    assert "Micrograd" in json.dumps(state(other)["tasks"]) and "Old" not in json.dumps(state(other))
    assert other.store.stays(0, 9999) == full.store.stays(0, 9999) and other.store.video("abc")
    assert other.store.get("shorts")["locked_until"] == 7, "a backup must never open or close the feed"


def test_a_backup_never_holds_the_key_or_the_lock(full, monkeypatch):
    monkeypatch.setattr(server.sarvam, "read_key", lambda: "sk_very_secret")
    saved = full.get("/api/backup").text
    assert "sk_very_secret" not in saved and "shorts" not in json.loads(saved)["settings"]


def broken(saved, what):
    data = copy.deepcopy(saved)
    what(data)
    return data


@pytest.mark.parametrize("what", [
    lambda d: d.update(program="Other"), lambda d: d.update(format=2), lambda d: d.pop("tables"), lambda d: d.update(settings=[]),
    lambda d: d["tables"].pop("events"), lambda d: d["tables"]["videos"][0].update(study="much"),
    lambda d: d["tables"]["screen"][0].update({"x) VALUES (1); --": 1}), lambda d: d["tables"]["tasks"][0].update(data="{"),
    lambda d: d["tables"]["tasks"][0].update(data=d["tables"]["tasks"][0]["data"].replace("https://example.com/a", "file:///C:/Windows")),
    lambda d: d["settings"]["settings"].update(scrolls=900), lambda d: d["settings"]["robot"].update(mask="batman"),
    lambda d: d["settings"]["alarms"][0].update(time="soon"), lambda d: d["settings"]["alarms"][0].pop("next"),
    lambda d: d["settings"]["goals"][0].update(day="never")])
def test_a_damaged_file_changes_nothing(full, what):
    before, saved = state(full), full.get("/api/backup").json()
    answer = full.post("/api/backup", json=broken(saved, what))
    assert answer.status_code == 422 and "backup" in answer.json()["detail"]
    assert state(full) == before and full.get("/api/plan").status_code == 200


def test_another_website_gets_no_backup(full):
    assert TestClient(full.app, base_url="http://127.0.0.1:8765").get("/api/backup").status_code == 403


# --- Updates ---

@pytest.mark.parametrize("tag, text, link", [("v1.0.0", "newest", False), ("v0.9", "newest", False), ("v1.0.1", "ADA 1.0.1 is here", True), ("v10.0", "ADA 10.0", True)])
def test_updates(monkeypatch, tag, text, link):
    monkeypatch.setattr(updates, "__version__", "1.0.0")
    monkeypatch.setattr(updates.urllib.request, "urlopen", lambda request, timeout: io.BytesIO(json.dumps({"tag_name": tag, "html_url": "https://evil.example"}).encode()))
    found = updates.look()
    assert text in found["text"] and found["link"] == (updates.HOME + "/releases/latest" if link else "")


@pytest.mark.parametrize("error, text", [(HTTPError("", 404, "", {}, None), "No release"), (HTTPError("", 403, "", {}, None), "couldn't"), (URLError("off"), "couldn't"), (TimeoutError(), "couldn't")])
def test_no_answer_about_updates(monkeypatch, error, text):
    def fail(request, timeout):
        assert timeout <= 10 and request.headers == {"User-agent": "ADA", "Accept": "application/vnd.github+json"}
        raise error
    monkeypatch.setattr(updates.urllib.request, "urlopen", fail)
    assert text in updates.look()["text"]


def test_the_installer_has_the_same_version():
    script = (Path(backend.__file__).parents[1] / "scripts" / "ada.iss").read_text("utf-8")
    assert re.search(r"AppVersion=(\S+)", script).group(1) == backend.__version__


def test_the_folder_opens(full, monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(server.os, "startfile", opened.append)
    monkeypatch.setenv("ADA_DATA_DIR", str(tmp_path))
    assert full.post("/api/folder").status_code == 200 and opened == [tmp_path]
