"""Goals for the week and the month, and things to keep in mind."""
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from backend.goals import Goals
from backend.server import create_app
from backend.store import Store

SAT, SUN, NEXT_MON = "2026-12-26", "2026-12-27", "2026-12-28"
ADA = {"X-ADA-Client": "t"}


@pytest.fixture
def goals(tmp_path):
    made = Goals(Store(tmp_path), clock=lambda: made.now)
    made.now = datetime(2026, 12, 26, 10).timestamp()
    return made


def move_to(goals, day, hour=10):
    goals.now = datetime(*map(int, day.split("-")), hour).timestamp()


def texts(goals, day, kind="week"):
    return [g["text"] for g in goals.look(date.fromisoformat(day))[kind]]


def add(goals, kind, text, day=SAT):
    return goals.add(kind, text, date.fromisoformat(day))


def test_a_goal_belongs_to_its_week_or_month(goals):
    add(goals, "week", "Finish the DSA sheet")
    add(goals, "month", "Ship ADA")
    assert texts(goals, "2026-12-21") == texts(goals, SUN) == ["Finish the DSA sheet"]
    assert texts(goals, "2026-12-20") == texts(goals, NEXT_MON) == []
    assert texts(goals, "2026-12-01", "month") == ["Ship ADA"]
    assert texts(goals, "2027-01-01", "month") == []


def test_i_can_plan_next_week_already(goals):
    add(goals, "week", "Start OS", NEXT_MON)
    assert texts(goals, SAT) == [] and texts(goals, NEXT_MON) == ["Start OS"]


def test_an_open_goal_comes_along_and_says_since_when(goals):
    goal = add(goals, "week", "Finish the DSA sheet")
    assert goals.look(date.fromisoformat(SAT))["week"][0]["since"] == ""
    move_to(goals, NEXT_MON)
    assert goals.look(date.fromisoformat(NEXT_MON))["week"][0]["since"] == SAT
    goals.change(goal, done=True)
    assert texts(goals, NEXT_MON) == ["Finish the DSA sheet"]  # struck through this week
    move_to(goals, "2027-01-04")
    assert texts(goals, "2027-01-04") == [] and texts(goals, NEXT_MON) == ["Finish the DSA sheet"]


def test_things_to_keep_in_mind_stay_until_they_are_done(goals):
    thing = add(goals, "mind", "Lab file is with Rohan")
    move_to(goals, "2027-02-10")
    assert texts(goals, "2027-02-10", "mind") == ["Lab file is with Rohan"]
    goals.change(thing, done=True)
    assert texts(goals, "2027-02-10", "mind") == ["Lab file is with Rohan"]
    assert texts(goals, "2027-02-11", "mind") == []
    goals.change(thing, done=False)
    assert texts(goals, "2027-02-11", "mind") == ["Lab file is with Rohan"]


def test_change_and_remove(goals):
    goal = add(goals, "week", "DSA")
    goals.change(goal, text="DSA sheet")
    assert texts(goals, SAT) == ["DSA sheet"]
    goals.remove(goal)
    assert texts(goals, SAT) == []


def test_reminds_me_once_a_day_of_what_is_open(goals):
    assert goals.reminder() is None  # nothing to say
    for text in ("One", "Two", "Three"):
        add(goals, "week", text)
    add(goals, "mind", "Lab file is with Rohan")
    goals.change(add(goals, "month", "Done already"), done=True)
    assert goals.reminder() == "This week: One, Two and 1 more\nKeep in mind: Lab file is with Rohan"
    assert goals.reminder() is None
    move_to(goals, SUN, 2)
    assert goals.reminder() is None  # still last night for me
    move_to(goals, SUN, 8)
    assert goals.reminder().startswith("This week: One, Two")


def test_the_api(tmp_path):
    page = TestClient(create_app(Store(tmp_path)), base_url="http://127.0.0.1", headers=ADA)
    goal = page.post("/api/goals", json={"kind": "week", "text": "  DSA   sheet ", "day": SAT}).json()["id"]
    assert page.get(f"/api/goals?day={SAT}").json()["week"][0]["text"] == "DSA sheet"
    assert page.put(f"/api/goals/{goal}", json={"done": True}).status_code == 200
    assert page.delete(f"/api/goals/{goal}").status_code == 200
    assert page.delete(f"/api/goals/{goal}").status_code == 404
    for wrong in ({"kind": "week", "text": "  ", "day": SAT}, {"kind": "year", "text": "a", "day": SAT},
                  {"kind": "week", "text": "a" * 201, "day": SAT}, {"kind": "week", "text": "a", "day": "0002-01-01"}):
        assert page.post("/api/goals", json=wrong).status_code == 422
    assert TestClient(create_app(Store(tmp_path / "b")), base_url="http://127.0.0.1").get("/api/goals").status_code == 403


def test_deleting_my_data_deletes_goals(tmp_path):
    store = Store(tmp_path)
    goals = Goals(store)
    goals.add("mind", "Secret", date.today())
    store.forget()
    assert goals.look()["mind"] == []
