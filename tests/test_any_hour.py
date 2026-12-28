"""A plan has to make sense at any hour, on the website and in the app, from ADA's own rules and from Sarvam 105B (a pretend one)."""
import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.planner.guess import follows, guess
from backend.planner.planner import Planner
from backend.planner.schedule import Hours, day_of, free_time
from backend.sarvam import planner_llm as llm
from backend.server import create_app
from backend.store import Store
from cloud import app as cloud
from tests.test_plan_api import ADA
from tests.test_planner_llm import model  # the pretend client

ROOT = Path(__file__).parents[1]
HOURS = {"8 AM": (8, 0), "1 PM": (13, 0), "7:55 PM": (19, 55), "11:30 PM": (23, 30)}
TODAY, TOMORROW, LATER = "2026-12-28", "2026-12-29", "2026-12-30"  # a Monday
at = lambda day, clock: datetime.fromisoformat(f"{day}T{clock}").timestamp()
now_of = lambda hour: datetime(2026, 12, 28, *HOURS[hour]).timestamp()
BUG = "Aaj DSA padhna hai 2 ghante, phir gym 7 baje. Kal 5 baje tak lab report submit karni hai"
task = lambda title, kind="session", **more: {"title": title, "kind": kind, **more}
LAB = task("Lab report", "deadline", due_day=TOMORROW, due_time="17:00")


