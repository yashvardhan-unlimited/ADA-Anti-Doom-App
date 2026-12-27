import os

import pytest
from fastapi.testclient import TestClient

from backend import credentials, sarvam
from backend.sarvam.meter import Meter
from backend.server import create_app
from backend.store import Store

ADA = {"X-ADA-Client": "dashboard"}


@pytest.fixture(autouse=True)
def test_credential(monkeypatch):
    monkeypatch.setattr(credentials, "NAME", f"ADA automated test {os.getpid()}")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    credentials.delete()
    yield
    credentials.delete()


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path)


@pytest.fixture
def client(store):
    return TestClient(create_app(store), base_url="http://127.0.0.1:8765")


def test_status_of_a_new_install(client, monkeypatch):
    monkeypatch.setattr(sarvam, "meter", Meter())
    status = client.get("/api/status", headers=ADA).json()
    assert status.pop("has_key") in (True, False) and status.pop("startup") in (True, False)
    assert status.pop("version") and status.pop("release")
    assert status == {
        "scrolls_left": 3, "scroll_limit": 3, "locked_until": None, "task": {"title": "", "link": ""}, "next": None, "videos": [],
        "settings": {"name": "", "language": "english", "voice": True, "speaker": "", "gender": "woman", "pace": 1.0, "emotion": "natural", "gap": 10,
                     "weekday": ["09:00", "23:30"], "weekend": ["09:00", "23:30"], "scrolls": 3, "lock_minutes": 60,
                     "screen_time": True, "updates": True, "calls": 200, "theme": "classic", "accent": "green"},
        "calls": {}, "update": None,
        "new": True, "demo": False, "lock_minutes": 60, "trouble": "", "alarm": None, "ringing": [], "page": "", "theme": "classic-green",
        "robot": {"show": True, "name": "ADA", "body": "steel", "trim": "same", "pattern": "plain", "glow": "emerald",
                  "eyes": "square", "hat": "arrow", "extra": "none", "mask": "none", "size": 100, "moves": "normal"}}


def test_my_robot(client, store):
    mine = {"show": False, "name": "  Bolt   9 ", "body": "gold", "trim": "#a0b1c2", "pattern": "spots", "glow": "ice",
            "eyes": "round", "hat": "crown", "extra": "cape", "mask": "panther", "size": 135, "moves": "playful"}
    store.set("pet", (5, 5))
    assert client.put("/api/robot", headers=ADA, json=mine).status_code == 200
    assert client.get("/api/status", headers=ADA).json()["robot"] == {**mine, "name": "Bolt 9"}
    for mood in ("typing", "stroked", "dance", "film_late", "scrolling"):
        film = client.post(f"/api/robot/film?mood={mood}", headers=ADA, json=mine).json()
        assert len(set(film)) > 5 and all(picture.startswith("data:image/png;base64,") for picture in film)
    assert client.post("/api/robot/film?mood=fly", headers=ADA, json=mine).status_code == 422
    assert client.delete("/api/robot/place", headers=ADA).status_code == 200 and store.get("pet") is None


def test_every_skin_can_be_chosen(client, store):
    skins = client.get("/api/robot/skins", headers=ADA).json()
    assert len(skins) == 16
    for skin in skins:
        assert client.put("/api/robot", headers=ADA, json=skin["design"]).status_code == 200


def test_a_robot_from_before_the_skins_keeps_its_look(client, store):
    store.set("robot", {"show": True, "name": "Bolt", "body": "gold", "glow": "ice", "eyes": "glow", "hat": "crown", "size": "small"})
    now = client.get("/api/status", headers=ADA).json()["robot"]
    assert (now["body"], now["hat"], now["trim"], now["moves"], now["size"]) == ("gold", "crown", "same", "normal", 75)


@pytest.mark.parametrize("wrong", [{"body": "pink"}, {"body": "#12345"}, {"trim": "#12345g"}, {"body": "#123456;"}, {"moves": "wild"}, {"name": "x" * 21}, {"size": "huge"}, {"size": 49}, {"size": 251}, {"mask": "batman"}])
def test_a_robot_that_cannot_be_is_refused(client, store, wrong):
    assert client.put("/api/robot", headers=ADA, json=wrong).status_code == 422 and store.get("robot") is None


