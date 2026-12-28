from dataclasses import replace

import pytest

from backend.cards import NOTICE, QUESTION, REMINDER
from backend.focus.engine import Event
from backend.planner.planner import Planner, Refused
from backend.planner.rearrange import Choice
from backend.planner.schedule import (CHECK, DEADLINE, DONE, DROPPED, MISSED, MOMENT, OPEN, PLANNED, SESSION, Task)
from backend.sarvam import Answer
from backend.store import Store
from tests.test_schedule import FRI, SAT, SUN, deadline, session, t, times

FREE = {"weekday": ["17:00", "23:00"], "weekend": ["10:00", "23:00"], "gap": 10}


class Studied:
    """Stands in for the focus tracker."""
    share = 0

    def effective_between(self, start, end):
        return (end - start) * self.share


class World:
    def __init__(self, folder, now, choose=None):
        self.folder, self.now, self.cards, self.said, self.ready, self.choose = folder, now, [], [], [], choose
        self.tracker = Studied()
        self.open()

    def open(self):
        self.store = Store(self.folder)
        if not self.store.get("settings"):
            self.store.set("settings", FREE)
        self.planner = Planner(self.store, self.tracker, clock=lambda: self.now,
                               show=lambda kind, data: self.cards.append((kind, data)),
                               say=lambda kind, data: self.said.append((kind, data)),
                               prepare=lambda kind, data: self.ready.append((kind, data)),
                               choose=self.choose, run=lambda job, *a: job(*a))

    def at(self, day, clock):
        self.now = t(day, clock)
        self.planner.tick()
        return self

    @property
    def plan(self):
        return self.planner.plan

    def block(self, title):
        return self.plan.of(title)[-1]

    def text(self):
        return self.planner.message()["text"]

    def rows(self, day=SAT):
        return [(r["title"], r["status"]) for r in self.planner.look(day)["rows"] if "title" in r]


@pytest.fixture
def world(tmp_path):
    return World(tmp_path, t(SAT, "09:00"))


def test_tasks_survive_a_restart(world):
    world.planner.add([session("DSA"), deadline("Notes", 120, t(SUN, "18:00")),
                       Task("Wake up", MOMENT, SUN, start=t(SUN, "07:00"), id="Wake up")])
    before = world.plan
    world.open()
    assert world.plan == before


@pytest.mark.parametrize("task, words", [
    (session("", 60), "name"), (session("DSA", 0), "How long"), (deadline("Notes", 0, t(SUN, "18:00")), "How much work"),
    (deadline("Notes", 60, None), "due"), (Task("Wake up", MOMENT, SAT), "What time"),
    (session("DSA", 60, start=t(SAT, "07:00")), "already be over"), (deadline("Notes", 60, t(SAT, "08:00")), "has passed"),
    (session("DSA", 60, day=FRI), "day has passed"),
])
def test_ada_asks_for_what_is_missing_instead_of_guessing(world, task, words):
    with pytest.raises(Refused, match=words):
        world.planner.add([task])
    assert not world.plan.tasks


def test_a_reminder_comes_at_the_start_and_only_important_ones_are_spoken(world):
    world.planner.add([session("DSA", 60, priority="high"), session("ML", 60)])
    world.at(SAT, "09:58")
    assert not world.cards and not world.ready
    world.at(SAT, "09:59")
    assert world.ready == [(REMINDER, "DSA")] and not world.cards
    world.at(SAT, "10:00").at(SAT, "10:01")
    assert world.cards == [(REMINDER, world.block("DSA").id)] and world.said == [(REMINDER, "DSA")]
    world.planner.tick_off(world.block("DSA").id)
    world.at(SAT, "11:10")
    assert world.cards[-1] == (REMINDER, world.block("ML").id) and len(world.said) == 1


def test_in_10_minutes_reminds_me_again(world):
    world.planner.add([session("DSA", 60)])
    world.at(SAT, "10:00")
    block = world.block("DSA").id
    world.planner.snooze(block)
    assert world.planner.reminder(block) is None
    world.at(SAT, "10:09")
    assert len(world.cards) == 1
    world.at(SAT, "10:10")
    assert len(world.cards) == 2 and world.planner.reminder(block)


