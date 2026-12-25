import random
from dataclasses import replace
from datetime import datetime

import pytest

from backend.planner.schedule import (CHECK, DEADLINE, DONE, DROPPED, MISSED, MOMENT, PLANNED, SESSION, Block, Hours, Plan, Task,
                                      add_copies, allowed, at, day_of, day_range, lacking, missing, overlaps, own_order,
                                      settle)

HOURS = Hours(("17:00", "23:00"), ("10:00", "23:00"), 10)
FRI, SAT, SUN = "2026-12-25", "2026-12-26", "2026-12-27"  # Friday is a weekday


def t(day, clock):
    return datetime.fromisoformat(f"{day}T{clock}").timestamp()


def session(title, minutes=60, day=SAT, **more):
    return Task(title, SESSION, day, minutes, id=title, **more)


def deadline(title, minutes, due, day=SAT, **more):
    return Task(title, DEADLINE, day, minutes, due=due, id=title, **more)


def plan_of(*tasks, now=t(SAT, "10:00"), hours=HOURS, **more):
    return settle(Plan().with_task(*tasks), now, hours, **more)


def times(plan, title):
    clock = lambda x: datetime.fromtimestamp(x).strftime("%d %H:%M")
    return [f"{clock(b.start)}-{clock(b.end)[3:]}" for b in plan.of(title, PLANNED)]


def test_a_moment_stays_at_its_time_even_outside_free_hours():
    plan = plan_of(Task("Wake up", MOMENT, SUN, start=t(SUN, "07:00"), id="Wake up"))
    assert times(plan, "Wake up") == ["27 07:00-07:00"]


def test_a_session_with_a_start_is_fixed_and_others_go_around_it_with_a_gap():
    plan = plan_of(session("DSA", 60), session("Class", 60, start=t(SAT, "10:30")))
    assert times(plan, "Class") == ["26 10:30-11:30"]
    assert times(plan, "DSA") == ["26 11:40-12:40"]


def test_flexible_sessions_keep_the_order_i_gave_them():
    # Reading would fit before the class, but Micrograd comes first.
    plan = plan_of(session("Class", 60, start=t(SAT, "10:45")), session("Micrograd", 60), session("Reading", 25))
    assert times(plan, "Micrograd") == ["26 11:55-12:55"]
    assert times(plan, "Reading") == ["26 13:05-13:30"]


def test_new_tasks_leave_the_others_where_they_are():
    plan = plan_of(session("DSA", 60, not_before=t(SAT, "18:00")))
    plan = settle(plan.with_task(session("Micrograd", 60)), t(SAT, "10:00"), HOURS)
    assert times(plan, "DSA") == ["26 18:00-19:00"]
    assert times(plan, "Micrograd") == ["26 10:00-11:00"]


def test_dont_start_before():
    assert times(plan_of(session("DSA", 60, not_before=t(SAT, "15:20"))), "DSA") == ["26 15:20-16:20"]


def test_times_start_on_five_minutes():
    assert times(plan_of(session("DSA"), now=t(SAT, "12:01") + 7), "DSA") == ["26 12:05-13:05"]


def test_a_new_order_gives_new_times():
    plan = plan_of(session("A", 60), session("B", 30))
    plan = settle(plan, t(SAT, "09:00"), HOURS, order=["B", "A"])
    assert times(plan, "B") == ["26 10:00-10:30"] and times(plan, "A") == ["26 10:40-11:40"]


def test_a_running_block_stays_when_the_order_changes():
    plan = plan_of(session("A", 60), session("B", 30), session("C", 30))
    plan = settle(plan, t(SAT, "10:20"), HOURS, order=["C", "B", "A"])
    assert times(plan, "A") == ["26 10:00-11:00"]
    assert times(plan, "C") == ["26 11:10-11:40"]


def test_short_deadline_work_is_one_block_before_the_due_time():
    assert times(plan_of(deadline("Notes", 90, t(SAT, "18:00"))), "Notes") == ["26 10:00-11:30"]


