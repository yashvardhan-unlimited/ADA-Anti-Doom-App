import random
from dataclasses import replace

import pytest

from backend.planner.rearrange import (Broken, Choice, advice, broken_rules, miss, overdue, rearrange, summary)
from backend.planner.schedule import (DEADLINE, DROPPED, MISSED, MOMENT, OPEN, PLANNED, SESSION, Hours, Plan, Task, day_of,
                                      missing, overlaps, settle)
from backend.planner.view import rows
from tests.test_schedule import HOURS, SAT, SUN, FRI, deadline, plan_of, session, t, times


def missed(plan, title, now):
    """The plan after the block of this task that has ended was missed."""
    block = [b for b in plan.of(title, PLANNED) if b.end <= now][0]
    return miss(plan, block)


def after_missing(plan, title, now, hours=HOURS, choices=()):
    return rearrange(missed(plan, title, now), now, hours, choices)


def said(plan, changes, now):
    return summary(changes, plan, now, HOURS)


def test_a_missed_session_goes_to_the_next_free_time_and_nothing_else_moves():
    plan = plan_of(session("DSA", 60), session("ML", 60))
    now = t(SAT, "11:01")
    new, changes = after_missing(plan, "DSA", now)
    assert times(new, "ML") == ["26 11:10-12:10"]
    assert times(new, "DSA") == ["26 12:20-13:20"]
    assert said(new, changes, now) == "DSA moved to 12:20 PM."
    assert new.tasks["DSA"].moves == 1 and new.tasks["ML"].moves == 0
    assert new.tasks["DSA"].reason == "Moved to 12:20 PM: the next free time"
    assert [b.moved for b in new.of("DSA", PLANNED)] == [True]


def test_a_missed_moment_is_only_marked_missed():
    plan = plan_of(Task("Wake up", MOMENT, SAT, start=t(SAT, "10:00"), id="Wake up"), session("DSA", 60))
    now = t(SAT, "10:40")
    new, changes = after_missing(plan, "Wake up", now)
    assert new.tasks["Wake up"].state == MISSED and not new.of("Wake up", PLANNED)
    assert times(new, "DSA") == times(plan, "DSA")


def test_a_missed_fixed_session_moves_but_other_fixed_ones_never_do():
    plan = plan_of(session("Class", 60, start=t(SAT, "10:00")), session("Gym", 60, start=t(SAT, "11:30")))
    new, _ = after_missing(plan, "Class", t(SAT, "11:00"))
    assert times(new, "Gym") == ["26 11:30-12:30"]
    assert times(new, "Class") == ["26 12:40-13:40"]


def test_high_is_never_shortened_or_dropped_it_takes_the_room_of_others():
    plan = plan_of(session("DSA", 120, priority="high"), session("ML", 60, priority="medium"),
                   session("Reading", 60, priority="low"), now=t(SAT, "18:00"))
    now = t(SAT, "20:05")  # under three hours left
    new, changes = after_missing(plan, "DSA", now)
    assert times(new, "DSA") == ["26 20:05-22:05"]
    assert new.tasks["DSA"].length == 120
    assert new.tasks["ML"].length == 45 and times(new, "ML") == ["26 22:15-23:00"]
    assert times(new, "Reading")[0].startswith("27")
    assert not broken_rules(missed(plan, "DSA", now), new, now, HOURS)


def test_medium_is_never_shorter_than_half_or_25_minutes():
    plan = plan_of(session("DSA", 60, priority="high"), session("ML", 120), now=t(SAT, "19:00"))
    now = t(SAT, "20:50")  # ML's first 40 minutes are running, so miss DSA only
    new, _ = after_missing(plan, "DSA", now)
    assert new.tasks["ML"].length == 120  # it already started, so it stays
    plan = plan_of(session("A", 60), now=t(SAT, "21:00"))
    new, _ = after_missing(plan, "A", t(SAT, "22:01"))
    assert new.tasks["A"].length == 55
    new, _ = after_missing(plan, "A", t(SAT, "22:29"))
    assert new.tasks["A"].length == 30
    new, _ = after_missing(plan, "A", t(SAT, "22:31"))
    assert new.tasks["A"].length == 60 and times(new, "A") == ["27 10:00-11:00"]