def test_a_missed_moment_is_marked_after_a_while(world):
    world.planner.add([Task("Call home", MOMENT, SAT, start=t(SAT, "12:00"), id="Call home")])
    world.at(SAT, "12:00").at(SAT, "12:30")
    assert world.rows() == [("Call home", "now")] and world.said == [(REMINDER, "Call home")]
    world.at(SAT, "12:31")
    assert world.rows() == [("Call home", "missed")] and world.text() == "Call home missed."


def test_ada_asks_if_i_finished_and_yes_ticks_it(world):
    world.planner.add([session("DSA")])
    world.at(SAT, "10:30").at(SAT, "11:00")
    assert world.cards[-1] == (QUESTION, world.block("DSA").id)
    assert world.rows() == [("DSA", "asking")]
    world.planner.answer(world.block("DSA").id, "yes")
    assert world.plan.tasks["DSA"].state == DONE and world.planner.question(world.block("DSA").id) is None


def test_still_working_gives_15_more_minutes_and_moves_the_next_one(world):
    world.planner.add([session("DSA"), session("ML")])
    world.at(SAT, "10:30").at(SAT, "11:00")
    world.planner.answer(world.block("DSA").id, "more")
    assert times(world.plan, "DSA") == ["26 10:00-11:15"] and times(world.plan, "ML") == ["26 11:25-12:25"]
    world.at(SAT, "11:15")
    assert len([c for c in world.cards if c[0] == QUESTION]) == 2


def test_no_moves_it_with_a_card_a_line_and_undo(world):
    world.planner.add([session("DSA"), session("ML")])
    world.at(SAT, "10:30").at(SAT, "11:00")
    world.planner.answer(world.block("DSA").id, "no")
    assert times(world.plan, "DSA") == ["26 12:20-13:20"] and world.text() == "DSA moved to 12:20 PM."
    assert world.cards[-1][0] == NOTICE and world.said == [(NOTICE, ("moved", "DSA", "12:20 PM"))]
    assert world.rows() == [("ML", "upcoming"), ("DSA", "moved")]
    world.planner.undo(world.planner.message()["undo"])
    assert times(world.plan, "ML") == ["26 11:10-12:10"]
    assert world.rows()[0] == ("DSA", "check")  # not missed again at once
    world.at(SAT, "11:06")
    assert world.rows()[0] == ("DSA", "check")


def test_no_answer_with_enough_study_only_marks_it(world):
    world.planner.add([session("DSA")])
    world.tracker.share = 0.5
    world.at(SAT, "10:30").at(SAT, "11:00").at(SAT, "11:05")
    assert world.rows() == [("DSA", "asking")]
    world.at(SAT, "11:06")
    assert world.rows() == [("DSA", "check")]


@pytest.mark.parametrize("share", [0, 0.49])
def test_no_answer_with_too_little_study_counts_as_missed(world, share):
    world.planner.add([session("DSA")])
    world.tracker.share = share
    world.at(SAT, "10:30").at(SAT, "11:00").at(SAT, "11:06")
    assert world.rows() == [("DSA", "moved")] and world.plan.tasks["DSA"].moves == 1


def test_check_this_can_still_be_answered(world):
    world.planner.add([session("DSA")])
    world.tracker.share = 1
    world.at(SAT, "11:00").at(SAT, "11:06")
    world.planner.answer(world.block("DSA").id, "no")
    assert world.rows() == [("DSA", "moved")]


def test_waking_from_sleep_gives_one_message_and_no_questions(world):
    world.planner.add([session("DSA"), session("ML"), Task("Call home", MOMENT, SAT, start=t(SAT, "12:00"), id="Call home")])
    world.at(SAT, "09:30").at(SAT, "15:00")
    assert [c[0] for c in world.cards] == [NOTICE]
    assert world.text() == "DSA moved to 3 PM. ML moved to 4:10 PM. Call home missed."


def test_ada_closed_overnight_handles_it_on_the_next_start(world):
    world.planner.add([session("DSA"), session("Run", 30, repeat="daily")])
    world.now = t(SUN, "09:00")
    world.open()
    world.planner.tick()
    assert times(world.plan, "DSA") == ["27 10:40-11:40"]  # after Sunday's own run
    assert world.plan.tasks["Run"].state == MISSED
    assert world.text() == "DSA moved to 10:40 AM. Run missed."