def test_long_deadline_work_is_split_into_blocks_of_25_to_90_minutes():
    plan = plan_of(deadline("Notes", 200, t(SUN, "18:00")))
    lengths = [b.minutes for b in plan.of("Notes")]
    assert sum(lengths) == 200 and len(lengths) == 3
    assert all(25 <= n <= 90 for n in lengths)


def test_a_deadline_is_split_over_two_days():
    plan = plan_of(deadline("Notes", 240, t(SUN, "18:00")), now=t(SAT, "20:00"))
    days = [day_of(b.start, HOURS).isoformat() for b in plan.of("Notes")]
    assert set(days) == {SAT, SUN} and not missing(plan, plan.tasks["Notes"])
    assert max(b.end for b in plan.of("Notes")) <= t(SUN, "18:00")


def test_a_deadline_that_cant_fit_gets_what_there_is_and_the_rest_is_missing():
    plan = plan_of(deadline("Notes", 300, t(SAT, "12:00")))
    assert missing(plan, plan.tasks["Notes"]) == 300 - sum(b.minutes for b in plan.of("Notes"))
    assert max(b.end for b in plan.of("Notes")) <= t(SAT, "12:00")
    assert lacking(plan) == [plan.tasks["Notes"]]


def test_free_hours_past_midnight_belong_to_the_day_they_started():
    late = Hours(("20:00", "01:30"), ("20:00", "01:30"), 10)
    plan = plan_of(session("DSA", 120, day=FRI), now=t(FRI, "23:10"), hours=late)
    assert times(plan, "DSA") == ["25 23:10-01:10"]
    assert day_of(t(SAT, "00:30"), late).isoformat() == FRI
    assert day_of(t(SAT, "01:30"), late).isoformat() == SAT
    assert at(FRI, "00:45", late) == t(SAT, "00:45")
    assert at(FRI, "09:00", late) == t(FRI, "09:00")
    assert day_range(FRI, late) == (t(FRI, "01:30"), t(SAT, "01:30"))


def test_weekdays_and_weekends_have_their_own_hours():
    assert times(plan_of(session("A", 30, day=FRI), now=t(FRI, "09:00")), "A") == ["25 17:00-17:30"]


def test_a_session_that_has_no_room_today_goes_to_tomorrow():
    plan = plan_of(session("DSA", 120), now=t(SAT, "22:00"))
    assert times(plan, "DSA") == ["27 10:00-12:00"]
    assert plan.tasks["DSA"].day == SUN


def test_a_session_longer_than_any_day_is_reported():
    assert [x.title for x in lacking(plan_of(session("DSA", 14 * 60)))] == ["DSA"]


def test_when_space_is_short_the_deadline_goes_first_then_priority():
    now = t(SAT, "20:00")  # three hours left
    plan = plan_of(session("Low", 60, priority="low"), session("High", 60, priority="high"),
                   deadline("Notes", 90, t(SAT, "22:00")), now=now)
    assert times(plan, "Notes") == ["26 20:00-21:30"]
    assert times(plan, "High") == ["26 21:40-22:40"]
    assert times(plan, "Low")[0].startswith("27")


def test_a_fixed_session_pushes_flexible_ones_away():
    plan = plan_of(session("DSA", 60))
    plan = settle(plan.with_task(session("Class", 60, start=t(SAT, "10:30"))), t(SAT, "09:00"), HOURS)
    assert times(plan, "Class") == ["26 10:30-11:30"] and times(plan, "DSA") == ["26 11:40-12:40"]


def test_a_missed_block_never_replaces_a_new_one_at_the_same_time():
    plan = plan_of(session("DSA", 60))
    plan = plan.with_block(replace(plan.of("DSA")[0], state=MISSED))
    assert times(settle(plan, t(SAT, "09:00"), HOURS), "DSA") == ["26 10:00-11:00"]