def test_low_moves_to_another_day_or_is_dropped_when_there_is_none():
    full = [session(f"Class {n}", 780, day=f"2026-12-{n}", start=t(f"2026-12-{n}", "10:00")) for n in (27, 28, 29, 30, 31)]
    full += [session(f"Class 0{n}", 780, day=f"2027-01-0{n}", start=t(f"2027-01-0{n}", "10:00")) for n in (1, 2, 3)]
    plan = plan_of(session("Reading", 60, priority="low"), *full, now=t(SAT, "21:30"))
    new, changes = after_missing(plan, "Reading", t(SAT, "22:40"))
    assert new.tasks["Reading"].state == DROPPED
    assert said(new, changes, t(SAT, "22:40")) == "Reading dropped."
    keep = replace(plan, tasks={**plan.tasks, "Reading": replace(plan.tasks["Reading"], priority="high")})
    new, changes = after_missing(keep, "Reading", t(SAT, "22:40"))
    assert new.tasks["Reading"].state == OPEN
    assert said(new, changes, t(SAT, "22:40")) == "No room for 1h of Reading."


def test_missed_deadline_work_is_placed_again_before_the_due_time():
    plan = plan_of(deadline("Notes", 120, t(SAT, "13:30")), session("DSA", 60, not_before=t(SAT, "12:20")))
    now = t(SAT, "11:01")
    new, changes = after_missing(plan, "Notes", now)
    assert max(b.end for b in new.of("Notes", PLANNED)) <= t(SAT, "13:30")
    assert missing(new, new.tasks["Notes"]) == 0
    assert new.tasks["DSA"].reason.endswith("Notes is due first")


def test_deadline_work_that_no_longer_fits_is_reported_with_advice():
    plan = plan_of(deadline("Notes", 60, t(SAT, "11:30")), session("Class", 20, start=t(SAT, "11:10")))
    now = t(SAT, "11:01")
    new, changes = after_missing(plan, "Notes", now)
    assert said(new, changes, now) == "No room for 1h of Notes."
    assert advice(new, new.tasks["Notes"], now, HOURS) == "Drop or move Class to make room, or lower the estimate."


def test_a_deadline_that_passed_is_missed():
    plan = plan_of(deadline("Notes", 60, t(SAT, "11:30")))
    assert overdue(plan, t(SAT, "11:29")).tasks["Notes"].state == OPEN
    gone = overdue(missed(plan, "Notes", t(SAT, "11:31")), t(SAT, "11:31"))
    assert gone.tasks["Notes"].state == MISSED


def test_after_three_moves_ada_asks_instead():
    plan = plan_of(session("DSA", 30))
    now = t(SAT, "10:31")
    for n in range(3):
        plan, changes = after_missing(plan, "DSA", now)
        assert plan.tasks["DSA"].moves == n + 1 and changes[0].kind == "moved"
        now = plan.of("DSA", PLANNED)[0].end + 60
    plan, changes = after_missing(plan, "DSA", now)
    assert changes[0].kind == "asking" and plan.tasks["DSA"].asking
    assert not plan.of("DSA", PLANNED)


def test_a_task_that_was_moved_three_times_is_left_alone():
    plan = plan_of(session("DSA", 120, priority="high"), session("ML", 60), now=t(SAT, "18:00"))
    plan = plan.with_task(replace(plan.tasks["ML"], moves=3))
    new, _ = after_missing(plan, "DSA", t(SAT, "20:05"))
    assert times(new, "ML") == times(plan, "ML")


def test_everything_missed_while_asleep_is_one_change():
    plan = plan_of(session("A", 60), session("B", 60), session("C", 60), session("D", 60))
    now = t(SAT, "14:45")
    asleep = plan
    for title in "ABCD":
        asleep = missed(asleep, title, now)
    new, changes = rearrange(asleep, now, HOURS)
    assert said(new, changes, now) == "A moved to 2:45 PM. B moved to 3:55 PM. C moved to 5:05 PM. 1 more change."


def test_yesterdays_missed_session_comes_to_today_but_a_repeating_one_doesnt():
    plan = plan_of(session("DSA", 60, day=FRI), session("Run", 30, day=FRI, repeat="daily", series="r"), now=t(FRI, "17:00"))
    now = t(SAT, "09:00")
    new, _ = rearrange(missed(missed(plan, "DSA", now), "Run", now), now, HOURS)
    assert times(new, "DSA") == ["26 10:00-11:00"]
    assert new.tasks["Run"].state == MISSED


# --- Choices made by the model ---

NOW = t(SAT, "11:01")


