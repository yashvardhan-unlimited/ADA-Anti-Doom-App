from datetime import datetime

import pytest


from backend.alarms import Alarms
from backend.focus.screen import Screen
from backend.focus.tracker import Tracker
from backend.goals import Goals
from backend.pet_talk import Helper, read
from backend.planner.planner import Planner
from backend.store import Store

NOON = datetime(2026, 3, 4, 12, 0).timestamp()  # a Wednesday


@pytest.mark.parametrize("text, want", [
    ("start studying", ("study", "")), ("Start focus session", ("study", "")), ("stop studying", ("stop", "")), ("padhai shuru", ("study", "")),
    ("open alarms", ("open", "alarms")), ("show screen time", ("open", "screen")), ("open settings", ("open", "settings")), ("open voices", ("open", "voices")), ("open ada", ("open", "plan")),
    ("alarm 6:30 am", ("alarm", "6:30 am")), ("set an alarm for 7 pm gym", ("alarm", "for 7 pm gym")), ("wake me up at 6", ("alarm", "wake up at 6")),
    ("done gym", ("done", "gym")), ("I finished the lab report", ("done", "the lab report")), ("gym done", ("done", "gym")), ("gym ho gaya", ("done", "gym")),
    ("delete gym", ("delete", "gym")), ("undo", ("undo", "")), ("what's next?", ("next", "")), ("aage kya hai", ("next", "")),
    ("screen time", ("time", "")), ("how many scrolls left", ("scrolls", "")), ("goal finish 40 DSA problems", ("goal week", "finish 40 DSA problems")),
    ("monthly goal: read 2 papers", ("goal month", "read 2 papers")), ("remember lab file is with Rohan", ("goal mind", "lab file is with Rohan")),
    ("hide", ("hide", "")), ("help", ("help", ""))])
def test_what_i_mean(text, want):
    assert read(text) == want


@pytest.mark.parametrize("text", ["gym 6 pm", "finish your homework by 10 pm", "complete assignment tomorrow", "study from 9 am to 3 pm",
                                  "start project report", "open day speech", "delete duplicates in the csv", "wake up", "call Rohan at 5 pm",
                                  "undone chores", "help Rohan with maths", "next.js tutorial", "stop smoking talk"])
def test_everything_else_is_a_task(text):
    assert read(text)[0] in ("add", "delete")  # delete only works if there is such a task
    assert read(text)[0] == "add" or text.startswith("delete")


@pytest.fixture
def helper(tmp_path):
    store, clock = Store(tmp_path), lambda: NOON
    tracker = Tracker(store)
    planner = Planner(store, tracker, clock=clock, run=lambda *a: None)
    helper = Helper(planner, Alarms(store, sound=lambda *a, **k: None, clock=clock), Goals(store, clock), tracker, Screen(store),
                    scrolls=lambda: "2 scrolls left", kind_of=None, clock=clock)
    helper.titles = lambda: [r["title"] for r in helper.coming()]
    return helper


def test_a_task_goes_into_the_timetable_and_undo_takes_it_out(helper):
    said = helper.do("gym 6 pm")
    assert said.text == "Added Gym: 6 PM." and helper.titles() == ["Gym"]
    helper.do("undo")
    assert helper.titles() == []


def test_a_task_that_needs_a_time_is_not_saved_and_can_be_completed(helper):
    said = helper.do("call Rohan")
    assert "time" in said.text and said.again == "Call Rohan at " and helper.titles() == []
    helper.do(said.again + "5 pm")
    assert helper.titles() == ["Call Rohan"]


def test_done_finds_the_task_by_a_part_of_its_name(helper):
    helper.do("DSA binary search 2 pm")
    helper.do("gym 6 pm")
    assert helper.do("done binary search").text == "DSA binary search done."
    assert helper.titles() == ["Gym"]
    assert "can't find" in helper.do("done painting").text


def test_done_never_guesses_between_two(helper):
    helper.do("DSA arrays 2 pm")
    helper.do("DSA graphs 4 pm")
    said = helper.do("done dsa")
    assert "DSA arrays" in said.text and "DSA graphs" in said.text and len(helper.titles()) == 2


def test_delete_something_that_is_not_a_task_adds_it(helper):
    helper.do("delete duplicates in the csv")
    assert helper.titles() == ["Delete duplicates in the csv"]


def test_an_alarm(helper):
    assert helper.do("alarm 6:30 am").text == "Alarm set: tomorrow 6:30 AM."
    assert helper.do("alarm for gym at 5 pm every day").text == "Alarm set: Gym, every day at 5 PM."
    first, second = helper.alarms.all()[1], helper.alarms.all()[0]
    assert (first["time"], first["days"]) == ("17:00", list(range(7))) or (second["time"], second["days"]) == ("17:00", list(range(7)))
    assert "What time" in helper.do("set an alarm").text and len(helper.alarms.all()) == 2


def test_an_alarm_on_a_later_day_is_not_set_for_the_wrong_one(helper):
    said = helper.do("alarm at 6 am on saturday")
    assert "tomorrow" in said.text and helper.alarms.all() == []


def test_studying_goals_and_answers(helper):
    assert helper.do("start studying").text and helper.tracker.session
    assert helper.do("stop studying").text and not helper.tracker.session
    helper.do("remember lab file is with Rohan")
    assert helper.goals.look()["mind"][0]["text"] == "lab file is with Rohan"
    assert helper.do("scrolls left").text == "2 scrolls left"
    assert helper.do("what's next").text == "Nothing is planned."
    helper.do("gym 6 pm")
    assert "Gym, 6 PM" in helper.do("what's next").text
    assert helper.do("open alarms").page == "alarms"


def test_a_refusal_is_an_answer_and_not_an_error(helper):
    helper.do("wake up at 8 pm")
    assert helper.do("undo").text and "undo" in helper.do("undo").text.lower()
    assert helper.do("   ").text


def test_sarvam_is_asked_only_for_words_that_ada_does_not_know(helper, monkeypatch):
    asked = []
    helper.kind_of = lambda title: asked.append(title) or {"kind": "session", "time": "", "minutes": 45}
    helper.do("gym 6 pm")
    helper.do("quidditch tryouts 5 pm")
    assert asked == ["Quidditch tryouts"]


def test_it_works_when_sarvam_does_not(helper):
    def broken(title):
        raise TimeoutError
    helper.kind_of = broken
    helper.do("quidditch tryouts 5 pm")
    assert helper.titles() == ["Quidditch tryouts"]
