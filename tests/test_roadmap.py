"""Turn a goal into a plan: the plain code that puts it into the timetable, counts it and spreads what I missed. No Sarvam here."""
from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from backend import backup
from backend.goals import Goals
from backend.planner.planner import Planner
from backend.planner.schedule import DONE, OPEN, PLANNED, SESSION, Task, day_of, free_time, overlaps
from backend.roadmap import Roadmaps, questions
from backend.server import create_app
from backend.store import Store
from tests.test_schedule import t

ADA = {"X-ADA-Client": "t"}
MON = "2026-12-28"
day = lambda n: (date.fromisoformat(MON) + timedelta(days=n)).isoformat()


class World:
    def __init__(self, folder):
        self.now = t(MON, "08:00")
        self.store = Store(folder)
        self.store.set("settings", {"weekday": ["09:00", "23:00"], "weekend": ["09:00", "23:00"]})
        self.planner = Planner(self.store, clock=lambda: self.now, run=lambda job, *a: job(*a))
        self.goals = Goals(self.store, clock=lambda: self.now)
        self.roads = Roadmaps(self.planner)
        self.api = TestClient(create_app(self.store, planner=self.planner, goals=self.goals, roadmaps=self.roads), base_url="http://127.0.0.1", headers=ADA)

    def use(self, *topics, minutes=40, until=27, name="TOC"):
        """topics: (title, minutes), two in each week"""
        found = self.api.post("/api/roadmaps", json={"goal": "Finish the TOC syllabus", "name": name, "minutes": minutes, "until": day(until),
                                                     "topics": [{"title": title, "minutes": length, "week": n // 2} for n, (title, length) in enumerate(topics)]})
        assert found.status_code == 200, found.json()
        return found.json()

    def go(self, n, clock="08:00"):
        """The morning of this day, with ADA on since midnight."""
        self.now = t(day(n), clock)
        self.planner.tick()
        self.roads.tick()

    def mine(self, n=None):
        """(title, minutes) of the open work in the timetable on this day, or everything"""
        found = [(b, self.planner.plan.tasks[b.task]) for b in self.planner.plan.blocks if b.state == PLANNED]
        ids = {p["task"] for road in self.store.get("roadmaps", []) for topic in road["topics"] for p in topic["parts"]}
        return [(task.title, b.minutes) for b, task in found if task.id in ids and task.state == OPEN and (n is None or str(day_of(b.start, self.planner.hours())) == day(n))]

    def total(self, n):
        return sum(minutes for _, minutes in self.mine(n))

    def do(self, n):
        """I finish the work of this day."""
        for b in list(self.planner.plan.blocks):
            if b.state == PLANNED and str(day_of(b.start, self.planner.hours())) == day(n):
                self.now = b.end
                self.planner.tick_off(b.id)

    def look(self):
        return self.api.get("/api/roadmaps").json()["roads"][0]

    def check(self, most):
        """My rules hold for everything that ADA planned."""
        plan, hours = self.planner.plan, self.planner.hours()
        assert not overlaps(plan, self.now)
        for b in plan.blocks:
            start, end = free_time(day_of(b.start, hours), hours)
            assert start <= b.start and b.end <= end
        for n in range(40):
            assert self.total(n) <= most, (day(n), self.mine(n))


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


TEN = [(f"Topic {n}", 80) for n in range(10)]   # 800 minutes: 20 days of 40


def test_only_the_next_seven_days_go_into_the_timetable(world):
    world.use(*TEN)
    assert [world.total(n) for n in range(9)] == [40] * 7 + [0, 0]
    assert world.mine(0) == [("Topic 0", 40)] == world.mine(1) and world.mine(2) == [("Topic 1", 40)]
    world.check(40)
    assert world.planner.message()["undo"] is not None


def test_a_new_day_brings_one_more_day(world):
    world.use(*TEN)
    first = {(b.start, b.task) for b in world.planner.plan.blocks}
    world.do(0)
    world.go(1)
    assert [world.total(n) for n in range(1, 9)] == [40] * 7 + [0]
    assert {x for x in first if x[0] > world.now} <= {(b.start, b.task) for b in world.planner.plan.blocks}   # and nothing else moved


def test_progress_and_a_finished_task_ticks_its_topic(world):
    world.use(*[(f"Topic {n}", 40) for n in range(5)])
    assert (world.look()["done"], world.look()["percent"]) == (0, 0)
    world.do(0), world.do(1)
    found = world.look()
    assert (found["done"], found["of"], found["percent"]) == (2, 5, 40) and found["line"] == "TOC: 2 of 5 topics, 40%"
    assert [topic["done"] for topic in found["topics"]] == [True, True, False, False, False]


def test_a_topic_of_two_days_is_ticked_by_the_second(world):
    world.use(*TEN)
    world.do(0)
    assert world.look()["done"] == 0
    world.do(1)
    assert world.look()["done"] == 1


def test_unticking_the_task_unticks_the_topic(world):
    world.use(("One", 40), ("Two", 40))
    world.do(0)
    assert world.look()["done"] == 1
    [block] = [b for b in world.planner.plan.blocks if b.state == DONE]
    world.planner.tick_off(block.id, False)
    assert world.look()["done"] == 0


def test_a_missed_day_is_spread_over_the_next_ones(world):
    world.use(*TEN)
    world.go(1)
    assert [world.total(n) for n in range(1, 8)] == [60, 60, 40, 40, 40, 40, 40]
    assert world.mine(1)[0][0] == "Topic 0"   # in the order of the plan
    assert world.planner.message()["text"] == "TOC: You missed yesterday, so today is 20 minutes longer."
    assert world.look()["note"] == "You missed yesterday, so today is 20 minutes longer."
    world.check(60)


def test_catching_up_ends_when_nothing_is_missed_any_more(world):
    world.use(*TEN)
    world.go(1), world.do(1)
    world.go(2)
    assert world.total(2) == 60
    assert world.look()["note"] == "You're 20 minutes behind, so today is 20 minutes longer."
    world.do(2), world.go(3)
    assert [world.total(n) for n in range(3, 10)] == [40] * 7 and world.look()["note"] == ""


def test_three_missed_days(world):
    world.use(*TEN)
    world.go(3)
    assert [world.total(n) for n in range(3, 10)] == [60] * 6 + [40]
    assert world.look()["note"] == "You missed the last 3 days, so today is 20 minutes longer."
    world.check(60)


def test_never_more_than_one_and_a_half_times_whatever_i_miss(world):
    """Also while the timetable's own rule moves what I missed today."""
    world.use(*TEN, minutes=45, until=40)
    for n in range(12):
        for clock in ("08:00", "12:00", "18:00", "22:50"):
            world.go(n, clock)
            world.check(67)
        if n % 3 == 2:
            world.do(n)


@pytest.mark.parametrize("clock", ["09:40", "09:45", "09:50"])
def test_opening_the_laptop_late_doesnt_make_the_day_too_long(world, clock):
    """Today's part is just over, and the timetable puts what I missed yesterday at this very minute. Then I change the plan."""
    road = world.use(*TEN)["id"]
    world.go(1, clock)
    world.check(60)
    world.api.put(f"/api/roadmaps/{road}", json={"topic": world.look()["topics"][5]["id"], "done": False})
    world.check(60)


def test_the_offer_of_a_later_end(world):
    world.use(*TEN, until=19)
    world.go(15)
    found = world.look()
    assert found["later"] and "can't be finished by 16 January" in found["note"]
    assert world.total(15) <= 60
    later = found["later"]
    assert world.api.put(f"/api/roadmaps/{found['id']}", json={"until": later}).status_code == 200
    found = world.look()
    assert found["until"] == later and found["later"] == "" and world.total(15) == 40
    for n in range(15, 60):   # the offer was true: with my usual minutes it ends in time
        world.go(n), world.do(n)
        if world.look()["percent"] == 100:
            break
    assert day(n) <= later


def test_a_plan_that_cannot_fit_isnt_used_but_gets_an_offer(world):
    found = world.use(*TEN, until=9)
    assert found["id"] is None and found["later"] == day(19) and not world.planner.plan.tasks and world.store.get("roadmaps") is None
    assert "800 minutes" not in found["text"] and "13h 20m" in found["text"]


def test_it_works_around_what_is_planned_already(world):
    busy = Task("College", SESSION, day(0), 13 * 60, start=t(day(0), "09:00"))
    lunch = Task("Lunch", SESSION, day(1), 30)
    world.planner.add([busy, lunch])
    before = {b.id: b for b in world.planner.plan.blocks}
    world.use(*TEN)
    after = {b.id: b for b in world.planner.plan.blocks}
    assert all(after[i] == b for i, b in before.items())
    assert world.total(0) in (0, 40)
    world.check(60)


def test_late_at_night_it_begins_tomorrow_and_today_isnt_missed(world):
    world.now = t(day(0), "22:50")
    world.use(*TEN)
    assert world.total(0) == 0 and world.total(1) == 40
    world.go(1)
    assert world.look()["note"] == "" and world.total(1) == 40


def test_i_can_tick_a_topic_myself_and_its_work_goes(world):
    road = world.use(*TEN)["id"]
    first = world.look()["topics"][0]["id"]
    assert world.api.put(f"/api/roadmaps/{road}", json={"topic": first, "done": True}).status_code == 200
    assert world.look()["done"] == 1 and "Topic 0" not in [title for title, _ in world.mine()]
    assert world.api.put(f"/api/roadmaps/{road}", json={"topic": first, "done": False}).status_code == 200
    assert world.look()["done"] == 0
    world.check(60)


def test_a_time_that_i_chose_stays(world):
    world.use(*TEN)
    [block] = [b for b in world.planner.plan.blocks if str(day_of(b.start, world.planner.hours())) == day(3)]
    task = world.planner.plan.tasks[block.task]
    from dataclasses import replace
    world.planner.edit(task.id, replace(task, start=t(day(3), "20:00")))
    world.go(1)
    assert t(day(3), "20:00") in [b.start for b in world.planner.plan.of(task.id, PLANNED)]
    world.check(60)


def test_undo_and_a_deleted_task_do_no_harm(world):
    world.use(*TEN)
    world.planner.undo(world.planner.message()["undo"])
    assert world.mine() == [] and world.look()["percent"] == 0
    world.go(1)
    assert world.total(1) == 60
    world.planner.delete(world.planner.plan.of(next(b.task for b in world.planner.plan.blocks if b.state == PLANNED))[0].task)
    world.go(2)
    world.check(60)


def open_minutes(world):
    """For each topic: (its open minutes in the timetable, its length)"""
    plan = world.planner.plan
    return [(sum(p["minutes"] for p in topic["parts"] if p["task"] in plan.tasks and plan.tasks[p["task"]].state == OPEN), topic["minutes"])
            for road in world.store.get("roadmaps") for topic in road["topics"]]


def test_an_undo_after_catching_up_never_doubles_the_work(world):
    road = world.use(*TEN)["id"]
    world.go(1)
    first = world.look()["topics"][0]["id"]
    for done in (True, False):
        world.api.put(f"/api/roadmaps/{road}", json={"topic": first, "done": done})
        world.planner.undo(world.planner.message()["undo"])
        world.roads.tick()
        world.check(60)
        assert all(planned <= length for planned, length in open_minutes(world)), open_minutes(world)


def test_an_undo_in_the_morning_never_makes_a_day_too_long(world):
    """It takes back the catching up of this morning, and what I missed comes to today as well."""
    road = world.use(*TEN)["id"]
    world.go(1)
    world.now = t(day(1), "22:50")
    world.api.put(f"/api/roadmaps/{road}", json={"topic": world.look()["topics"][0]["id"], "done": False})
    world.go(2)
    world.planner.undo(world.planner.message()["undo"])
    world.planner.tick(), world.roads.tick()
    world.check(60)
    assert all(planned <= length for planned, length in open_minutes(world)), open_minutes(world)


def test_what_i_planned_myself_never_makes_ada_plan_again_every_minute(world):
    """I put three days of work on one day. That is my choice, and nothing moves back and forth because of it."""
    from dataclasses import replace
    world.use(*TEN)
    for n, clock in ((2, "12:00"), (3, "14:00"), (4, "16:00")):
        [task] = [world.planner.plan.tasks[b.task] for b in world.planner.plan.blocks if b.state == PLANNED and str(day_of(b.start, world.planner.hours())) == day(n)]
        world.planner.edit(task.id, replace(task, day=day(5), start=t(day(5), clock)))
    world.roads.tick()
    before = world.planner.plan
    world.roads.tick(), world.roads.tick()
    assert world.planner.plan == before


def test_deleting_the_plan_keeps_what_is_done_and_everything_else(world):
    world.planner.add([Task("Gym", SESSION, day(2), 60)])
    road = world.use(*TEN)["id"]
    world.do(0)
    assert world.api.delete(f"/api/roadmaps/{road}").status_code == 200
    assert {task.title for task in world.planner.plan.tasks.values()} == {"Gym", "Topic 0"} and world.api.get("/api/roadmaps").json()["roads"] == []


def test_two_goals_share_the_day(world):
    world.use(*TEN, name="TOC"), world.use(*[(f"Video {n}", 60) for n in range(5)], minutes=30, name="Neural networks")
    assert world.total(0) == 70
    world.go(1)
    assert world.total(1) == 60 + 45
    world.check(60 + 45)


def test_it_ends(world):
    world.use(*[(f"Topic {n}", 25) for n in range(4)], minutes=60, until=5)
    for n in range(3):
        world.go(n), world.do(n)
    assert world.look()["percent"] == 100 and world.look()["note"] == "" and world.mine() == []


def test_an_error_never_leaves_the_roadmap(world, monkeypatch, caplog):
    world.use(*TEN)
    before = world.planner.plan
    world.now = t(day(1), "08:00")
    monkeypatch.setattr("backend.roadmap._fill", lambda *a: 1 / 0)
    world.roads.tick()   # nothing comes out
    assert world.planner.plan == before and "goal plans" in caplog.text
    monkeypatch.undo()
    world.go(1)
    assert world.total(1) == 60   # and the day isn't lost


def test_broken_data_never_stops_the_timetable(world):
    world.store.set("roadmaps", [{"id": "x"}, 7])
    world.roads.tick()
    assert world.api.get("/api/plan").status_code == 200 and world.api.get("/api/roadmaps").status_code == 200


def test_a_full_disk_changes_nothing(world, monkeypatch):
    import sqlite3
    before = world.planner.plan

    def full(*a, **k):
        raise sqlite3.OperationalError("database or disk is full")
    monkeypatch.setattr(world.store, "save_plan", full)
    reply = world.api.post("/api/roadmaps", json={"goal": "x y", "name": "X", "minutes": 40, "until": day(9), "topics": [{"title": "One", "minutes": 40, "week": 0}]})
    assert reply.status_code == 507 and world.planner.plan == before and world.api.get("/api/roadmaps").json()["roads"] == []


def test_it_is_in_the_backup_and_gone_with_my_data(world):
    world.use(*TEN)
    saved, roads = backup.make(world.store), world.store.get("roadmaps")
    world.store.forget()
    assert world.store.get("roadmaps") is None
    backup.restore(world.store, saved, world.planner.reload)
    assert world.store.get("roadmaps") == roads and world.total(0) == 40
    saved["settings"]["roadmaps"] = [{"id": 1}]
    with pytest.raises(Exception, match="isn't a backup"):
        backup.restore(world.store, saved, world.planner.reload)
    assert world.store.get("roadmaps") == roads


@pytest.mark.parametrize("goal, asked, until", [
    ("Learn AI", ["know", "minutes", "until"], ""), ("Finish the TOC syllabus", ["know", "minutes", "until"], ""),
    ("Finish the neural networks playlist by 31 January", ["videos", "know", "minutes"], "2027-01-31"),
    ("Finish the neural networks playlist", ["videos", "minutes", "until"], ""), ("Learn SQL by 10 Feb", ["know", "minutes"], "2027-02-10")])
def test_at_most_three_questions(goal, asked, until):
    found = questions(goal, date.fromisoformat(MON))
    assert (found["ask"], found["until"]) == (asked, until) and len(asked) <= 3


def test_the_news_comes_once(world):
    world.use(*TEN)
    assert world.roads.news() is None
    world.go(1)
    assert world.roads.news() == "TOC: You missed yesterday, so today is 20 minutes longer." and world.roads.news() is None


@pytest.mark.parametrize("wrong", [{"minutes": 5}, {"until": "2026-12-01"}, {"until": "2031-01-01"}, {"topics": []}, {"topics": [{"title": " ", "minutes": 40, "week": 0}]},
                                   {"topics": [{"title": "One", "minutes": 0, "week": 0}]}, {"name": ""}])
def test_nonsense_is_refused(world, wrong):
    good = {"goal": "Learn SQL", "name": "SQL", "minutes": 40, "until": day(9), "topics": [{"title": "One", "minutes": 40, "week": 0}]}
    assert world.api.post("/api/roadmaps", json={**good, **wrong}).status_code == 422 and not world.planner.plan.tasks
