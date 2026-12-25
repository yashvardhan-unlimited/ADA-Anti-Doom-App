import pytest
from fastapi.testclient import TestClient

from backend.planner.planner import Planner
from backend.server import create_app
from backend.store import Store
from tests.test_schedule import SAT, SUN, t

ADA = {"X-ADA-Client": "dashboard"}
DSA = {"title": "DSA", "kind": "session", "day": SAT, "minutes": 60}


@pytest.fixture
def client(tmp_path):
    store = Store(tmp_path)
    planner = Planner(store, clock=lambda: t(SAT, "08:59"), run=lambda job, *a: job(*a))
    return TestClient(create_app(store, planner=planner), base_url="http://127.0.0.1:8765", headers=ADA)


def rows(client, day=SAT):
    return [r for r in client.get(f"/api/plan?day={day}").json()["rows"] if not r.get("free")]


def add(client, *tasks):
    return client.post("/api/tasks", json={"tasks": list(tasks)})


def test_the_api_needs_the_header(client):
    assert client.post("/api/tasks", headers={"X-ADA-Client": ""}, json={}).status_code == 422
    client.headers.pop("X-ADA-Client")
    assert add(client, DSA).status_code == 403 and client.get("/api/plan").status_code == 403


def test_the_page_is_split_into_files_and_nothing_else_is_served(client):
    for name in ("", "style.css", "app.js", "plan.js"):
        assert client.get("/" + name).status_code == 200
    for name in ("server.py", "..%2Fserver.py", "ada.db"):
        assert client.get("/" + name).status_code == 404


def test_adding_the_three_types(client):
    reply = add(client, DSA, {"title": "Wake up", "kind": "moment", "day": SUN, "start": "07:00", "minutes": None, "due": ""},
                {"title": "Notes", "kind": "deadline", "day": SAT, "due": f"{SUN}T18:00", "minutes": 90, "start": ""})
    assert reply.status_code == 200 and len(reply.json()["ids"]) == 3
    assert [(r["title"], r["start"]) for r in rows(client)] == [("DSA", t(SAT, "09:00")), ("Notes", t(SAT, "10:10"))]
    assert [(r["title"], r["start"]) for r in rows(client, SUN)] == [("Wake up", t(SUN, "07:00"))]


def test_a_row_can_be_sent_back_as_it_came(client):
    add(client, {**DSA, "link": "leetcode.com", "notes": "Arrays", "not_before": f"{SAT}T12:00", "repeat": "daily"})
    before = rows(client)
    assert client.put("/api/tasks/" + before[0]["task"], json=before[0]["form"]).status_code == 200
    assert rows(client) == before and before[0]["form"]["link"] == "https://leetcode.com"


@pytest.mark.parametrize("wrong, words", [
    ({"title": "  "}, "name"), ({"minutes": ""}, "How long"), ({"link": "javascript:alert(1)"}, "link"),
    ({"kind": "nap"}, "right"), ({"day": "soon"}, "right"), ({"minutes": -5}, "right"), ({"start": "25:00"}, "right")])
def test_a_wrong_task_is_refused_with_a_reason_and_nothing_is_saved(client, wrong, words):
    reply = add(client, DSA, {**DSA, **wrong})
    assert reply.status_code == 422 and words in reply.json()["detail"]
    assert rows(client) == []


def test_everything_i_can_do_with_a_row(client):
    add(client, DSA, {**DSA, "title": "ML"})
    first, second = rows(client)
    assert client.post(f"/api/tasks/{second['task']}/place", json={"day": SAT, "up": True}).status_code == 200
    second, first = rows(client)
    assert (second["title"], first["title"]) == ("ML", "DSA")
    assert client.post(f"/api/blocks/{first['block']}/done", json={"done": True}).status_code == 200
    plan = client.get("/api/plan").json()
    assert [r["title"] for r in plan["done"]] == ["DSA"]
    assert client.post("/api/undo", json={"id": plan["message"]["undo"]}).status_code == 200
    assert client.delete("/api/tasks/" + first["task"]).status_code == 200
    assert client.get("/api/plan").json()["dropped"][0]["title"] == "DSA"
    assert client.post(f"/api/tasks/{first['task']}/restore").status_code == 200
    assert client.post("/api/tasks/nothing/restore").status_code == 422
    assert client.post("/api/blocks/nothing/done", json={"done": True}).json()["detail"] == "That row is gone."


def test_new_free_hours_apply_at_once(client):
    add(client, DSA)
    client.put("/api/settings", json={"weekend": ["15:00", "23:00"]})
    assert rows(client)[0]["start"] == t(SAT, "15:00")


def test_a_recording_becomes_text_and_is_not_kept(tmp_path, monkeypatch):
    heard = []
    api = TestClient(create_app(Store(tmp_path), transcribe=lambda audio, kind: heard.append((audio, kind)) or "Kal DSA"),
                     base_url="http://127.0.0.1", headers=ADA)
    say = lambda body, kind="audio/webm;codecs=opus": api.post("/api/hear", content=body, headers={"content-type": kind})
    monkeypatch.setattr("backend.sarvam.read_key", lambda: "made-up")
    assert say(b"sound").json() == {"text": "Kal DSA"} and heard == [(b"sound", "audio/webm;codecs=opus")]
    assert [p.name for p in tmp_path.iterdir() if not p.name.startswith("ada.db")] == []
    for wrong in (say(b""), say(b"x", "text/plain"), say(b"x" * 5_000_001)):
        assert wrong.status_code == 422
    monkeypatch.setattr("backend.sarvam.read_key", lambda: "")
    assert "needs a Sarvam key" in say(b"sound").json()["detail"] and len(heard) == 1


def test_saaras_gets_the_audio_with_its_type(monkeypatch):
    from types import SimpleNamespace as Fake

    from backend.sarvam import saaras
    sent = {}
    transcribe = lambda **request: sent.update(request) or Fake(transcript=" Kal DSA ")
    monkeypatch.setattr(saaras, "client", lambda: Fake(speech_to_text=Fake(transcribe=transcribe)))
    assert saaras.transcribe(b"sound", "audio/webm;codecs=opus") == "Kal DSA"
    assert sent["file"] == ("plan.webm", b"sound", "audio/webm")
    assert (sent["model"], sent["mode"]) == ("saaras:v4", "codemix") and sent["request_options"]["timeout_in_seconds"] <= 20


@pytest.mark.parametrize("bad", [{"day": "0002-12-26"}, {"day": "9999-12-31"}, {"not_before": "1960-01-01T10:00"},
                                 {"kind": "deadline", "due": "9999-12-31T10:00"}])
def test_impossible_dates_are_refused(client, bad):  # the browser sends year 2 while I'm still typing 2026
    assert add(client, {**DSA, **bad}).status_code == 422
    if "day" in bad:
        assert client.get(f"/api/plan?day={bad['day']}").status_code == 422