def test_a_restart_in_the_middle_of_rearranging_picks_it_up(world):
    world.planner.add([session("DSA")])
    world.at(SAT, "11:00")
    world.planner.run = lambda *a: None  # ADA is closed before the answer comes
    world.planner.answer(world.block("DSA").id, "no")
    world.open()
    world.planner.tick()
    assert times(world.plan, "DSA") == ["26 11:00-12:00"]


def test_a_deadline_with_part_of_the_work_done(world):
    world.planner.add([deadline("Notes", 120, t(SUN, "18:00"))])
    first, second = world.plan.of("Notes")
    world.planner.tick_off(first.id)
    assert world.plan.tasks["Notes"].state == OPEN
    assert world.planner.look(SAT)["rows"][1]["due"] == "due tomorrow 6 PM, 1h of work left"
    world.planner.tick_off(second.id)
    assert world.plan.tasks["Notes"].state == DONE


def test_finishing_a_deadline_early_frees_the_time(world):
    world.planner.add([deadline("Notes", 240, t(SUN, "18:00"))])
    world.planner.finish("Notes")
    assert world.plan.tasks["Notes"].state == DONE and not world.plan.of("Notes", PLANNED)


def test_a_deadline_that_passes_with_work_left_is_missed(world):
    world.planner.add([deadline("Notes", 60, t(SAT, "11:00"))])
    world.at(SAT, "10:30").at(SAT, "11:00")
    world.planner.answer(world.block("Notes").id, "no")
    assert world.plan.tasks["Notes"].state == MISSED and world.text() == "Notes missed."


def test_moved_three_times_then_ada_asks(world):
    world.planner.add([session("DSA", 30, start=t(SAT, "10:00"))])
    for _ in range(4):
        world.now = world.plan.of("DSA", PLANNED)[0].end
        world.planner.tick()
        world.planner.answer(world.plan.of("DSA", PLANNED)[0].id, "no")
    assert world.cards[-1] == (QUESTION, "DSA") and world.planner.question("DSA")[0] == "decide"
    assert world.rows()[-1] == ("DSA", "decide")
    world.planner.decide("DSA", "now")
    assert world.rows() == [("DSA", "now")] and world.plan.tasks["DSA"].moves == 0


@pytest.mark.parametrize("choice", ["smaller", "drop"])
def test_make_it_smaller_or_drop_it(world, choice):
    world.planner.add([session("DSA", 60, priority="high")])
    asking = replace(world.plan.tasks["DSA"], asking=True, moves=3)
    world.planner.plan = world.plan.without(lambda b: True).with_task(asking)
    world.planner.decide("DSA", choice)
    if choice == "drop":
        assert world.plan.tasks["DSA"].state == DROPPED
    else:
        assert world.block("DSA").minutes == 30


def test_dropped_tasks_can_be_restored(world):
    world.planner.add([session("DSA")])
    world.planner.drop("DSA")
    assert world.rows() == [] and world.planner.look()["dropped"][0]["title"] == "DSA"
    world.planner.restore("DSA")
    assert world.rows() == [("DSA", "upcoming")] and not world.planner.look()["dropped"]


def test_undo_goes_back_step_by_step_and_never_out_of_order(world):
    world.planner.add([session("DSA")])
    first = world.planner.message()["undo"]
    world.planner.add([session("ML")])
    with pytest.raises(Refused):
        world.planner.undo(first)
    world.planner.undo(world.planner.message()["undo"])
    assert list(world.plan.tasks) == ["DSA"]


def test_editing_times(world):
    world.planner.add([session("DSA"), session("ML")])
    world.planner.edit("DSA", replace(world.plan.tasks["DSA"], start=t(SAT, "18:00")))
    assert times(world.plan, "DSA") == ["26 18:00-19:00"]
    world.planner.edit("DSA", replace(world.plan.tasks["DSA"], minutes=90))
    assert times(world.plan, "DSA") == ["26 18:00-19:30"]
    world.planner.edit("DSA", replace(world.plan.tasks["DSA"], title="DSA sheet", link="https://x.in/"))
    assert world.plan.tasks["DSA"].title == "DSA sheet" and times(world.plan, "DSA") == ["26 18:00-19:30"]
    with pytest.raises(Refused):
        world.planner.edit("DSA", replace(world.plan.tasks["DSA"], start=t(SAT, "05:00")))


