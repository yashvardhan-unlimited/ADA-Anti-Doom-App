"""The website's API. Sarvam is always a stand-in here."""
import copy
import json
import subprocess
import sys
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from backend.planner.rearrange import Choice
from backend.sarvam import Answer
from cloud import app as cloud, trial

NOW = datetime(2026, 12, 28, 15, 0).timestamp()  # a Monday
at = lambda day, hour, minute=0: datetime(2026, 12, day, hour, minute).timestamp()


class Refusal(Exception):
    def __init__(self, status):
        self.status_code = status


def form(title, **more):
    return {"title": title, "kind": "session", "day": "2026-12-28", "start": "", "minutes": 60, "due": "", "priority": "medium", "repeat": "never", **more}


@pytest.fixture
def site(monkeypatch):
    """site(understand=..., choose=..., limits=..., key=...) -> a client. Without a key Sarvam is never asked."""
    def make(key="test", limits=None, now=NOW, **jobs):
        monkeypatch.setenv("SARVAM_API_KEY", key)
        no = lambda *_: pytest.fail("Sarvam was asked")
        clock = now if callable(now) else lambda: now
        return TestClient(cloud.create_app(limits or cloud.Limits(clock=clock), **{"understand": no, "choose": no, **jobs}, clock=clock))
    return make


def plan(client, text="DSA 1 hour, gym 7 pm", **more):
    return client.post("/api/plan", json={"text": text}, **more)


def rows(answer):
    return [r for d in answer["days"] for r in d["rows"]]


def row(answer, title):
    return next(r for r in rows(answer) if r["title"] == title)


# --- A plan ---

def test_sarvam_reads_the_plan(site):
    asked = []
    client = site(understand=lambda text, now: asked.append((text, now)) or [form("DSA"), form("Gym", start="19:00")])
    got = plan(client).json()
    assert asked == [("DSA 1 hour, gym 7 pm", NOW)]
    assert [(r["title"], r["start"], r["end"]) for r in rows(got)] == [("DSA", NOW, at(28, 16)), ("Gym", at(28, 19), at(28, 20))]
    assert got["by"] == "Sarvam 105B" and got["rules"] == ""


def test_the_page_says_so_if_the_backup_read_it(site):
    assert plan(site(understand=lambda *_: Answer([form("DSA")], "Gemma 4"))).json()["by"] == "Gemma 4"


@pytest.mark.parametrize("text, titles", [
    ("DSA 2 hours, gym at 7 pm, submit OS assignment by tomorrow 5 pm", ["DSA", "Gym", "Submit OS assignment"]),
    ("Aaj DSA padhna hai 2 ghante, phir gym 7 baje, kal 5 baje tak lab report submit karni hai", ["DSA padhna", "Gym", "Lab report submit"]),
    ("I have to study maths then watch the lecture. Call mom at 9.30 pm.", ["Study maths", "Watch the lecture", "Call mom"]),
    ("study maths and gym at 7 pm", ["Study maths", "Gym"]),
    ("buy bread and butter", ["Buy bread and butter"]),
    ("Read chapter 2.5\nplay cricket at 5 pm", ["Read chapter 2.5", "Play cricket"]),
])
def test_without_sarvam_the_planners_own_rules_read_it(site, text, titles):
    got = plan(site(key=""), text).json()
    assert sorted(r["title"] for r in rows(got) if r["block"]) == sorted(titles)
    assert got["by"] == "ADA's rules" and "Sarvam is off" in got["rules"]


def test_times_and_types_from_the_rules(site):
    got = plan(site(key=""), "Aaj DSA padhna hai 2 ghante, phir gym 7 baje, kal 5 baje tak lab report submit karni hai").json()
    assert row(got, "Gym")["start"] == at(28, 19) and row(got, "DSA padhna")["minutes"] == 120
    assert row(got, "Lab report submit")["kind"] == "deadline"
    assert next(t for t in got["plan"]["tasks"] if t["title"].startswith("Lab"))["due"] == at(29, 17)


def test_what_is_assumed_is_said(site):
    forms = [form("OS", minutes=None), form("Lab report", kind="deadline", minutes=None), form("Wake up", kind="moment", minutes=None),
             form("Call papa", kind="moment", minutes=None)]
    got = plan(site(understand=lambda *_: forms)).json()
    assert got["assumed"] == ["OS: 1h", "Lab report: due tomorrow night and 1h", "Wake up: the time", "Call papa: 15m"]
    assert row(got, "Wake up")["start"] == at(29, 7)


def test_one_task_that_cant_be_doesnt_spoil_the_others(site):
    got = plan(site(understand=lambda *_: [form("Old", day="2026-12-20"), form("DSA")])).json()
    assert [r["title"] for r in rows(got)] == ["DSA"] and got["notes"] == ["That day has passed."]


