"""Talk to ADA, with pretend Saaras, 105B and Bulbul. Only the steps she may do change anything."""
import json
import threading
import time
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from backend import microphone, sarvam, talk
from backend.planner.planner import Planner
from backend.planner.schedule import CHECK, DEADLINE, DONE, DROPPED, MOMENT, PLANNED, SESSION, Task
from backend.sarvam import companion
from backend.sarvam.companion import Reply
from backend.store import Store

NOW = datetime(2026, 12, 28, 15, 0)  # a Monday
TODAY = str(NOW.date())
moment = lambda hour, minute=0, days=0: (NOW.replace(hour=hour, minute=minute) + timedelta(days=days)).timestamp()


class World:
    """ADA's planner and the talk, with a pretend clock. `answer` is what 105B says."""
    def __init__(self, tmp_path, **more):
        self.now, self.started, self.spoken, self.asked, self.hushed = NOW.timestamp(), [], [], [], 0
        self.heard, self.answer, self.call, self.key = "I'm tired", {"say": "Take five."}, False, "key"
        self.tracker = SimpleNamespace(session=None, today=lambda now: {"effective": 1500}, effective_between=lambda a, b: 0,
                                       start=lambda now: setattr(self.tracker, "session", 1), stop=lambda now: setattr(self.tracker, "session", None))
        self.planner = Planner(Store(tmp_path), self.tracker, clock=lambda: self.now, run=lambda job, *args: None)
        self.settings = {"language": "english", "voice": True}
        parts = dict(app_type=lambda: "games", settings=lambda: self.settings, speak=lambda *words: self.spoken.append(words),
                     hush=lambda: setattr(self, "hushed", self.hushed + 1), in_call=lambda: self.call, record=lambda enough: b"RIFF",
                     hear=lambda audio, kind: self.heard, think=self.think, key=lambda: self.key, run=lambda job, *args: job(*args))
        self.talk = talk.Talk(self.planner, self.tracker, self.begin, **{**parts, **more})

    def begin(self, task):
        self.started.append(self.planner.plan.tasks[task].title)

    def think(self, said, today, before, language):
        self.asked.append((said, today, before, language))
        if isinstance(self.answer, Exception):
            raise self.answer
        return Reply.model_validate(self.answer)

    def add(self, *tasks):
        self.planner.add(tasks)

    def task(self, title):
        return next(t for t in self.planner.plan.tasks.values() if t.title == title)

    def at(self, title):
        return [datetime.fromtimestamp(b.start).strftime("%a %H:%M") for b in self.planner.plan.of(self.task(title).id, PLANNED)]

    def says(self, *steps, say="All right.", sure=True, upset=False):
        """I say something, and 105B answers with these steps."""
        self.answer = {"say": say, "sure": sure, "upset": upset, "steps": list(steps)}
        self.talk.start()
        return self.talk.now()


@pytest.fixture
def world(tmp_path):
    w = World(tmp_path)
    w.add(Task("DSA", SESSION, TODAY, 60, start=moment(17)), Task("Gym", SESSION, TODAY, 60, start=moment(19)), Task("Notes", SESSION, TODAY, 60))
    return w


def test_with_the_jarvis_style_she_talks_like_a_butler(world):
    world.settings["speaker"] = "jarvis"
    world.says()
    assert world.asked[-1][3].startswith("English, in the manner of a calm") and world.spoken[-1][2] == "jarvis"


def test_her_mood_is_in_her_voice(world):
    world.answer = {"say": "You did it!", "mood": "excited"}
    world.talk.start()
    assert talk.voices.parts(world.spoken[-1][2])[1] > 1
    world.answer = {"say": "I'm here.", "mood": "furious", "upset": True}
    world.talk.start()
    assert talk.voices.parts(world.spoken[-1][2])[1] < 1, "an unknown mood is no error, and with someone who is sad she is gentle"


def id_of(world, title):
    today, ids = talk.situation(world.planner, world.tracker, "games")
    return next(row["id"] for row in today["tasks"] if row["title"] == title)


# --- One turn ---

