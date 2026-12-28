"""Sarvam 105B with a pretend client: no live calls here."""
import json
from datetime import date
from datetime import datetime, timedelta
from types import SimpleNamespace as Fake

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.planner.rearrange import miss, rearrange
from backend.planner.schedule import MOMENT, Task
from backend.sarvam import planner_llm as llm
from backend.sarvam import who
from backend.sarvam.meter import Meter
from backend.server import create_app
from backend.store import Store
from tests.test_schedule import HOURS, SAT, SUN, deadline, plan_of, session, t, times

NOW = t(SAT, "16:20")


@pytest.fixture
def model(monkeypatch):
    """model.replies = what it answers, one after the other. model.asked = what it was sent."""
    fake = Fake(replies=[], asked=[])

    def completions_v2(**request):
        fake.asked.append(request)
        reply = fake.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        text, calls = (reply, None) if isinstance(reply, str) or reply is None else (None, [
            Fake(function=Fake(name=name, arguments=json.dumps(given))) for name, given in reply])
        return Fake(choices=[Fake(message=Fake(content=text, tool_calls=calls))])
    monkeypatch.setattr(llm, "client", lambda: Fake(chat=Fake(completions_v2=completions_v2)))
    return fake


def refused(status):
    error = RuntimeError("the key is in here")
    error.status_code = status
    return error


def tasks(*items):
    return json.dumps({"tasks": list(items)})


def test_a_plan_in_hinglish_becomes_forms_with_blanks_for_what_i_didnt_say(model):
    model.replies = ["```json\n" + tasks(
        {"title": "notes", "kind": "deadline", "due_day": SUN, "due_time": "18:00", "priority": "high", "minutes": None},
        {"title": "DSA", "kind": "session", "day": SAT, "start": None, "minutes": 0}) + "\n```"]
    notes, dsa = llm.understand("Kal 6 baje tak notes complete karne hai, high priority. Aaj DSA", NOW)
    assert notes["title"] == "Notes"
    assert (notes["due"], notes["priority"], notes["minutes"]) == (f"{SUN}T18:00", "high", None)
    assert (dsa["day"], dsa["start"], dsa["minutes"], dsa["priority"]) == (SAT, "", None, "medium")
    asked = model.asked[0]
    assert "Saturday, 2026-12-26, 16:20, time zone UTC" in asked["messages"][1]["content"]
    assert asked["model"] == "sarvam-105b" and asked["request_options"]["timeout_in_seconds"] <= 20
    assert asked["reasoning_effort"] == "none"


@pytest.mark.parametrize("given, day", [
    ({"day": SAT, "start": "07:00"}, SUN),            # that time has passed today
    ({"day": SAT, "start": "19:00"}, SAT),
    ({"day": "2020-12-27", "start": "07:00"}, SUN),   # the model got the year wrong
    ({"day": "2026-12-25"}, SAT), ({"day": None}, SAT), ({"day": ""}, SAT)])
def test_plans_are_never_about_the_past(model, given, day):
    model.replies = [tasks({"title": "Uthna", "kind": "moment", **given})]
    assert llm.understand("x", NOW)[0]["day"] == day


def test_a_due_day_without_a_time_lasts_until_the_end_of_the_day(model):
    model.replies = [tasks({"title": "Notes", "kind": "deadline", "due_day": SUN})]
    assert llm.understand("x", NOW)[0]["due"] == f"{SUN}T23:59"


def test_words_without_a_day_are_about_the_day_i_am_planning(model):
    monday = date(2026, 12, 28)
    model.replies = [tasks({"title": "OS", "kind": "session"}, {"title": "Gym", "kind": "session", "day": SUN})]
    assert [task["day"] for task in llm.understand("OS", NOW, monday)] == ["2026-12-28", SUN]
    rules = model.asked[0]["messages"][0]["content"]
    assert "No day said means that day" in rules and "2026-12-28" in rules and "No day said means today" not in rules


def test_a_bad_reply_is_tried_once_more(model):
    model.replies = [None, tasks({"title": "DSA", "kind": "session"})]
    assert llm.understand("DSA", NOW)[0]["title"] == "DSA" and len(model.asked) == 2


@pytest.mark.parametrize("reply", ["", "I am a poem", "{", tasks({"title": "DSA", "kind": "nap"}), tasks({"kind": "session"})])
def test_bad_replies_from_both_models_are_an_error(model, reply):
    model.replies = [reply, reply, reply]
    with pytest.raises(ValueError):
        llm.understand("DSA", NOW)
    assert models(model) == ["sarvam-105b", "sarvam-105b", "gemma4"]


# --- The backup from Token Factory ---

DSA = tasks({"title": "DSA", "kind": "session"})
models = lambda model: [request["model"] for request in model.asked]