def choose(*choices, plan=None):
    plan = plan or plan_of(session("DSA", 60), session("ML", 60), session("Reading", 30, priority="low"),
                           session("Gym", 60, start=t(SAT, "18:00")))
    return after_missing(plan, "DSA", NOW, choices=choices)


def test_a_good_choice_is_followed_and_its_reason_is_kept():
    new, changes = choose(Choice("move", "DSA", "your notes are due first", start=t(SAT, "20:00")))
    assert times(new, "DSA") == ["26 20:00-21:00"]
    assert new.tasks["DSA"].reason == "Moved to 8 PM: your notes are due first"


def test_shorten_and_drop_follow_the_priorities():
    new, _ = choose(Choice("shorten", "ML", "short on time", minutes=30), Choice("drop", "Reading", "least important"))
    assert new.tasks["ML"].length == 30 and new.tasks["Reading"].state == DROPPED
    assert new.tasks["Reading"].reason == "Dropped: least important"


@pytest.mark.parametrize("choice", [
    Choice("move", "DSA", start=t(SAT, "09:00")),       # the past
    Choice("move", "DSA", start=t(SAT, "11:30")),       # over ML
    Choice("move", "DSA", start=t(SAT, "22:30")),       # past my free hours
    Choice("move", "DSA", start=t(SAT, "20:03")),       # not on five minutes
    Choice("move", "DSA", start=None),
    Choice("move", "Gym", start=t(SAT, "20:00")),       # fixed
    Choice("move", "nothing", start=t(SAT, "20:00")),   # invented
    Choice("shorten", "ML", minutes=20),                # under half
    Choice("shorten", "ML", minutes=60),                # not shorter
    Choice("shorten", "Reading", minutes=25),           # Low isn't shortened
    Choice("drop", "ML"),                               # Medium isn't dropped
    Choice("explode", "ML"),
])
def test_a_choice_that_breaks_a_rule_is_refused(choice):
    with pytest.raises(Broken):
        choose(choice)


def test_two_choices_for_the_same_time_are_refused():
    with pytest.raises(Broken):
        choose(Choice("move", "DSA", start=t(SAT, "20:00")), Choice("move", "ML", start=t(SAT, "20:30")))


@pytest.mark.parametrize("seed", range(200))
def test_random_misses_never_break_a_rule(seed):
    pick = random.Random(seed)
    hours = Hours(("17:00", "23:00"), ("10:00", pick.choice(["22:00", "01:00"])), 10)
    now = t(SAT, "10:00")
    tasks = []
    for n in range(pick.randint(2, 10)):
        kind = pick.choice([SESSION, SESSION, SESSION, DEADLINE, MOMENT])
        start = t(SAT, f"{pick.randint(10, 21)}:00") if kind == MOMENT or (kind == SESSION and pick.random() < .3) else None
        tasks.append(Task(f"T{n}", kind, SAT, 0 if kind == MOMENT else pick.randint(5, 36) * 5, start=start, id=f"T{n}",
                          priority=pick.choice(["high", "medium", "low"]), moves=pick.choice([0, 0, 0, 2, 3]),
                          due=now + pick.randint(2, 40) * 3600 if kind == DEADLINE else None))
    plan = settle(Plan().with_task(*tasks), now, hours)
    for _ in range(4):
        now += pick.randint(30, 200) * 60
        for b in plan.blocks:
            if b.state == PLANNED and b.end <= now:
                plan = miss(plan, b)
        before = overdue(plan, now)
        plan, changes = rearrange(before, now, hours)
        assert broken_rules(before, plan, now, hours) == []
        assert not any(x.missed for x in plan.tasks.values())
        assert all(x.moves <= 3 for x in plan.tasks.values())
        summary(changes, plan, now, hours)


def test_only_the_block_that_moved_last_says_so():
    plan = plan_of(deadline("Notes", 180, due=t(SUN, "20:00")), session("DSA", 60))
    first, second = plan.of("Notes", PLANNED)[:2]
    plan, _ = after_missing(plan, "Notes", first.end)
    plan, _ = after_missing(plan, "Notes", second.end)
    moved = [b for b in plan.of("Notes", PLANNED) if b.moved]
    assert len(moved) == 1 and plan.tasks["Notes"].moves == 2
    notes = [r["note"] for r in rows(plan, day_of(moved[0].start, HOURS), second.end, HOURS)[0] if r["task"] == "Notes"]
    assert sum(bool(note) for note in notes) == 1