def test_she_hears_answers_and_speaks(world):
    shown = world.says(say="Ten minutes of DSA, then a break?")
    assert (shown.stage, shown.heard, shown.text, shown.choices) == (talk.ANSWER, "I'm tired", "Ten minutes of DSA, then a break?", ())
    assert world.spoken == [("Ten minutes of DSA, then a break?", "en-IN", "simran_enhi_companion")]


def test_without_the_voice_she_only_shows_it(world):
    world.settings["voice"] = False
    assert world.says().text and world.spoken == []


def test_105b_gets_only_today(world):
    world.add(Task("Secret plan", SESSION, "2027-01-02", 60), Task("Report", DEADLINE, TODAY, 60, due=moment(22), priority="high", notes="private", link="https://x.in"))
    world.says()
    said, today, before, language = world.asked[-1]
    assert set(today) == {"tasks", "free_minutes_left", "app_in_front", "studied_minutes", "study_session_running"}
    assert (today["app_in_front"], today["studied_minutes"], today["study_session_running"], language) == ("games", 25, False, "English")
    assert {row["title"] for row in today["tasks"]} == {"DSA", "Gym", "Notes", "Report"}
    assert {key for row in today["tasks"] for key in row} == {"id", "title", "type", "priority", "state", "time", "due"}
    assert 0 < today["free_minutes_left"] < 9 * 60
    assert "private" not in json.dumps(today) and "x.in" not in json.dumps(today)


def test_the_states_of_todays_tasks(world):
    world.planner.finish(world.task("Gym").id)
    world.now = moment(17, 30)
    rows = {row["title"]: row for row in talk.situation(world.planner, world.tracker, "")[0]["tasks"]}
    assert (rows["Gym"]["state"], rows["DSA"]["state"], rows["DSA"]["time"]) == ("done", "running now", "17:00 to 18:00")


def test_she_knows_the_last_six_turns_only(world):
    for n in range(5):
        world.heard = f"turn {n}"
        world.says(say=f"answer {n}")
    assert world.asked[-1][2] == [{"me": "turn 1"}, {"you": "answer 1"}, {"me": "turn 2"}, {"you": "answer 2"}, {"me": "turn 3"}, {"you": "answer 3"}]


def test_a_reply_to_a_card_tells_her_what_the_card_said(world):
    world.talk.start("Time for DSA\n5 PM to 6 PM")
    assert world.asked[-1][2] == [{"you": "Time for DSA\n5 PM to 6 PM"}]


def test_an_old_talk_is_forgotten(world, monkeypatch):
    world.says()
    later = time.monotonic() + talk.FORGET_SECONDS + 5
    monkeypatch.setattr(talk.time, "monotonic", lambda: later)
    world.says()
    assert world.asked[-1][2] == []


# --- What she may do ---

def test_start(world):
    shown = world.says({"do": "start_task", "task": id_of(world, "Notes")})
    assert world.started == ["Notes"] and shown.fact == "✓ Start Notes"


def test_done_and_undo(world):
    shown = world.says({"do": "done", "task": id_of(world, "DSA")})
    assert world.task("DSA").state == DONE and shown.fact == "✓ DSA is done"
    world.talk.undo()
    assert world.at("DSA") == ["Mon 17:00"] and world.talk.now().fact == "Undo ✓"


@pytest.mark.parametrize("step,where", [
    ({"start": "20:30"}, "Mon 20:30"), ({"day": "2026-12-29"}, "Tue 17:00"), ({"day": "2026-12-30", "start": "09:30"}, "Wed 09:30"),
    ({}, "Tue 17:00"), ({"start": "11:00"}, "Tue 11:00")])  # 11 AM is over, so it is tomorrow's
def test_move_a_task_with_a_time(world, step, where):
    shown = world.says({"do": "move_task", "task": id_of(world, "DSA"), **step})
    assert world.at("DSA") == [where]
    assert shown.fact.startswith("✓ Move DSA to ") and shown.undo is not None


def test_move_a_task_that_ada_placed(world):
    shown = world.says({"do": "move_task", "task": id_of(world, "Notes")})
    assert world.at("Notes")[0].startswith("Tue") and "tomorrow" in shown.fact