def test_the_backup_gets_no_word_about_thinking(model):
    """Gemma 4 only knows low, high and max. "none" is for 105B, and leaving it out means the same for Gemma."""
    model.replies = [refused(503), DSA]
    assert who(llm.understand("DSA", NOW)) == "Gemma 4"
    assert model.asked[0]["reasoning_effort"] == "none" and "reasoning_effort" not in model.asked[1]


def test_105b_answers_for_itself(model):
    model.replies = [DSA]
    assert who(llm.understand("DSA", NOW)) == "Sarvam 105B" and models(model) == ["sarvam-105b"]


@pytest.mark.parametrize("trouble", [TimeoutError(), httpx.ReadTimeout("slow"), httpx.RemoteProtocolError("cut off"), refused(500), refused(503)])
def test_if_105b_is_down_gemma_is_asked_once(model, trouble):
    model.replies = [trouble, DSA]
    found = llm.understand("DSA", NOW)
    assert found[0]["title"] == "DSA" and who(found) == "Gemma 4" and models(model) == ["sarvam-105b", "gemma4"]
    first, second = model.asked
    assert first["messages"] == second["messages"] and "reasoning_effort" not in second


def test_after_two_answers_without_sense_gemma_is_asked_once(model):
    model.replies = ["{", "I am a poem", DSA]
    assert who(llm.understand("DSA", NOW)) == "Gemma 4" and len(model.asked) == 3


@pytest.mark.parametrize("no", [refused(401), refused(402), refused(403), refused(429), refused(400), httpx.ConnectError("no internet"), httpx.ConnectTimeout("no internet")])
def test_gemma_is_not_asked_if_the_key_the_credits_or_the_internet_is_the_problem(model, no):
    model.replies = [no]
    with pytest.raises(type(no)):
        llm.understand("DSA", NOW)
    assert len(model.asked) == 1


def test_gemma_counts_too_and_is_not_asked_at_the_limit(model, monkeypatch):
    meter = Meter(limit=lambda: 3)
    monkeypatch.setattr("backend.sarvam.meter", meter)
    model.replies = [TimeoutError(), DSA, refused(500)]
    llm.understand("DSA", NOW)
    assert meter.count() == {"Sarvam 105B": 1, "Gemma 4": 1}
    with pytest.raises(RuntimeError):  # what was wrong with 105B
        llm.understand("DSA", NOW)
    assert len(model.asked) == 3


def test_the_wait_is_short_whatever_happens(model, monkeypatch):
    """Two slow answers without sense, and then the backup: never more than 22 seconds in all."""
    now, waits = [0.0], []
    monkeypatch.setattr(llm.time, "monotonic", lambda: now[0])

    def ask(seconds, **more):
        waits.append(seconds)
        now[0] += seconds
        raise ValueError if len(waits) < 3 else TimeoutError
    with pytest.raises(ValueError):
        llm.first_usable(ask, lambda reply: reply)
    assert sum(waits) <= 22 and len(waits) == 3 and waits[-1] == 8


def test_gemma_can_rearrange_and_the_rules_still_check_it(model):
    plan, now = evening()
    model.replies = [refused(502), [("move_task", {"task": "t1", "start": f"{SUN} 11:10", "reason": "the first free hour tomorrow"})]]
    choices = llm.choose(plan, now, HOURS)
    assert who(choices) == "Gemma 4" and model.asked[1]["tools"] and model.asked[1]["tool_choice"] == "required"
    assert times(rearrange(plan, now, HOURS, choices)[0], "DSA") == ["27 11:10-12:00"]


def test_the_forms_can_be_sent_straight_to_the_timetable(model, tmp_path, monkeypatch):
    monkeypatch.setattr("backend.sarvam.read_key", lambda: "made-up")
    model.replies = [tasks({"title": "DSA", "kind": "session", "minutes": 60, "repeat": "daily"})]
    api = TestClient(create_app(Store(tmp_path)), base_url="http://127.0.0.1", headers={"X-ADA-Client": "t"})
    forms = api.post("/api/understand", json={"text": "roz 1 ghanta DSA"}).json()["tasks"]
    assert api.get("/api/plan").json()["dropped"] == [] and not api.get("/api/plan").json()["message"]  # nothing saved
    assert api.post("/api/tasks", json={"tasks": forms}).status_code == 200


@pytest.mark.parametrize("key, error, words", [
    ("", TimeoutError(), "needs a Sarvam key"), ("made-up", TimeoutError(), "couldn't help"),
    ("made-up", refused(403), "didn't accept your key"), ("made-up", refused(429), "credits")])