def test_overlapping_fixed_sessions_both_stay():
    plan = plan_of(session("A", 60, start=t(SAT, "12:00")), session("B", 60, start=t(SAT, "12:30")))
    assert times(plan, "A") == ["26 12:00-13:00"] and times(plan, "B") == ["26 12:30-13:30"]
    assert len(overlaps(plan)) == 1


def test_new_free_hours_move_blocks_that_no_longer_fit():
    plan = plan_of(session("DSA", 60))
    plan = settle(plan, t(SAT, "09:00"), replace(HOURS, weekend=("15:00", "23:00")))
    assert times(plan, "DSA") == ["26 15:00-16:00"]


def test_done_work_counts_and_only_the_rest_is_placed():
    plan = plan_of(deadline("Notes", 120, t(SUN, "18:00")))
    first = plan.of("Notes")[0]
    plan = plan.with_block(replace(first, state=DONE)).without(lambda b: b.state == PLANNED)
    plan = settle(plan, t(SAT, "14:00"), HOURS)
    assert sum(b.minutes for b in plan.of("Notes", PLANNED)) == 60


def test_repeating_tasks_get_a_copy_for_each_day_only_once():
    now = t(FRI, "09:00")
    daily = Task("Run", MOMENT, FRI, start=t(FRI, "18:00"), repeat="daily", series="s", id="Run")
    work = session("Class notes", 30, day=FRI, repeat="weekdays", series="w")
    plan = add_copies(Plan().with_task(daily, work), now, HOURS)
    assert add_copies(plan, now, HOURS) == plan
    runs = [x for x in plan.tasks.values() if x.series == "s"]
    assert len(runs) == 7 and runs[1].day == SAT and runs[1].start == t(SAT, "18:00")
    assert SAT not in [x.day for x in plan.tasks.values() if x.series == "w"]
    dropped = plan.with_task(replace(runs[1], state=DROPPED))
    assert add_copies(dropped, now, HOURS) == dropped


@pytest.mark.parametrize("seed", range(150))
def test_random_days_never_break_the_basic_rules(seed):
    pick = random.Random(seed)
    hours = Hours(("17:00", pick.choice(["23:00", "01:00"])), ("10:00", pick.choice(["22:00", "02:00"])), pick.choice([0, 10]))
    now = t(pick.choice([FRI, SAT]), f"{pick.randint(8, 22):02}:{pick.randint(10, 59)}")
    today = day_of(now, hours).isoformat()
    tasks = []
    for n in range(pick.randint(1, 9)):
        kind = pick.choice([SESSION, SESSION, DEADLINE])
        tasks.append(Task(f"T{n}", kind, today, pick.randint(5, 48) * 5, priority=pick.choice(["high", "medium", "low"]),
                          due=now + pick.randint(1, 60) * 3600 if kind == DEADLINE else None, id=f"T{n}"))
    plan = settle(Plan().with_task(*tasks), now, hours)
    assert not overlaps(plan, now)
    for b in plan.blocks:
        assert allowed(plan, b, hours, now)
        if plan.tasks[b.task].kind == DEADLINE and plan.tasks[b.task].minutes >= 25:
            assert 25 <= b.minutes <= 90
    for task in tasks:
        placed = sum(b.minutes for b in plan.of(task.id))
        assert placed + missing(plan, plan.tasks[task.id]) == task.minutes
    assert settle(plan, now, hours) == plan or lacking(plan)


def test_reordering_never_gives_my_time_to_work_that_does_not_fit_anyway():
    now = t(SAT, "09:00")
    plan = plan_of(session("A", 60), session("B", 30), now=now).with_task(deadline("Huge", 3000, due=t(SUN, "20:00")))
    new = settle(plan, now, HOURS, order=["B", "A"])
    assert times(new, "B") == ["26 10:00-10:30"] and times(new, "A") == ["26 10:40-11:40"]