def test_making_the_running_task_longer_keeps_its_start(world):
    world.planner.add([session("DSA"), session("ML")])
    world.at(SAT, "10:20")
    world.planner.edit("DSA", replace(world.plan.tasks["DSA"], minutes=90))
    assert times(world.plan, "DSA") == ["26 10:00-11:30"] and times(world.plan, "ML") == ["26 11:40-12:40"]


def test_making_a_later_task_longer_keeps_its_place_and_moves_the_others(world):
    world.planner.add([session("DSA"), session("ML"), session("Reading", 30)])
    world.planner.edit("ML", replace(world.plan.tasks["ML"], minutes=120))
    assert times(world.plan, "ML") == ["26 11:10-13:10"] and times(world.plan, "Reading") == ["26 13:20-13:50"]


def test_move_up_and_down(world):
    world.planner.add([session("A", 60), session("B", 30), session("C", 30)])
    world.planner.reorder("C", SAT, up=True)
    assert [title for title, _ in world.rows()] == ["A", "C", "B"]
    world.planner.reorder("A", SAT, before="B")
    assert [title for title, _ in world.rows()] == ["C", "A", "B"]
    world.planner.reorder("C", SAT, up=True)
    assert world.text() == "C doesn't fit earlier."


def test_the_current_task_follows_the_timetable(world):
    task = lambda: (world.store.get("task") or {}).get("title")
    world.planner.add([session("DSA", link="https://x.in/"), session("ML"),
                       Task("Call home", MOMENT, SAT, start=t(SAT, "09:30"), id="Call home")])
    assert task() == "DSA"                       # the next one, and moments don't count
    world.at(SAT, "10:30")
    assert world.store.get("task")["link"] == "https://x.in/"
    world.planner.set_task("Assignment", "")     # work on something else
    world.at(SAT, "10:45")
    assert task() == "Assignment"
    world.at(SAT, "11:10")                       # until the next block starts
    assert task() == "ML"
    world.planner.set_task("Assignment", "")
    world.planner.set_task("", "")
    assert task() == "ML"


def test_when_the_next_task_starts(world):
    assert world.planner.coming() is None
    world.planner.add([session("Micrograd", start=t(SUN, "10:00"), day=SUN), Task("Wake up", MOMENT, SUN, start=t(SUN, "07:00"), id="w")])
    assert world.planner.coming() == {"title": "Micrograd", "when": "tomorrow 10 AM", "running": False}
    world.at(SUN, "10:20")
    assert world.planner.coming() is None
    world.planner.add([session("DSA", start=t(SUN, "18:30"), day=SUN)])
    assert world.planner.coming() == {"title": "DSA", "when": "6:30 PM", "running": True}


def test_a_task_set_before_there_was_a_timetable_stays(world):
    world.store.set("task", {"title": "Micrograd", "link": ""})
    world.at(SAT, "10:00")
    assert world.store.get("task")["title"] == "Micrograd"


def test_the_models_choice_is_used_and_shown(tmp_path):
    world = World(tmp_path, t(SAT, "09:00"), lambda *a: [Choice("move", "DSA", "your notes come first", start=t(SAT, "20:00"))])
    world.planner.add([session("DSA")])
    world.at(SAT, "11:00")
    world.planner.answer(world.block("DSA").id, "no")
    assert times(world.plan, "DSA") == ["26 20:00-21:00"]
    assert world.planner.look()["rows"][-2]["note"] == "Moved to 8 PM: your notes come first"
    assert (world.planner.message()["by"], world.planner.message()["why"]) == ("Sarvam 105B", "your notes come first")


def test_a_choice_by_the_backup_says_so(tmp_path):
    world = World(tmp_path, t(SAT, "09:00"), lambda *a: Answer([Choice("move", "DSA", "your notes come first", start=t(SAT, "20:00"))], "Gemma 4"))
    world.planner.add([session("DSA")])
    world.at(SAT, "11:00")
    world.planner.answer(world.block("DSA").id, "no")
    assert world.planner.message()["by"] == "Gemma 4"


