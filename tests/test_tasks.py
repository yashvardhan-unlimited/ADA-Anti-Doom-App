"""Tasks the way Google Tasks has them: a start and a deadline, one list of everything, and a week."""
import pytest

from backend.planner import view
from backend.planner.planner import Refused
from backend.planner.schedule import (CHECK, DEADLINE, DONE, MISSED, MOMENT, OPEN, PLANNED, SESSION, Task, add_copies,
                                      as_day, settle)
from backend.planner.rearrange import Choice
from tests.test_plan_api import DSA, add, client, rows  # noqa: F401 (client is a fixture)
from tests.test_planner import World
from tests.test_schedule import FRI, HOURS, SAT, SUN, deadline, plan_of, session, t, times

MON, NEXT_SAT = "2026-12-28", "2027-01-02"


@pytest.fixture
def world(tmp_path):
    return World(tmp_path, t(SAT, "10:00"))


def listed(world):
    return {r["title"]: r for r in view.task_list(world.plan, world.now, world.planner.hours())}


# --- A start and a deadline ---

def test_a_task_can_have_a_start_and_a_deadline(client):
    assert add(client, {**DSA, "start": "10:00", "due": f"{SUN}T18:00"}).status_code == 200
    row = rows(client)[0]
    assert (row["start"], row["form"]["due"], row["due"]) == (t(SAT, "10:00"), f"{SUN}T18:00", "due tomorrow 6 PM")


@pytest.mark.parametrize("wrong", [{"start": "10:00", "due": f"{SAT}T10:30"}, {"start": "10:00", "due": f"{SAT}T09:30"},
                                   {"kind": "deadline", "day": MON, "due": f"{SUN}T18:00"}])
def test_a_task_cant_end_after_its_deadline(client, wrong):
    assert "deadline" in add(client, {**DSA, **wrong}).json()["detail"]


def test_a_missed_start_moves_to_a_time_before_the_deadline(world):
    world.planner.add([session("Class", 600, start=t(SAT, "12:00")),
                       session("DSA", 60, start=t(SAT, "10:00"), due=t(SUN, "12:00"), priority="high")])
    world.at(SAT, "11:00")
    world.planner.answer(world.block("DSA").id, "no")
    assert times(world.plan, "DSA") == ["27 10:00-11:00"]  # 60 minutes don't fit before the class


def test_a_missed_start_without_room_before_the_deadline_says_so_and_ends_as_missed(world):
    world.planner.add([session("DSA", 60, start=t(SAT, "10:00"), due=t(SAT, "11:30"), priority="high")])
    world.at(SAT, "11:00")
    world.planner.answer(world.block("DSA").id, "no")
    assert "doesn't fit before it's due" in listed(world)["DSA"]["note"]
    world.at(SAT, "11:31")
    assert world.plan.tasks["DSA"].state == MISSED


def test_deadline_work_starts_on_the_day_i_chose():
    plan = plan_of(deadline("Notes", 60, t(MON, "23:00"), day=SUN))
    assert times(plan, "Notes") == ["27 10:00-11:00"]


def test_a_deadline_from_yesterday_can_still_be_changed(world):
    world.planner.add([deadline("Notes", 60, t(MON, "22:00"), day=SAT)])
    world.at(SAT, "10:01")
    world.now = t(SUN, "09:00")
    world.planner.edit("Notes", deadline("Notes", 120, t(MON, "22:00"), day=SAT))
    assert world.plan.tasks["Notes"].minutes == 120


# --- Completing and taking it back ---

def test_completing_and_reopening_a_task_from_the_list(client):
    add(client, DSA)
    task = rows(client)[0]["task"]
    assert client.post(f"/api/tasks/{task}/finish").status_code == 200
    done = client.get("/api/tasks").json()["tasks"]
    assert [(r["status"], r["group"]) for r in done] == [("done", "done")] and done[0]["finished"] == t(SAT, "08:59")
    assert client.post(f"/api/tasks/{task}/reopen").status_code == 200
    again = client.get("/api/tasks").json()["tasks"][0]
    assert (again["group"], again["start"], again["finished"]) == (SAT, t(SAT, "09:00"), None)