def test_move_the_work_for_a_deadline(world):
    world.add(Task("Report", DEADLINE, TODAY, 60, due=moment(22, days=2)))
    world.says({"do": "move_task", "task": id_of(world, "Report"), "day": "2026-12-29"})
    assert world.at("Report")[0].startswith("Tue")


def test_a_move_that_breaks_a_rule_changes_nothing(world):
    world.add(Task("Report", DEADLINE, TODAY, 60, due=moment(22)))
    before = world.planner.plan
    shown = world.says({"do": "move_task", "task": id_of(world, "Report"), "day": "2026-12-29"}, say="Moved to tomorrow!")
    assert world.planner.plan is before and shown.undo is None
    assert shown.text == "That didn't work, so nothing was changed." == world.spoken[-1][0]  # and not what she wanted to say
    assert "can't start after its deadline" in shown.fact


def test_snooze_only_what_is_starting(world):
    step = {"do": "snooze", "task": id_of(world, "DSA")}
    assert "hasn't started" in world.says(step).fact
    world.now = moment(16, 55)
    assert world.says(step).fact == "✓ DSA again in 10 minutes"
    assert world.planner.plan.of(world.task("DSA").id, PLANNED)[0].remind_at == world.now + 600


def test_add(world):
    new = {"title": "call mom", "kind": "moment", "day": TODAY, "start": "21:00"}
    assert world.says({"do": "add_task", "new": new}).fact == "✓ Add call mom"
    assert world.at("Call mom") == ["Mon 21:00"]


def test_add_without_a_length_takes_the_usual_one(world):
    world.says({"do": "add_task", "new": {"title": "Lunch", "kind": "session", "day": "2026-12-29", "start": "13:00"}})
    assert world.task("Lunch").minutes == 45


def test_a_deadline_without_a_date_is_refused(world):
    shown = world.says({"do": "add_task", "new": {"title": "Essay", "kind": "deadline"}})
    assert shown.fact == "When is Essay due?" and len(world.planner.plan.tasks) == 3


def test_study_session(world):
    world.says({"do": "start_study"})
    assert world.tracker.session
    world.says({"do": "stop_study"})
    assert not world.tracker.session


# --- She asks first ---

def test_dropping_always_asks(world):
    shown = world.says({"do": "drop_task", "task": id_of(world, "Gym")}, say="Gym is out.")
    assert world.task("Gym").state != DROPPED and [label for label, _ in shown.choices] == ["Drop Gym"]
    world.talk.choose(0)
    assert world.task("Gym").state == DROPPED and world.talk.now().undo is not None


def test_a_long_name_is_cut_on_a_button(world):
    """A button is one line, so a long name made the window wider than the screen."""
    shown = world.says({"do": "add_task", "new": {"title": "Read " + "very " * 20 + "much", "kind": "moment", "start": "16:00"}}, sure=False)
    assert [label for label, _ in shown.choices] == ["Add Read very very very very very very very…"]


def test_leaving_a_question_changes_nothing(world):
    before = world.planner.plan
    world.says({"do": "drop_task", "task": id_of(world, "Gym")})
    world.talk.close()
    world.talk.choose(0)
    assert world.planner.plan is before and world.talk.now() is None


def test_if_she_isnt_sure_she_asks_with_buttons(world):
    before = world.planner.plan
    shown = world.says({"do": "done", "task": id_of(world, "DSA")}, {"do": "move_task", "task": id_of(world, "Gym"), "start": "20:00"},
                       {"do": "add_task", "new": {"title": "Tea", "kind": "moment", "start": "16:00"}}, sure=False)
    assert [label for label, _ in shown.choices] == ["DSA is done", "Move Gym to 8 PM", "Add Tea"]
    assert world.planner.plan is before
    world.talk.choose(1)
    assert world.at("Gym") == ["Mon 20:00"] and world.at("DSA")


def test_several_things_at_once_are_buttons_too(world):
    before = world.planner.plan
    shown = world.says({"do": "done", "task": id_of(world, "DSA")}, {"do": "done", "task": id_of(world, "Gym")})
    assert len(shown.choices) == 2 and world.planner.plan is before


