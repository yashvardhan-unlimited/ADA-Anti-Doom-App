"""What ADA guesses from the words of a new line: its type and the likely time."""
from datetime import datetime

import pytest

from backend.planner.guess import guess
from backend.planner.schedule import MOMENT, SESSION, Task
from tests.test_schedule import HOURS, SAT, SUN, t

MON = "2026-12-28"


def look(text, now="06:00", day=SAT, known=(), ai=None):
    return guess(text, day, t(SAT, now), HOURS, known, ai)


def short(text, **more):
    g = look(text, **more)
    return g["kind"], g["start"], g["minutes"], g["due"]


@pytest.mark.parametrize("text", ["wakeup", "Wake up", "wake-up yash", "waking up", "Subah uthna hai", "get up"])
def test_waking_up_is_a_start_at_seven(text):
    assert short(text) == ("moment", "07:00", None, "") and look(text)["sure"]


@pytest.mark.parametrize("text, wanted", [
    # the three examples I was given
    ("Wakeup yash", ("moment", "07:00", None, "")),
    ("study from 9 am to 3 pm", ("session", "09:00", 360, "")),
    ("finish your homework by 10 pm", ("deadline", "", 60, f"{SAT}T22:00")),
    # times in the words
    ("study 9 to 3 pm", ("session", "09:00", 360, "")),
    ("study from 9 to 3", ("session", "09:00", 360, "")),
    ("Maths class 2-4 pm", ("session", "14:00", 120, "")),
    ("Maths class 11 se 1 baje", ("session", "11:00", 120, "")),
    ("DSA 14:30 - 16:00", ("session", "14:30", 90, "")),
    ("sleep from 11 pm to 7 am", ("session", "23:00", 480, "")),
    ("DSA 5 pm for 2 hours", ("session", "17:00", 120, "")),
    ("Revise OS 45 min", ("session", "", 45, "")),
    ("DSA 1h 30m", ("session", "", 90, "")),
    ("DSA dedh ghanta", ("session", "", 90, "")),
    ("wake up at 5", ("moment", "05:00", None, "")),
    ("wake up by 6", ("moment", "06:00", None, "")),
    ("dinner at 9", ("session", "21:00", 45, "")),
    ("call mom at 5", ("moment", "17:00", None, "")),
    ("call mom raat 9 baje", ("moment", "21:00", None, "")),
    ("submit the form at 5pm", ("deadline", "", 60, f"{SAT}T17:00")),
    ("notes 6 baje tak", ("deadline", "", 60, f"{SAT}T18:00")),
    ("finish notes by noon", ("deadline", "", 60, f"{SAT}T12:00")),
    ("finish notes by midnight", ("deadline", "", 60, f"{SAT}T23:59")),
    ("assignment by tomorrow", ("deadline", "", 60, f"{SUN}T23:59")),
    ("assignment by monday 5 pm", ("deadline", "", 60, f"{MON}T17:00")),
    ("pay fees by 5 january", ("deadline", "", 60, "2027-01-05T23:59")),
    # what is usual
    ("lunch", ("session", "13:00", 45, "")),
    ("evening walk", ("session", "18:30", 30, "")),
    ("sleep", ("moment", "23:00", None, "")),
    ("homework", ("deadline", "", 60, f"{SAT}T23:59")),
    # nothing is usual, so I fill it in
    ("call Rohan", ("moment", "", None, "")),
    ("submit assignment", ("deadline", "", 60, "")),
    ("Revise OS", ("session", "", 60, "")),
])
def test_type_and_time(text, wanted):
    assert short(text) == wanted


@pytest.mark.parametrize("text", ["Read chapters 3 to 5", "Solve 40 DSA problems", "Python 3.12 notes", "100 marks paper",
                                  "Read unit 7", "Learn 5 marks questions", "Revise before exam", "Read 24"])
def test_other_numbers_are_not_times(text):
    g = look(text)
    assert (g["start"], g["due"], g["title"], g["said"]) == ("", "", text, [])


@pytest.mark.parametrize("text, title", [
    ("study from 9 am to 3 pm", "Study"), ("finish your homework by 10 pm", "Finish your homework"),
    ("assignment by monday 5 pm", "Assignment"), ("DSA tomorrow at 5 pm for 2 hours", "DSA"), ("at 5 pm", "At 5 pm"),
    ("Morning walk", "Morning walk"), ("kal subah 6 baje uthna", "Uthna"), ("wakeup", "Wakeup"),
])
def test_the_time_leaves_the_name(text, title):
    assert look(text)["title"] == title