def examples(now):
    """The two examples that the website shows when a clock in India says this. GitHub's computers have another time than mine."""
    india = datetime.fromtimestamp(now).replace(tzinfo=timezone(timedelta(hours=5.5)))
    run = subprocess.run([shutil.which("node"), "-e", "process.stdout.write(JSON.stringify(require('./web/examples.js').examples(+process.argv[1])))",
                          str(int(india.timestamp() * 1000))], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def said_by_105b(text):
    """What 105B answers to an example. It puts a time that has passed on the day that was said."""
    first = TOMORROW if re.match("Kal|Tomorrow", text) else TODAY
    if "DSA" in text:
        due = LATER if "Parso" in text else TOMORROW
        return [task("DSA", day=first, minutes=120), task("Gym", day=first, start="19:00"), task("Lab report", "deadline", due_day=due, due_time="17:00")]
    return [task("Revise maths", day=first, minutes=90), task("Watch the OS lecture", day=first), task("Dinner", day=first, start="20:30"),
            task("Call mom", "moment", day=first, start="21:30")]


@pytest.fixture
def ask(monkeypatch, model):
    """ask(text, now, tasks): the website's answer. With tasks, 105B gives them. Without, ADA's own rules read the words."""
    def make(text, now, tasks=None):
        monkeypatch.setenv("SARVAM_API_KEY", "test" if tasks else "")
        model.replies = [json.dumps({"tasks": tasks})] if tasks else []
        client = TestClient(cloud.create_app(cloud.Limits(clock=lambda: now), clock=lambda: now))
        got = client.post("/api/plan", json={"text": text}).json()
        assert got["by"] == ("Sarvam 105B" if tasks else "ADA's rules")
        return got
    return make


rows = lambda got: [r for day in got["days"] for r in day["rows"]]
row = lambda got, word: next(r for r in rows(got) if word.lower() in r["title"].lower())


def sensible(got, now):
    """Nothing has begun before now, nothing overlaps, everything has a place, and work is in the free hours and before its deadline."""
    hours = Hours()
    assert rows(got) and all(r["block"] and r["start"] >= now for r in rows(got)), rows(got)
    timed = sorted((r["start"], r["end"]) for r in rows(got) if r["end"])
    assert all(b >= a_end for (_, a_end), (b, _) in zip(timed, timed[1:]))
    for start, end in timed:
        first, last = free_time(day_of(start, hours), hours)
        assert first <= start and end <= last
    due = {t["id"]: t["due"] for t in got["plan"]["tasks"] if t["due"]}
    assert all(r["end"] <= due[r["task"]] for r in rows(got) if r["task"] in due)


@pytest.mark.parametrize("by", ["rules", "105B"])
@pytest.mark.parametrize("hour", HOURS)
def test_every_example_of_the_website_makes_sense_at_any_hour(ask, hour, by):
    now = now_of(hour)
    for text in examples(now):
        got = ask(text, now, said_by_105b(text) if by == "105B" else None)
        sensible(got, now)
        assert got["passed"] == []  # the example itself never asks for a time that is over
        if "DSA" in text:
            dsa, gym = row(got, "DSA"), row(got, "Gym")
            assert dsa["end"] <= gym["start"] and gym["start"] - dsa["end"] < 86400 and day_of(dsa["start"], Hours()) == day_of(gym["start"], Hours())
        else:
            assert row(got, "maths")["end"] <= row(got, "lecture")["start"] < row(got, "Dinner")["start"] < row(got, "mom")["start"]


@pytest.mark.parametrize("hour", range(24))
def test_the_examples_make_sense_in_every_single_hour(ask, hour):
    for minute in (0, 29, 59):
        now = datetime(2026, 12, 28, hour, minute).timestamp()
        for text in examples(now):
            sensible(ask(text, now), now)


@pytest.mark.parametrize("by", ["rules", "105B"])
@pytest.mark.parametrize("hour, gym", [("8 AM", TODAY), ("1 PM", TODAY), ("7:55 PM", TOMORROW), ("11:30 PM", TOMORROW)])
def test_a_time_that_has_passed_is_said_and_moves_to_the_next_day(ask, hour, gym, by):
    now = now_of(hour)
    got = ask(BUG, now, [task("DSA", day=TODAY, minutes=120), task("Gym", day=TODAY, start="19:00"), LAB] if by == "105B" else None)
    sensible(got, now)
    assert row(got, "Gym")["start"] == at(gym, "19:00")
    assert row(got, "DSA")["end"] <= row(got, "Gym")["start"]  # DSA, then gym
    assert got["passed"] == ([] if gym == TODAY else ["Gym: 7 PM has passed today, so ADA suggests tomorrow at 7 PM."])


@pytest.mark.parametrize("text, tasks", [
    ("gym at 7 pm today", [task("Gym", day=TODAY, start="19:00")]),
    ("gym 7 baje 1 ghanta", [task("Gym", start="19:00", minutes=60)])])
@pytest.mark.parametrize("by", ["rules", "105B"])
def test_a_start_one_hour_ago_isnt_now(ask, text, tasks, by):
    got = ask(text, now_of("7:55 PM"), tasks if by == "105B" else None)
    assert row(got, "Gym")["start"] == at(TOMORROW, "19:00") and len(got["passed"]) == 1


@pytest.mark.parametrize("by", ["rules", "105B"])
def test_a_due_time_that_has_passed_is_said_too(ask, by):
    got = ask("submit report by 5 pm today", now_of("7:55 PM"), [task("Report", "deadline", due_day=TODAY, due_time="17:00")] if by == "105B" else None)
    assert got["passed"] == [f"{row(got, 'report')['title']}: 5 PM has passed today, so ADA suggests tomorrow at 5 PM."]
    assert got["plan"]["tasks"][0]["due"] == at(TOMORROW, "17:00")


def test_a_lecture_that_is_going_on_stays_now():
    got = guess("class 10 to 12", TODAY, at(TODAY, "11:00"), Hours())
    assert (got["day"], got["start"], got["passed"]) == (TODAY, "10:00", "")


def test_a_usual_time_that_has_passed_isnt_now_either():
    assert guess("gym", TODAY, at(TODAY, "18:30"), Hours())["start"] == ""  # ADA finds a free time today
    assert guess("gym", TODAY, at(TODAY, "17:30"), Hours())["start"] == "18:00"


# --- A, then B ---

@pytest.mark.parametrize("text, titles, wanted", [
    ("DSA phir gym", ["DSA", "Gym"], [False, True]), ("DSA, gym", ["DSA", "Gym"], [False, False]),
    ("gym 7 baje, uske baad DSA. Kal maths", ["Gym", "DSA", "Maths"], [False, True, False]),
    ("Study maths and then watch the lecture after that dinner", ["Study maths", "Watch the lecture", "Dinner"], [False, True, True]),
    ("पहले गणित फिर जिम", ["गणित", "जिम"], [False, True]), ("DSA phir se", ["DSA"], [False]),
    ("maths phir gym", ["Something else", "Gym"], [False, False]), ("", [], [])])
def test_what_comes_after_what(text, titles, wanted):
    assert follows(text, titles) == wanted


@pytest.mark.parametrize("by", ["rules", "105B"])
@pytest.mark.parametrize("hour, text, tasks", [
    ("1 PM", "gym 7 baje, phir DSA 2 ghante", [task("Gym", start="19:00"), task("DSA", minutes=120)]),
    ("7:55 PM", "gym 7 baje, phir DSA 2 ghante", [task("Gym", start="19:00"), task("DSA", minutes=120)]),
    ("7:55 PM", "gym 4 ghante phir DSA 1 ghanta", [task("Gym", minutes=240), task("DSA", minutes=60)]),
    ("1 PM", "kal gym 2 ghante phir DSA 1 ghanta", [task("Gym", day=TOMORROW, minutes=120), task("DSA", minutes=60)]),
    ("1 PM", "DSA 4 ghante, notes 90 minutes, phir gym 7 baje", [task("DSA", minutes=240), task("Notes", minutes=90), task("Gym", start="19:00")])])
def test_a_then_b_keeps_the_order_if_the_times_allow_it(ask, hour, text, tasks, by):
    now = now_of(hour)
    got = ask(text, now, tasks if by == "105B" else None)
    first, second = ("Notes", "Gym") if "notes" in text else ("Gym", "DSA")
    sensible(got, now)
    assert row(got, first)["end"] <= row(got, second)["start"], [(r["title"], datetime.fromtimestamp(r["start"])) for r in rows(got)]


def test_a_then_b_gives_way_to_times_that_dont_allow_it(ask):
    got = ask("DSA 2 ghante, phir gym 7 baje", at(TODAY, "18:00"))
    assert row(got, "Gym")["start"] == at(TODAY, "19:00") and row(got, "DSA")["start"] == at(TODAY, "20:10")


def test_missing_the_first_leaves_the_order_of_the_rest(ask):
    """The browser sends the plan back, and what ADA knows about it has to survive that."""
    now = now_of("1 PM")
    got = ask("gym 7 baje, phir DSA 2 ghante", now)
    client = TestClient(cloud.create_app(cloud.Limits(clock=lambda: now), clock=lambda: now))
    after = client.post("/api/missed", json={"plan": got["plan"], "block": row(got, "Gym")["block"]})
    assert after.status_code == 200 and next(t for t in after.json()["plan"]["tasks"] if "DSA" in t["title"])["not_before"] == at(TODAY, "20:00")


# --- The Windows app ---

@pytest.fixture
def app(tmp_path, monkeypatch, model):
    """app(now) -> its API, with a pretend clock, an empty data folder and the pretend 105B."""
    def make(now):
        monkeypatch.setattr("backend.sarvam.read_key", lambda: "test")
        store = Store(tmp_path)
        return TestClient(create_app(store, planner=Planner(store, clock=lambda: now, run=lambda job, *a: job(*a)),
                                     understand=lambda text, day=None: llm.understand(text, now, day)), base_url="http://127.0.0.1:8765", headers=ADA)
    return make


def saved(client, day):
    return [r for r in client.get(f"/api/plan?day={day}").json()["rows"] if not r.get("free")]


@pytest.mark.parametrize("hour, gym", [("8 AM", TODAY), ("1 PM", TODAY), ("7:55 PM", TOMORROW), ("11:30 PM", TOMORROW)])
def test_the_app_plans_the_same_words_with_105b(app, model, hour, gym):
    now = now_of(hour)
    client = app(now)
    model.replies = [json.dumps({"tasks": [task("DSA", day=TODAY, minutes=120), task("Gym", day=TODAY, start="19:00"), LAB]})]
    drafts = client.post("/api/understand", json={"text": BUG}).json()["tasks"]
    assert [bool(d["passed"]) for d in drafts] == [False, gym == TOMORROW, False] and [d["then"] for d in drafts] == [False, True, False]
    drafts[1]["minutes"] = drafts[2]["minutes"] = 60  # what I didn't say, the app asks for
    assert client.post("/api/tasks", json={"tasks": drafts}).status_code == 200
    found = {r["title"]: r for r in saved(client, TODAY) + saved(client, TOMORROW)}
    assert found["Gym"]["start"] == at(gym, "19:00") and found["DSA"]["end"] <= found["Gym"]["start"]
    assert all(r["start"] >= now and r["status"] == "upcoming" or r["start"] == now for r in found.values())


@pytest.mark.parametrize("hour, day", [("8 AM", TODAY), ("1 PM", TODAY), ("7:55 PM", TOMORROW), ("11:30 PM", TOMORROW)])
def test_a_line_of_the_sheet_doesnt_begin_in_the_past(app, hour, day):
    for words in ("gym 7 baje", "gym at 7 pm today"):
        got = app(now_of(hour)).post("/api/guess", json={"title": words, "day": TODAY}).json()
        assert (got["day"], got["start"], bool(got["passed"])) == (day, "19:00", day == TOMORROW)


def test_the_app_keeps_a_then_b(app):
    client = app(now_of("1 PM"))
    client.post("/api/tasks", json={"tasks": [{"title": "Gym", "day": TODAY, "start": "19:00", "minutes": 60},
                                              {"title": "DSA", "day": TODAY, "minutes": 60, "then": True}, {"title": "Notes", "day": TODAY, "minutes": 60}]})
    assert [(r["title"], r["start"]) for r in saved(client, TODAY)] == [
        ("Notes", at(TODAY, "13:00")), ("Gym", at(TODAY, "19:00")), ("DSA", at(TODAY, "20:10"))]


def test_a_then_b_never_pushes_out_what_i_planned_before(app):
    client = app(now_of("1 PM"))
    client.post("/api/tasks", json={"tasks": [{"title": "Maths", "day": TODAY, "minutes": 300}]})
    client.post("/api/tasks", json={"tasks": [{"title": "DSA", "day": TODAY, "minutes": 120}, {"title": "Gym", "day": TODAY, "start": "19:00", "minutes": 60, "then": True}]})
    assert [(r["title"], r["start"]) for r in saved(client, TODAY)] == [
        ("Maths", at(TODAY, "13:00")), ("Gym", at(TODAY, "19:00")), ("DSA", at(TODAY, "20:10"))]