def test_without_a_key_or_an_answer_i_get_a_reason(model, tmp_path, monkeypatch, key, error, words):
    monkeypatch.setattr("backend.sarvam.read_key", lambda: key)
    model.replies = [error, error]
    api = TestClient(create_app(Store(tmp_path)), base_url="http://127.0.0.1", headers={"X-ADA-Client": "t"})
    reply = api.post("/api/understand", json={"text": "DSA"})
    assert reply.status_code == 422 and words in reply.json()["detail"]


# --- Rearranging ---

def evening():
    """DSA was missed at 7:50 PM. Tonight only Reading's time would be long enough for it."""
    plan = plan_of(session("DSA", 50, priority="high", not_before=t(SAT, "19:00")), session("ML", 60),
                   session("Reading", 45, priority="low", not_before=t(SAT, "22:00")),
                   session("Class", 60, start=t(SAT, "21:00")), now=t(SAT, "18:50"))
    return miss(plan, plan.of("DSA")[0]), t(SAT, "20:05")


def test_the_model_gets_only_starts_that_fit_and_no_fixed_tasks(model):
    plan, now = evening()
    model.replies = [[("move_task", {"task": "t1", "start": f"{SUN} 11:10", "reason": "The first free hour tomorrow."})]]
    choices = llm.choose(plan, now, HOURS)
    sent = json.loads(model.asked[0]["messages"][1]["content"])
    assert [x["title"] for x in sent["missed"] + sent["others"]] == ["DSA", "ML", "Reading"]
    assert sent["missed"][0]["starts"][0] == {"start": f"{SUN} 11:10"}
    assert {"start": f"{SAT} 22:10", "needs": f"move_task t3 to {SUN} 11:10 or drop_task t3"} in sent["missed"][0]["starts"]
    assert [tool["function"]["name"] for tool in model.asked[0]["tools"]] == ["move_task", "shorten_task", "drop_task"]
    new, _ = rearrange(plan, now, HOURS, choices)
    assert times(new, "DSA") == ["27 11:10-12:00"]
    assert new.tasks["DSA"].reason == "Moved to tomorrow 11:10 AM: the first free hour tomorrow"


def test_making_room_for_something_important(model):
    plan, now = evening()
    model.replies = [[("move_task", {"task": "t1", "start": f"{SAT} 22:10", "reason": "it matters more than Reading"}),
                      ("drop_task", {"task": "t3", "reason": "least important"})]]
    new, _ = rearrange(plan, now, HOURS, llm.choose(plan, now, HOURS))
    assert times(new, "DSA") == ["26 22:10-23:00"] and new.tasks["Reading"].state == "dropped"


def test_a_long_session_is_only_offered_starts_that_hold_all_of_it(model):
    plan = plan_of(session("DSA", 120), session("Lab", 60), session("Gym", 60, start=t(SAT, "19:00")), now=t(SAT, "15:00"))
    plan, now = miss(plan, plan.of("DSA")[0]), t(SAT, "17:00")
    model.replies = [[("move_task", {"task": "t1", "start": f"{SAT} 20:10", "reason": "the first free time"})]]
    rearrange(plan, now, HOURS, llm.choose(plan, now, HOURS))
    lost = json.loads(model.asked[0]["messages"][1]["content"])["missed"][0]
    assert lost["minutes"] == 120 and f"{SAT} 17:00" not in [s["start"] for s in lost["starts"]]  # only 110 minutes until the gym


@pytest.mark.parametrize("said, shown", [("t2 matters less than t1", "Notes matters less than DSA"), ("notes is due first", "Notes is due first"), ("t1 is due first", "")])
def test_a_reason_names_tasks_by_their_titles_and_never_invents_a_deadline(model, said, shown):
    plan = plan_of(session("DSA", 50), session("ML", 60), deadline("Notes", 60, t(SUN, "18:00")), now=t(SAT, "18:50"))
    model.replies = [[("move_task", {"task": "t1", "start": f"{SUN} 11:10", "reason": said})]]
    plan = miss(plan, plan.of("DSA")[0])
    assert [c.reason for c in llm.choose(plan, t(SAT, "20:05"), HOURS)] == [shown]


def test_needless_changes_and_untrue_reasons_are_left_out(model):
    plan, now = evening()
    model.replies = [[("move_task", {"task": "t1", "start": f"{SUN} 11:10", "reason": "your notes are due first"}),
                      ("move_task", {"task": "t2", "start": f"{SUN} 15:00", "reason": "why not"})]]
    choices = llm.choose(plan, now, HOURS)
    assert [(c.task, c.reason) for c in choices] == [("DSA", "")]


@pytest.mark.parametrize("bad", [
    None, "words only", [], [("fly_away", {"task": "t1"})], [("move_task", {"task": "t9", "start": f"{SUN} 11:10"})],
    [("move_task", {"task": "t1", "start": "later"})], [("move_task", {"task": "t1"})],
    [("move_task", {"task": "t2", "start": f"{SUN} 15:00"})]])