def test_which_fields_i_said_myself():
    assert look("DSA tomorrow at 5 pm")["said"] == ["day", "start"]
    assert look("study from 9 am to 3 pm")["said"] == ["kind", "minutes", "start"]
    assert look("finish homework by 10 pm")["said"] == ["due", "kind"]
    assert look("wakeup")["said"] == []


def test_a_time_that_has_passed_means_the_next_day():
    assert look("wakeup", now="15:00")["day"] == SUN and look("wakeup")["day"] == SAT
    assert look("wakeup", now="15:00", day=MON)["day"] == MON
    assert look("homework by 2 pm", now="15:00")["due"] == f"{SUN}T14:00"
    assert look("study from 2 pm to 4 pm", now="15:00")["day"] == SAT  # it's still going on


def test_what_still_needs_an_answer():
    assert look("call Rohan")["needs"] == "start" and look("Maths class")["needs"] == "start"
    assert look("submit assignment")["needs"] == "due"
    assert look("Revise OS")["needs"] == "" and look("wakeup")["needs"] == ""


def test_the_same_words_as_before_give_the_same_line():
    known = [Task(title="wake up", kind=MOMENT, day=SAT, start=t(SAT, "05:30")),
             Task(title="Rohan project", kind=SESSION, day=SAT, minutes=90, start=t(SAT, "16:00"))]
    assert short("Wake up", known=known, now="05:00") == ("moment", "05:30", None, "")
    assert short("rohan  project", known=known) == ("session", "16:00", 90, "")
    assert short("rohan project at 8 pm", known=known) == ("session", "20:00", 90, "")
    assert look("rohan project", known=known)["sure"]


def test_words_ada_does_not_know_go_to_the_ai():
    asked = []

    def ai(title):
        asked.append(title)
        return {"kind": "moment", "time": "08:00", "minutes": None}
    assert not look("Feed the dog")["sure"] and short("Feed the dog") == ("session", "", 60, "")
    assert short("Feed the dog", ai=ai) == ("moment", "08:00", None, "") and look("Feed the dog", ai=ai)["by"] == "Sarvam 105B"
    assert short("Feed the dog at 6 pm", ai=ai) == ("moment", "18:00", None, "")  # my own time wins
    n = len(asked)
    look("wakeup", ai=ai), look("Rohan party by 5 pm", ai=ai)
    assert len(asked) == n and set(asked) == {"Feed the dog"}


def test_without_an_answer_from_the_ai_the_line_still_works():
    assert short("Feed the dog", ai=lambda title: None) == ("session", "", 60, "")


@pytest.mark.parametrize("text", ["", "   ", "at", "99:99 pm", "25 pm", "by", "31 feb", "from 0 to 0 pm", "to to to", "5" * 120, "12 am to 12 am"])
def test_odd_text_never_fails(text):
    assert look(text)["kind"] in ("moment", "session", "deadline")


@pytest.mark.parametrize("text, wanted", [
    ("class 10 to 12", ("session", "10:00", 120, "")), ("office 9-5", ("session", "09:00", 480, "")),
    ("cricket 5 to 7", ("session", "17:00", 120, "")), ("exam unit 3 to 5", ("session", "", 60, "")),
    ("drink water", ("moment", "", None, "")), ("movie at 9", ("session", "21:00", 60, ""))])
def test_more_words(text, wanted):
    assert short(text) == wanted


def test_what_i_chose_myself_wins():
    def mine(text, now="06:00", **chosen):
        g = guess(text, SAT, t(SAT, now), HOURS, mine=chosen)
        return g["kind"], g["start"], g["minutes"], g["due"], g["day"], g["needs"]
    assert mine("wakeup", kind="session") == ("session", "", 60, "", SAT, "")
    assert mine("Rohan", kind="moment") == ("moment", "", None, "", SAT, "start")
    assert mine("Rohan at 5 pm", kind="deadline") == ("deadline", "", 60, f"{SAT}T17:00", SAT, "")
    assert mine("homework by 5 pm", kind="moment") == ("moment", "17:00", None, "", SAT, "")
    assert mine("wakeup", start="06:30") == ("moment", "06:30", None, "", SAT, "")
    assert mine("wakeup", now="15:00", start="06:30")[4] == SUN and mine("wakeup", now="15:00", start="16:00")[4] == SAT
    assert mine("DSA", now="15:00", start="14:00", minutes=120)[4] == SAT  # still going on
    assert guess("Rohan", SAT, t(SAT, "06:00"), HOURS, mine={"kind": "moment"})["sure"]