def test_a_repeating_task_happens_once_and_the_page_says_so(site):
    got = plan(site(understand=lambda *_: [form("Gym", repeat="daily")])).json()
    assert len(rows(got)) == 1 and "The Windows app repeats them" in got["notes"][0]


def test_words_without_a_task(site):
    answer = plan(site(understand=lambda *_: []), "...")
    assert answer.status_code == 422 and "no task" in answer.json()["detail"]
    assert plan(site(), "").status_code == plan(site(), "x" * 601).status_code == 422


@pytest.mark.parametrize("error", [TimeoutError(), Refusal(500), Refusal(429), ValueError("SECRET words")])
def test_if_sarvam_fails_the_rules_take_over(site, error, caplog):
    def broken(*_):
        raise error
    got = plan(site(understand=broken)).json()
    assert {r["title"] for r in rows(got)} == {"DSA", "Gym"} and "didn't answer" in got["rules"]
    assert "SECRET" not in caplog.text and "DSA" not in caplog.text


# --- I missed this ---

def miss(client, got, title, plan=None, **more):
    return client.post("/api/missed", json={"plan": plan or got["plan"], "block": row(got, title)["block"]}, **more)


def test_a_missed_task_moves_with_a_reason(site):
    client = site(key="")
    got = plan(client).json()
    after = miss(client, got, "DSA").json()
    assert after["now"] == at(28, 16) and after["text"] == "DSA moved to 4 PM."
    assert row(after, "DSA")["start"] == at(28, 16) and row(after, "DSA")["note"] == "Moved to 4 PM: the next free time"
    assert row(after, "Gym")["start"] == at(28, 19)  # what has a fixed time stays


def test_sarvam_chooses_the_new_time_and_the_reason(site):
    def choose(planned, now, hours):
        lost = next(t for t in planned.tasks.values() if t.missed)
        return [Choice("move", lost.id, "you study better after the gym", at(28, 21))]
    client = site(understand=lambda *_: [form("DSA"), form("Gym", start="19:00")], choose=choose)
    after = miss(client, plan(client).json(), "DSA").json()
    assert after["by"] == "Sarvam 105B" and after["why"] == "you study better after the gym"
    assert any(r["title"] == "DSA" and r["start"] == at(28, 21) for r in rows(after))


def test_a_choice_that_breaks_a_rule_is_not_followed(site):
    client = site(understand=lambda *_: [form("DSA"), form("Gym", start="19:00")],
                  choose=lambda planned, now, hours: [Choice("move", next(iter(planned.tasks)), "why not", at(28, 19))])
    after = miss(client, plan(client).json(), "DSA").json()
    assert after["by"] == "ADA's rules" and row(after, "Gym")["start"] == at(28, 19)


def test_what_came_before_the_missed_task_counts_as_done(site):
    client = site(key="")
    got = plan(client, "DSA 1 hour, OS 1 hour, gym 9 pm").json()
    first, second = sorted((r for r in rows(got) if r["title"] in ("DSA", "OS")), key=lambda r: r["start"])
    after = miss(client, got, second["title"]).json()
    assert row(after, first["title"])["status"] == "done"


def test_a_missed_moment_isnt_moved(site):
    client = site(key="")
    after = miss(client, plan(client, "Call mom at 9 pm").json(), "Call mom").json()
    assert after["text"] == "Call mom missed." and row(after, "Call mom")["status"] == "missed"


def test_missing_it_again_and_again_ends_with_a_question(site):
    client = site(key="")
    after = plan(client, "DSA 1 hour").json()
    for _ in range(4):
        live = next(r for r in rows(after) if r["block"] and r["status"] in ("now", "moved", "upcoming"))
        after = client.post("/api/missed", json={"plan": after["plan"], "block": live["block"]}).json()
    assert row(after, "DSA")["status"] == "decide"


def test_a_block_that_is_gone(site):
    client = site(key="")
    got = plan(client).json()
    after = miss(client, got, "DSA").json()
    assert miss(client, got, "DSA", plan=after["plan"]).status_code == 422


# --- Visitors can send anything ---

@pytest.mark.parametrize("where, value", [
    (("now",), 1e300), (("now",), "inf"), (("tasks", 0, "day"), "2026-02-31"), (("tasks", 0, "minutes"), 10**9),
    (("tasks", 0, "start"), 5), (("tasks", 0, "id"), "<script>"), (("tasks", 0, "title"), "x" * 5000), (("tasks", 0, "state"), "odd"),
    (("blocks", 0, "end"), 4e9), (("blocks", 0, "task"), "0" * 12), (("tasks", 0, "due"), NOW + 90 * 366 * 86400), (("tasks",), [])])