def test_a_move_that_would_shorten_something_asks(world, monkeypatch):
    monkeypatch.setattr(world.planner, "postponed", lambda task: [["moved", {}], ["dropped", {"task": "Gym"}]])
    assert world.says({"do": "move_task", "task": id_of(world, "Notes")}).choices


def test_a_task_that_is_gone_by_now(world):
    shown = world.says({"do": "done", "task": id_of(world, "DSA")}, sure=False)
    world.planner.delete(world.task("DSA").id)
    world.talk.choose(0)
    assert shown.choices and world.talk.now().fact == "That task isn't open any more."


# --- When something is wrong ---

@pytest.mark.parametrize("heard", ["", "  ", "..."])
def test_no_words(world, heard):
    world.heard = heard
    assert world.says().text == "I didn't hear any words. Nothing was changed." and world.asked == []


def test_silence_isnt_sent(tmp_path):
    world = World(tmp_path, record=lambda enough: b"", hear=lambda *a: pytest.fail("sent"))
    assert "didn't hear" in world.says().text


@pytest.mark.parametrize("error,text", [
    (ConnectionError("no internet"), "I can't reach Sarvam right now. Nothing was changed."), (TimeoutError(), "I can't reach Sarvam right now. Nothing was changed."),
    (ValueError("made up"), "I didn't get that. Nothing was changed."), (sarvam.LimitReached(), "Today's Sarvam limit is reached")])
def test_105b_fails(world, error, text):
    before = world.planner.plan
    world.answer = error
    world.talk.start()
    assert world.talk.now().text == text and world.planner.plan is before and world.spoken == []


def test_saaras_fails(tmp_path):
    def broken(*args):
        raise ConnectionError
    world = World(tmp_path, hear=broken)
    assert "can't reach" in world.says().text


def test_no_microphone(tmp_path):
    def none(enough):
        raise microphone.NoMicrophone
    world = World(tmp_path, record=none)
    assert "microphone" in world.says().text


def test_no_key(world):
    world.key = ""
    shown = world.says()
    assert "key" in shown.text and shown.settings and world.asked == []


def test_in_a_call_the_microphone_stays_off(tmp_path):
    world = World(tmp_path, record=lambda enough: pytest.fail("listened to a call"))
    world.call = True
    assert "in a call" in world.says().text


def test_if_i_sound_upset_she_changes_nothing(world):
    answer = Reply.model_validate({"say": "That sounds heavy.", "upset": True, "steps": [{"do": "start_task", "task": "t1"}]})
    world.talk.think = lambda *a: answer.model_copy(update={"steps": []})
    world.talk.start()
    assert world.started == [] and world.talk.now().choices == ()


# --- I can interrupt her ---

class Slow:
    """Runs the turn in a real thread, and waits where the test says so."""
    def __init__(self, tmp_path):
        self.go, self.reached = threading.Event(), threading.Event()
        self.world = World(tmp_path, record=self.record, run=lambda job, *args: threading.Thread(target=job, args=args, daemon=True).start())

    def record(self, enough):
        self.reached.set()
        enough.wait(5)
        self.go.wait(5)
        return b"RIFF"


def soon(check):
    end = time.monotonic() + 3
    while not check() and time.monotonic() < end:
        time.sleep(0.01)
    return check()


def test_send_ends_the_recording(tmp_path):
    slow = Slow(tmp_path)
    slow.go.set()
    slow.world.talk.start()
    assert slow.reached.wait(3) and slow.world.talk.listening
    slow.world.talk.send()
    assert soon(lambda: slow.world.talk.now().stage == talk.ANSWER)


def test_cancel_while_she_listens(tmp_path):
    slow = Slow(tmp_path)
    slow.world.talk.start()
    slow.reached.wait(3)
    slow.world.talk.close()
    slow.go.set()
    time.sleep(0.1)
    assert slow.world.talk.now() is None and slow.world.asked == []