def test_reopening_a_deadline_plans_the_rest_of_its_work_again(world):
    world.planner.add([deadline("Notes", 180, t(SUN, "22:00"))])
    before = times(world.plan, "Notes")
    world.planner.finish("Notes")
    assert world.plan.tasks["Notes"].state == DONE and times(world.plan, "Notes") == []
    world.planner.reopen("Notes")
    assert world.plan.tasks["Notes"].state == OPEN and times(world.plan, "Notes") == before


def test_a_missed_task_can_still_be_completed_and_is_not_missed_any_more(world):
    world.planner.add([Task("Call home", MOMENT, SAT, start=t(SAT, "10:30"), id="Call")])
    world.at(SAT, "11:30")
    assert listed(world)["Call home"]["group"] == "needs"
    world.planner.finish("Call")
    assert listed(world)["Call home"]["group"] == "done"
    todo, done = view.rows(world.plan, as_day(SAT), world.now, world.planner.hours())
    assert not todo and [r["status"] for r in done] == ["done"]


def test_only_a_completed_task_can_be_reopened(world):
    world.planner.add([session("DSA", 60)])
    world.planner.reopen("DSA")
    assert world.plan.tasks["DSA"].state == OPEN and len(world.plan.of("DSA")) == 1


# --- The list of everything ---

def test_the_list_groups_tasks_by_day_and_puts_questions_first(world):
    world.planner.add([session("Later", 60, start=t(SUN, "12:00"), day=SUN), session("Now", 60), session("Too long", 1000)])
    found = listed(world)
    assert [found[n]["group"] for n in ("Now", "Later", "Too long")] == [SAT, SUN, "needs"]
    world.at(SAT, "11:01")  # "Now" has ended
    assert (listed(world)["Now"]["status"], listed(world)["Now"]["group"]) == ("asking", "needs")
    world.planner.drop("Now")
    assert "Now" not in listed(world)


def test_a_repeating_task_is_listed_once_with_its_next_time(world):
    world.planner.add([session("Gym", 60, start=t(SAT, "18:00"), repeat="daily")])
    gym = [r for r in view.task_list(world.plan, world.now, world.planner.hours()) if r["title"] == "Gym"]
    assert [r["start"] for r in gym] == [t(SAT, "18:00")]
    world.planner.finish("Gym")
    gym = [(r["group"], r["start"]) for r in view.task_list(world.plan, world.now, world.planner.hours())]
    assert gym == [(SUN, t(SUN, "18:00")), ("done", t(SAT, "18:00"))]


# --- The week ---

def test_the_week_runs_from_monday_to_sunday(client):
    add(client, DSA, {**DSA, "title": "ML", "day": SUN, "start": "12:00"})
    week = client.get(f"/api/week?day={SAT}").json()
    assert [d["day"] for d in week["days"]] == [f"2026-12-{n}" for n in range(21, 28)]
    assert [[r["title"] for r in d["rows"]] for d in week["days"][-2:]] == [["DSA"], ["ML"]]
    assert week["days"][-1]["free"] == [t(SUN, "09:00"), t(SUN, "23:30")]


# --- A class every week ---

def test_a_weekly_task_comes_back_on_the_same_day_of_the_week():
    plan = add_copies(plan_of(session("Class", 60, start=t(SAT, "11:00"), repeat="weekly", series="s")), t(SAT, "10:00"), HOURS)
    assert [task.day for task in plan.tasks.values()] == [SAT, NEXT_SAT]
    assert [task.start for task in plan.tasks.values()] == [t(SAT, "11:00"), t(NEXT_SAT, "11:00")]