@pytest.mark.parametrize("answer", [
    [Choice("move", "DSA", start=t(SAT, "05:00"))], [Choice("drop", "DSA")], [Choice("move", "invented")],
    TimeoutError(), ValueError("not JSON")])
def test_a_bad_or_missing_answer_from_the_model_falls_back_to_the_rules(tmp_path, answer):
    def choose(*_):
        if isinstance(answer, Exception):
            raise answer
        return answer
    world = World(tmp_path, t(SAT, "09:00"), choose)
    world.planner.add([session("DSA")])
    world.at(SAT, "11:00")
    world.planner.answer(world.block("DSA").id, "no")
    assert times(world.plan, "DSA") == ["26 11:00-12:00"] and world.planner.message()["by"] == ""


def test_stopping_a_repeating_task(world):
    world.planner.add([session("Run", 30, repeat="daily")])
    copies = lambda: [x for x in world.plan.tasks.values() if x.state == OPEN]
    assert len(copies()) == 7
    world.planner.drop("Run")
    assert len(copies()) == 6
    second = copies()[0]
    world.planner.delete(second.id, coming=True)
    assert copies() == []
    world.at(SUN, "09:00")
    assert copies() == []


def test_new_free_hours_replan_the_day(world):
    world.planner.add([session("DSA")])
    world.store.set("settings", {**FREE, "weekend": ["14:00", "23:00"]})
    world.planner.replan()
    assert times(world.plan, "DSA") == ["26 14:00-15:00"]


def test_overlapping_fixed_tasks_give_a_warning(world):
    world.planner.add([session("Class", 60, start=t(SAT, "12:00")), session("Gym", 60, start=t(SAT, "12:30"))])
    assert world.planner.look(SAT)["warnings"] == ["Class and Gym overlap from 12:30 PM to 1 PM."]


def test_free_time_shows_as_rows(world):
    world.planner.add([session("DSA", 60, start=t(SAT, "12:00"))])
    free = [(r["start"], r["end"]) for r in world.planner.look(SAT)["rows"] if r.get("free")]
    assert free == [(t(SAT, "10:00"), t(SAT, "12:00")), (t(SAT, "13:00"), t(SAT, "23:00"))]


def test_effective_time_between_two_moments(tmp_path):
    from backend.focus.tracker import Tracker
    store = Store(tmp_path)
    tracker = Tracker(store)
    tracker.start(1000)
    store.add_event(tracker.session, Event(1000, 1600, "code.exe"))
    assert tracker.effective_between(1300, 2000) == 300
    assert tracker.effective_between(1700, 2000) == 0


def test_an_answer_about_something_that_has_not_started_changes_nothing(world):
    world.planner.add([Task("Wake up", MOMENT, SUN, start=t(SUN, "07:00"), id="Wake up"), session("A", 60)])
    before = world.plan
    for title in ("Wake up", "A"):
        for said in ("more", "no"):
            world.planner.answer(world.block(title).id, said)
    assert world.plan == before


def test_the_robot_hears_when_i_finish_something(world):
    cheers = []
    world.planner.on_done = lambda task: cheers.append(task.title)
    world.planner.add([session("DSA"), deadline("Notes", 120, t(SUN, "18:00"))])
    world.planner.tick_off(world.block("DSA").id)
    assert len(cheers) == 1
    world.planner.tick_off(world.block("DSA").id, False)  # not done after all
    assert len(cheers) == 1
    world.planner.finish("Notes")
    world.planner.finish("Notes")  # already done
    assert cheers == ["DSA", "Notes"]


def test_not_done_only_counts_for_something_that_is_ticked(world):
    """An older window can still show a tick. This made the same block twice, and then nothing could be saved."""
    world.at(SAT, "10:00").planner.add([Task("Gym", SESSION, str(SAT), 60)])
    missed = world.plan.blocks[0]
    world.planner.answer(missed.id, "no")
    before = world.plan
    world.planner.tick_off(missed.id, False)
    assert world.plan == before and len({b.id for b in before.blocks}) == len(before.blocks)