def test_settings_are_saved(client, store):
    new = {"name": "Yash", "language": "hinglish", "voice": False}
    assert client.put("/api/settings", headers=ADA, json=new).status_code == 200
    saved = store.get("settings")
    assert {key: saved[key] for key in new} == new
    for wrong in ({"weekday": ["9", "23:00"]}, {"weekend": ["25:00", "23:00"]}, {"gap": -1}):
        assert client.put("/api/settings", headers=ADA, json={**new, **wrong}).status_code == 422
    assert client.put("/api/settings", headers=ADA, json={**new, "language": "klingon"}).status_code == 422


def test_a_label_can_be_corrected(client, store):
    store.add_video("v1", "Beyonder vs Thor", "", 0.04)
    video = client.get("/api/status", headers=ADA).json()["videos"][0]
    assert (video["title"], video["label"]) == ("Beyonder vs Thor", "distraction")
    assert client.put("/api/videos/v1", headers=ADA, json={"study": True}).status_code == 200
    assert client.get("/api/status", headers=ADA).json()["videos"][0]["label"] == "study"


def test_task_is_saved_with_a_safe_link(client, store):
    assert client.put("/api/task", headers=ADA, json={"title": " Micrograd ", "link": "github.com/x"}).status_code == 200
    task = store.get("task")
    assert (task["title"], task["link"], task["by"]) == ("Micrograd", "https://github.com/x", "me")


def test_unsafe_link_is_refused_and_nothing_is_saved(client, store):
    assert client.put("/api/task", headers=ADA, json={"title": "x", "link": "file:///C:/x"}).status_code == 422
    assert store.get("task") is None


def test_api_needs_the_ada_header(client):
    assert client.get("/api/status").status_code == 403
    assert client.put("/api/task", json={"title": "x"}).status_code == 403


def test_other_host_names_are_refused(client):
    # stops a website from pointing its own domain at 127.0.0.1
    assert client.get("/api/status", headers={**ADA, "Host": "evil.example"}).status_code == 400


def test_other_websites_get_no_permission_to_call(client):
    r = client.options("/api/status", headers={"Origin": "https://evil.example",
                                               "Access-Control-Request-Method": "GET",
                                               "Access-Control-Request-Headers": "x-ada-client"})
    assert "access-control-allow-origin" not in r.headers


def test_dashboard_page_opens(client):
    assert "ADA" in client.get("/").text


def test_a_study_session_can_be_started_and_stopped(client):
    today = lambda: client.get("/api/today", headers=ADA).json()
    assert today()["session"] is False
    assert client.post("/api/session", headers=ADA, json={"on": True}).status_code == 200
    assert today()["session"] is True
    client.post("/api/session", headers=ADA, json={"on": False})
    assert today()["session"] is False


def test_an_app_gets_a_type_and_the_group_follows(client, store):
    choose = lambda key, kind: client.put("/api/types", headers=ADA, json={"key": key, "type": kind}).status_code
    store.set("groups", {"old.exe": "break", "mystery.exe": "distraction"})
    assert choose("mystery.exe", "work") == 200
    assert store.get("types") == {"mystery.exe": "work"}
    assert store.get("groups") == {"old.exe": "break", "mystery.exe": "practice"}
    assert choose("mystery.exe", "other") == 200 and store.get("groups") == {"old.exe": "break"}
    assert choose("x", "nonsense") == 422 and choose("explorer.exe", "games") == 422


def test_key_can_be_saved_but_is_never_sent_back(client):
    secret = "made-up-key-for-tests"
    r = client.put("/api/key", headers=ADA, json={"key": f' "{secret}" '})
    assert r.status_code == 200 and credentials.read() == secret
    status = client.get("/api/status", headers=ADA)
    assert status.json()["has_key"] is True
    assert secret not in r.text + status.text


@pytest.mark.parametrize("body", [
    {"key": ""}, {"key": "short"}, {"key": "two words in-a-key"}, {"key": "x" * 1000},
    {"key": ["made-up-key-for-tests"]}, "made-up-key-for-tests"])