@pytest.mark.parametrize("repeat", ["weekly", "daily"])
def test_moving_one_class_to_another_day_doesnt_bring_the_old_one_back(world, repeat):
    world.planner.add([session("Class", 60, start=t(SUN, "11:00"), day=SUN, repeat=repeat)])
    count = len(world.plan.tasks)
    series = world.plan.tasks["Class"].series
    world.planner.edit("Class", session("Class", 60, start=t(MON, "20:00"), day=MON, repeat=repeat))
    world.at(SAT, "10:05")
    assert len(world.plan.tasks) == count and not [x for x in world.plan.tasks.values() if x.day == SUN]
    assert world.plan.tasks["Class"].series == series
    world.now = t("2027-01-04", "09:00")  # and later copies are still on a Sunday
    world.planner.tick()
    if repeat == "weekly":
        assert {as_day(x.day).weekday() for x in world.plan.tasks.values() if x.id != "Class"} == {6}


def test_a_restored_copy_doesnt_take_the_place_of_the_next_days_copy(world):
    world.planner.add([session("Gym", 60, repeat="daily")])
    world.planner.drop("Gym")
    world.now = t(SUN, "10:00")
    world.planner.restore("Gym")  # now it's on Sunday, which has its own copy
    slots = [x.origin for x in world.plan.tasks.values()]
    assert slots[0] == SAT and len(set(slots)) == len(slots)


# --- Deleting ---

def test_a_deleted_task_is_gone_and_undo_brings_it_back(world):
    world.planner.add([session("DSA"), session("ML")])
    before = world.plan
    world.planner.delete("DSA")
    look = world.planner.look()
    assert [r["title"] for r in look["rows"] if "title" in r] == ["ML"] and look["dropped"] == []
    assert list(world.plan.tasks) == ["ML"] and {b.task for b in world.plan.blocks} == {"ML"}
    assert "DSA deleted" in world.text()
    world.open()
    assert list(world.plan.tasks) == ["ML"]  # also after a restart
    world.planner.undo(world.planner.message()["undo"])
    assert world.plan == before


def test_any_task_can_be_deleted(world):
    world.planner.add([session("Done"), session("Now", start=t(SAT, "10:00")), deadline("Notes", 200, t(SUN, "18:00")),
                       Task("Call", MOMENT, SAT, start=t(SAT, "12:00"), id="Call"), session("Dropped")])
    world.planner.finish("Done")
    world.planner.drop("Dropped")
    world.at(SAT, "11:01")  # ADA asks if "Now" is finished
    assert world.planner.look()["dropped"]
    for name in ("Done", "Now", "Notes", "Call", "Dropped"):
        world.planner.delete(name)
        world.planner.tick(), world.planner.look(), world.planner.tasks(), world.planner.week()
    assert not world.plan.tasks and not world.plan.blocks and not world.planner.look()["dropped"]


def test_deleting_one_copy_of_a_repeating_task_leaves_the_others(world):
    world.planner.add([session("Gym", 60, repeat="daily")])
    copies = [x for x in world.plan.tasks.values()]
    world.planner.delete(copies[-1].id)  # the newest is the one that later copies are made from
    world.planner.delete("Gym")
    world.planner.tick()
    assert world.planner.look()["dropped"] == [] and "Gym" not in [r[0] for r in world.rows()]
    shown = lambda: [x.day for x in world.plan.tasks.values() if x.state == OPEN]
    assert shown() == [x.day for x in copies[1:-1]]
    world.now = t(SUN, "10:00")
    world.planner.tick()
    assert len(shown()) == len(copies) - 1 and not world.plan.tasks[list(world.plan.tasks)[-1]].deleted


def test_deleting_every_coming_copy_ends_the_series(world):
    world.planner.add([session("Gym", 60, repeat="daily")])
    second = list(world.plan.tasks)[1]
    world.planner.delete(second, coming=True)
    world.now = t(SUN, "10:00")
    world.planner.tick()
    assert list(world.plan.tasks) == ["Gym"]


def test_a_task_deleted_while_the_ai_is_thinking(world):
    world.planner.add([session("DSA", start=t(SAT, "10:00")), session("ML")])

    def choose(plan, now, hours):
        world.planner.delete("DSA")
        return [Choice("move", "DSA", "it is due first", t(SAT, "15:00"))]
    world.planner.choose = choose
    world.at(SAT, "10:00")
    world.planner.answer(world.block("DSA").id, "no")
    world.planner.tick()
    assert list(world.plan.tasks) == ["ML"]