def test_a_plan_that_was_tampered_with_is_refused(site, where, value):
    client = site(key="")
    got = plan(client).json()
    sent = copy.deepcopy(got["plan"])
    part = sent
    for step in where[:-1]:
        part = part[step]
    part[where[-1]] = value
    body = json.dumps({"plan": sent, "block": row(got, "DSA")["block"]}).encode()
    assert client.post("/api/missed", content=body, headers={"content-type": "application/json"}).status_code == 422


def test_too_much_at_once(site):
    client = site(key="")
    assert client.post("/api/plan", content=b"x" * 200_000).status_code == 413
    assert client.post("/api/plan", content=iter([b"{}"])).status_code == 413  # no length given


def test_too_many_tasks_are_cut(site):
    got = plan(site(understand=lambda *_: [form(f"Task {n}", minutes=30) for n in range(20)])).json()
    assert len(got["plan"]["tasks"]) == trial.MOST_TASKS and "first 12" in got["notes"][0]


# --- Limits ---

def test_each_visitor_has_a_limit_and_then_the_rules_do_it(site):
    asked = []
    client = site(understand=lambda *_: asked.append(1) or [form("DSA")], limits=cloud.Limits(asks=2, clock=lambda: NOW))
    one, two = {"headers": {"x-forwarded-for": "1.1.1.1, 10.0.0.1"}}, {"headers": {"x-forwarded-for": "2.2.2.2"}}
    said = [plan(client, **one).json()["rules"] for _ in range(3)]
    assert said[:2] == ["", ""] and "You have used today's" in said[2]
    assert plan(client, **two).json()["rules"] == "" and len(asked) == 3


def test_everybody_together_has_a_limit_until_midnight(site):
    time = [NOW]
    client = site(understand=lambda *_: [form("DSA", day="2026-12-30")], now=lambda: time[0], limits=cloud.Limits(asks_in_all=2, clock=lambda: time[0]))
    said = [plan(client, headers={"x-forwarded-for": f"1.1.1.{n}"}).json()["rules"] for n in range(3)]
    assert said[:2] == ["", ""] and "used up Sarvam for today" in said[2]
    time[0] += 86400
    assert plan(client).json()["rules"] == ""


def test_too_many_requests_are_refused(site):
    client = site(key="", limits=cloud.Limits(requests=2, clock=lambda: NOW))
    assert [plan(client).status_code for _ in range(3)] == [200, 200, 429]
    assert client.get("/").status_code == 200  # the page itself always opens


def test_when_the_credits_are_gone_sarvam_is_left_alone(site):
    asked = []

    def gone(*_):
        asked.append(1)
        raise Refusal(402)
    client = site(understand=gone)
    assert all("didn't answer" in plan(client).json()["rules"] for _ in range(3)) and len(asked) == 1


# --- The pages ---

def test_the_pages_open_and_other_sites_are_kept_out(site):
    client = site(key="")
    for path in ("/", "/style.css", "/theme.css", "/app.js", "/logo.svg", "/health"):
        answer = client.get(path)
        assert answer.status_code == 200 and "default-src 'none'" in answer.headers["content-security-policy"], path
        assert "access-control-allow-origin" not in answer.headers
    assert client.get("/docs").status_code == client.get("/../backend/server.py").status_code == 404


def test_the_key_is_nowhere_in_an_answer(site):
    client = site(key="sk_very_secret", understand=lambda *_: [form("DSA")])
    assert not any("sk_very" in client.get(p).text for p in ("/", "/app.js", "/health")) and "sk_very" not in plan(client).text


def test_it_runs_without_windows():
    """A host has Linux and only cloud/requirements.txt. This hides the rest."""
    code = """
import sys, ctypes
sys.platform = "linux"
del ctypes.WinDLL
for name in ("winreg", "pystray", "PIL", "webview", "comtypes", "winrt", "tkinter"):
    sys.modules[name] = None
import cloud.app
"""
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_only_adas_own_website_may_ask_from_another_address(site):
    client = site(understand=lambda *_: [form("DSA")])
    ask = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    for origin, may in (("https://anti-doom-app.vercel.app", True), ("https://example.com", False), ("http://anti-doom-app.vercel.app", False), ("null", False)):
        before = client.options("/api/plan", headers={"Origin": origin, **ask})
        assert (before.status_code == 200 and before.headers.get("access-control-allow-origin") == origin) is may, origin
        for answer in (plan(client, headers={"Origin": origin}), client.get("/health", headers={"Origin": origin})):
            assert (answer.headers.get("access-control-allow-origin") == origin) is may
            assert "access-control-allow-credentials" not in answer.headers


def test_the_website_can_read_why_it_was_refused(site):
    client = site(limits=cloud.Limits(requests=0))
    answer = plan(client, headers={"Origin": "https://anti-doom-app.vercel.app"})
    assert answer.status_code == 429 and answer.headers["access-control-allow-origin"] == "https://anti-doom-app.vercel.app"