def test_a_bad_key_is_refused_without_repeating_it(client, body):
    r = client.put("/api/key", headers=ADA, json=body)
    assert r.status_code == 422 and credentials.read() == ""
    assert "sk_test" not in r.text and "in-a-key" not in r.text


def test_no_other_page_can_show_the_dashboard_inside_itself(client):
    for path in ("/", "/app.js", "/api/status"):
        reply = client.get(path, headers=ADA)
        assert reply.status_code == 200 and reply.headers["x-frame-options"] == "DENY"
        assert reply.headers["cache-control"] in ("no-cache", "no-store")  # or a new ADA would show an old page


def test_the_dashboard_says_when_sarvam_refuses_my_key(client, monkeypatch):
    trouble = lambda: client.get("/api/status", headers=ADA).json()["trouble"]

    def refuse(status):
        def call():
            error = RuntimeError("the key is in here")
            error.status_code = status
            raise error
        with pytest.raises(RuntimeError):
            sarvam.time_limit(5)(call)()
    assert trouble() == ""
    refuse(403)
    assert trouble() == "Sarvam didn't accept your key. Check it in Settings."
    refuse(500)  # a passing problem says nothing about my key
    assert "accept" in trouble()
    assert client.put("/api/key", json={"key": "another-made-up-key"}, headers=ADA).status_code == 200
    assert trouble() == ""
    refuse(429)
    assert "credits" in trouble()
    sarvam.time_limit(5)(lambda: "an answer")()
    assert trouble() == ""


def test_no_browser_or_window_keeps_a_copy_of_my_data(client):
    assert client.get("/api/status", headers=ADA).headers["cache-control"] == "no-store"
    assert client.get("/app.js").headers["cache-control"] == "no-cache"


def test_i_can_change_the_number_of_scrolls(client, store):
    changed = lambda **new: client.put("/api/settings", headers=ADA, json=new).status_code
    assert changed(scrolls=5, lock_minutes=30) == 200
    status = client.get("/api/status", headers=ADA).json()
    assert (status["scrolls_left"], status["scroll_limit"], status["lock_minutes"]) == (5, 5, 30)
    for bad in ({"scrolls": 0}, {"scrolls": 21}, {"lock_minutes": 4}, {"lock_minutes": 241}):
        assert changed(**bad) == 422


def test_screen_time_of_a_day(client):
    day = client.get("/api/screen", headers=ADA).json()
    assert day["total"] == 0 and len(day["hours"]) == 24 and len(day["week"]) == 7
    assert client.get("/api/screen?day=2026-12-01", headers=ADA).status_code == 200
    for wrong in ("soon", "9999-12-31", "0001-01-01"):
        assert client.get(f"/api/screen?day={wrong}", headers=ADA).status_code == 422


def test_my_theme(client):
    css = lambda: client.get("/theme.css").text
    assert "--main: #3bd982" in css() and "--corner: round" not in css()
    assert client.put("/api/settings", headers=ADA, json={"theme": "light", "accent": "blue"}).status_code == 200
    assert client.get("/api/status", headers=ADA).json()["theme"] == "light-blue"
    assert "--scheme: light" in css() and "--corner: round" in css()
    assert client.put("/api/settings", headers=ADA, json={"theme": "neon"}).status_code == 422


def test_a_running_ada_keeps_serving_the_page_it_started_with(store, monkeypatch, tmp_path):
    """Or an old ADA shows a new page that it doesn't understand, and no button works."""
    from backend import server
    for name in ("index.html", "simple.css", *server.FILES):
        (tmp_path / name).write_text("old")
    monkeypatch.setattr(server, "DASHBOARD", tmp_path)
    page = TestClient(create_app(store), base_url="http://127.0.0.1")
    (tmp_path / "index.html").write_text("new")
    assert page.get("/").text == "old" and page.get("/style.css").text == "old"


def test_only_adas_own_page_can_turn_on_the_microphone(store):
    pressed = []
    page = TestClient(create_app(store, talk=lambda: pressed.append(1)), base_url="http://127.0.0.1:8765")
    assert page.post("/api/talk").status_code == 403 and pressed == []
    assert page.post("/api/talk", headers=ADA).status_code == 200 and pressed == [1]