def test_fields_i_filled_in_decide_the_type_too():
    def mine(text, **chosen):
        g = guess(text, SAT, t(SAT, "06:00"), HOURS, mine=chosen)
        return g["kind"], g["start"], g["minutes"], g["due"], g["needs"]
    assert mine("homework", start="17:00") == ("session", "17:00", 60, "", "")
    assert mine("wakeup", start="06:30", minutes=30) == ("session", "06:30", 30, "", "")
    assert mine("DSA", due=True)[0] == "deadline" and mine("DSA", due=True, start="17:00")[:2] == ("session", "17:00")
    assert mine("DSA", due=True, kind="session")[0] == "session"


TUE, WED = "2026-12-29", "2026-12-23"


@pytest.mark.parametrize("text, now, wanted", [
    # SAT is 26 December 2026
    ("Revise OS in 2 days", "09:00", ("Revise OS", "session", MON, "", 60, "")),
    ("Revise OS 2 din mein", "09:00", ("Revise OS", "session", MON, "", 60, "")),
    ("OS 2 din me", "09:00", ("OS", "session", MON, "", 60, "")),
    ("Teen din baad cricket at 5", "09:00", ("Cricket", "session", TUE, "17:00", 60, "")),
    ("Exam in a week 10 am", "09:00", ("Exam", "session", "2027-01-02", "10:00", 60, "")),
    ("Submit the lab report in 2 days", "09:00", ("Submit the lab report", "deadline", SAT, "", 60, f"{MON}T23:59")),
    ("Assignment 2 din mein submit karna hai", "09:00", ("Assignment submit karna hai", "deadline", SAT, "", 60, f"{MON}T23:59")),
    ("Call Mom in 3 hours", "09:00", ("Call Mom", "moment", SAT, "12:00", None, "")),
    ("Call Mom in 3 hours", "23:00", ("Call Mom", "moment", SUN, "02:00", None, "")),
    ("DSA in 30 minutes for 2 hours", "09:01", ("DSA", "session", SAT, "09:35", 120, "")),
    ("DSA 3 ghante mein", "09:00", ("DSA", "session", SAT, "12:00", 60, "")),
    ("DSA in half an hour", "09:00", ("DSA", "session", SAT, "09:30", 60, "")),
    ("DSA in an hour", "09:00", ("DSA", "session", SAT, "10:00", 60, "")),
    ("Finish notes in 3 hours", "09:00", ("Finish notes", "deadline", SAT, "", 60, f"{SAT}T12:00")),
    ("Finish notes in 3 hours", "23:00", ("Finish notes", "deadline", SAT, "", 60, f"{SUN}T02:00")),
    # "next" is the week that begins on the coming Monday
    ("Test next Monday 11 am", "09:00", ("Test", "session", MON, "11:00", 60, "")),
    ("Test next friday 11 am", "09:00", ("Test", "session", "2027-01-01", "11:00", 60, "")),
    ("DSA 3 hours", "09:00", ("DSA", "session", SAT, "", 180, "")),   # that is only a length
    ("Day 2 of DSA", "09:00", ("Day 2 of DSA", "session", SAT, "", 60, "")),
])
def test_how_far_away_it_is(text, now, wanted):
    g = look(text, now)
    assert (g["title"], g["kind"], g["day"], g["start"], g["minutes"], g["due"]) == wanted


@pytest.mark.parametrize("text, day", [("Test next Monday 11 am", MON), ("Test next Friday 11 am", "2027-01-01"),
                                       ("Test on Friday 11 am", "2026-12-25"), ("Test this Friday 11 am", "2026-12-25")])
def test_next_friday_is_not_this_friday(text, day):
    assert guess(text, WED, t(WED, "09:00"), HOURS)["day"] == day