def test_an_answer_that_comes_after_cancel_does_nothing(world):
    step = {"do": "done", "task": id_of(world, "DSA")}

    def late(*args):
        world.talk.close()
        return Reply.model_validate({"say": "Done!", "steps": [step]})
    world.talk.think = late
    world.talk.start()
    assert world.task("DSA").state != DONE and world.talk.now() is None and world.spoken == []


def test_talking_again_stops_her_voice(world):
    world.says()
    before = world.hushed
    world.talk.start()
    assert world.hushed == before + 1


def test_the_window_goes_away_by_itself(world, monkeypatch):
    shown = world.says()
    monkeypatch.setattr(talk.time, "monotonic", lambda: shown.until + 1)
    assert world.talk.now() is None


# --- What comes back from 105B ---

TODAYS = {"tasks": [{"id": "t1", "title": "DSA"}]}


def answers(monkeypatch, *texts):
    left = list(texts)
    monkeypatch.setattr(companion, "_ask", lambda messages, **more: SimpleNamespace(content=left.pop(0)))
    return left


def test_words_around_the_json(monkeypatch):
    answers(monkeypatch, '```json\n{"say": "Hi. One. Two. Three.", "steps": []}\n```')
    assert companion.reply("hi", TODAYS).say == "Hi. One."


@pytest.mark.parametrize("made_up", [
    '{"say": "x", "steps": [{"do": "delete_everything"}]}', '{"say": "x", "steps": [{"do": "done", "task": "t9"}]}', "I did it!",
    '{"say": "x", "steps": [{"do": "add_task"}]}', '{"say": ""}', '{"say": "x", "steps": [{"do": "unlock_feed", "task": "t1"}]}'])
def test_a_made_up_step_is_asked_again_and_then_refused(monkeypatch, made_up):
    left = answers(monkeypatch, made_up, '{"say": "Fine."}')
    assert companion.reply("hi", TODAYS).say == "Fine." and not left
    answers(monkeypatch, made_up, made_up, made_up)
    with pytest.raises(ValueError):
        companion.reply("hi", TODAYS)


def test_who_answered_is_said_only_if_it_was_the_backup(monkeypatch, world):
    answers(monkeypatch, "I did it!", "I did it!", '{"say": "Fine.", "by": "me"}')
    found = companion.reply("hi", TODAYS)
    assert found.by == "Gemma 4"
    answers(monkeypatch, '{"say": "Fine.", "by": "me"}')
    assert companion.reply("hi", TODAYS).by == "Sarvam 105B"
    world.answer = found.model_dump()
    world.talk.start()
    assert world.talk.now().fact == "Answer from Gemma 4"
    assert world.says().fact == ""


def test_upset_means_no_steps(monkeypatch):
    answers(monkeypatch, '{"say": "I am here.", "upset": true, "asked": "hi", "steps": [{"do": "done", "task": "t1"}]}')
    assert companion.reply("hi", TODAYS).steps == []


def test_a_brace_too_much(monkeypatch):
    answers(monkeypatch, '{"asked": "OS is done", "steps": [{"do": "done", "task": "t1"}], "say": "Good."}}')
    assert companion.reply("OS is done", TODAYS).steps


@pytest.mark.parametrize("said,asked,steps", [
    ("DSA is done, what's next?", "DSA is done", 1), ("what's next?", "", 0), ("what's next?", "start DSA now", 0),
    ("डीएसए हो गया यार", "डीएसए हो गया", 1), ("DSA ho gya", "DSA ho gaya", 1)])
def test_only_what_i_asked_for_can_happen(monkeypatch, said, asked, steps):
    """She once started a task when I only told her that another one is done."""
    answers(monkeypatch, json.dumps({"asked": asked, "steps": [{"do": "done", "task": "t1"}], "say": "Good."}))
    assert len(companion.reply(said, TODAYS).steps) == steps


@pytest.mark.parametrize("text,short", [("एक। दो। तीन।", "एक। दो।"), ("Page 5.5 now. Go! Then rest.", "Page 5.5 now. Go!"), ("word " * 100, ("word " * 52).strip())])
def test_two_sentences(text, short):
    assert companion.two_sentences(text) == short