def test_an_unusable_answer_is_tried_once_more_and_then_an_error(model, bad):
    plan, now = evening()
    model.replies = [bad, bad, bad]
    with pytest.raises((ValueError, KeyError, TypeError)):
        llm.choose(plan, now, HOURS)
    assert len(model.asked) == 3 and model.asked[2]["model"] == "gemma4"


def test_missed_deadline_work_and_moments(model):
    plan = plan_of(deadline("Notes", 120, t(SUN, "18:00")), Task("Call", MOMENT, SAT, start=t(SAT, "20:00"), id="Call"))
    plan, now = miss(plan, plan.of("Notes")[0]), t(SAT, "11:05")
    model.replies = [[("move_task", {"task": "t1", "start": f"{SAT} 12:20", "reason": "before it is due"})]]
    choices = llm.choose(plan, now, HOURS)
    sent = json.loads(model.asked[0]["messages"][1]["content"])
    assert sent["missed"][0]["minutes"] == 60 and sent["missed"][0]["due"] == f"{SUN} 18:00" and sent["others"] == []
    new, _ = rearrange(plan, now, HOURS, choices)
    assert times(new, "Notes") == ["26 11:10-12:10", "26 12:20-13:20"]
    assert datetime.fromtimestamp(choices[0].start).hour == 12


def test_nothing_missed_asks_nothing(model):
    assert llm.choose(plan_of(session("DSA")), NOW, HOURS) == [] and not model.asked


def test_the_type_of_a_line_that_ada_does_not_know(model):
    model.replies = ['Sure: {"kind": "moment", "time": "8:00", "minutes": 0}', '{"kind": "session", "time": null, "minutes": 45}',
                     '{"kind": "deadline", "time": "17:00", "minutes": 90}']
    assert llm.kind_of("Feed the dog 1") == {"kind": "moment", "time": "08:00", "minutes": None}
    assert llm.kind_of("Feed the dog 2") == {"kind": "session", "time": "", "minutes": 45}
    assert llm.kind_of("Feed the dog 3") == {"kind": "deadline", "time": "", "minutes": 90}  # I say when it's due
    asked = model.asked[0]
    assert asked["request_options"] == {"timeout_in_seconds": 4, "max_retries": 0} and asked["reasoning_effort"] == "none"
    assert asked["messages"][1]["content"] == "Feed the dog 1" and SAT not in str(asked)
    llm.kind_of("Feed the dog 1")
    assert len(model.asked) == 3  # the same words are only sent once


@pytest.mark.parametrize("reply", ["no idea", "", None, '{"kind": "party"}', '{"kind": "moment", "time": "99:00"}', TimeoutError()])
def test_no_usable_type_is_an_error_after_one_try(model, reply):
    model.replies = [reply]
    with pytest.raises((ValueError, TimeoutError)):
        llm.kind_of("Something odd")
    assert len(model.asked) == 1


def test_the_model_gets_a_calendar_so_that_it_never_counts_days_itself(model):
    model.replies = [tasks({"title": "Test", "kind": "session"})]
    llm.understand("Test next Friday", NOW)  # a Saturday
    asked = model.asked[0]["messages"][1]["content"]
    assert "This week: Sat 2026-12-26 (today), Sun 2026-12-27 (tomorrow). Next week: Mon 2026-12-28 (in 2 days)" in asked
    assert "Fri 2027-01-01" in asked


def test_the_live_check_of_the_backup_never_asks_105b(model, monkeypatch, capsys):
    """scripts/check_backup.py is for me, with the real Token Factory. Here Gemma is a pretend one."""
    from scripts import check_backup
    monkeypatch.setattr(check_backup.sarvam, "read_key", lambda: "test")
    for module in (check_backup.planner_llm, check_backup.companion):
        monkeypatch.setattr(module, "_ask", module._ask)  # the check changes it, and it has to come back
    noon = check_backup.NOON
    later = lambda **more: str((noon + timedelta(**more)))[:16]
    model.replies = [
        tasks({"title": "DSA", "kind": "session", "minutes": 120}, {"title": "Gym", "kind": "session", "start": "19:00"},
              {"title": "Lab report", "kind": "deadline", "due_day": later(days=1)[:10], "due_time": "17:00"}),
        [("move_task", {"task": "t1", "start": later(hours=1, minutes=5), "reason": "the first free hour"})],
        json.dumps({"asked": "DSA kal karte hain", "steps": [{"do": "move_task", "task": "t1"}], "say": "Tomorrow it is."})]
    with pytest.raises(SystemExit) as end:
        check_backup.main()
    assert not end.value.code and capsys.readouterr().out.count("PASS") == 3 and models(model) == ["gemma4"] * 3
