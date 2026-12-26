"""When alarms ring, for how long, and what stops them. No sound is ever made here."""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from backend.alarms import LATE_SECONDS, RING_SECONDS, SNOOZE_SECONDS, Alarms, next_time
from backend.server import create_app
from backend.store import Store

at = lambda day, clock: datetime.fromisoformat(f"2026-12-{day}T{clock}").timestamp()
SAT = 26


class Sounds(list):
    def __call__(self, sound, loop=False):
        self.append(sound)


@pytest.fixture
def alarms(tmp_path):
    made = Alarms(Store(tmp_path), sound=Sounds(), missed=lambda alarm, why: missed.append((alarm["label"], why)),
                  clock=lambda: made.now)
    missed = made.told = []
    made.now = at(SAT, "20:00")
    return made


def run(alarms, moment):
    alarms.now = moment
    alarms.tick()
    return [a["label"] for a in alarms.ringing()]


def test_the_next_time_of_an_alarm():
    now = at(SAT, "20:00")
    assert next_time("21:30", [], now) == at(SAT, "21:30")
    assert next_time("07:00", [], now) == at(27, "07:00")
    assert next_time("20:00", [], now) == at(27, "20:00")
    assert next_time("07:00", [0, 1, 2, 3, 4], now) == at(28, "07:00")
    assert next_time("19:00", [5], now) == datetime(2027, 1, 2, 19).timestamp()


def test_an_alarm_rings_once_and_then_turns_off(alarms):
    alarms.save({"time": "21:00", "label": "Study", "days": [], "sound": 3})
    assert run(alarms, at(SAT, "20:59")) == []
    assert run(alarms, at(SAT, "21:00")) == ["Study"] and alarms.sound == [3]
    run(alarms, at(SAT, "21:00") + 5)
    assert alarms.sound == [3]  # it loops by itself
    alarms.stop(alarms.ringing()[0]["id"])
    assert alarms.sound == [3, None] and run(alarms, at(27, "21:00")) == []
    assert alarms.all()[0]["on"] is False


def test_a_repeating_alarm_rings_again(alarms):
    alarms.save({"time": "21:00", "label": "Study", "days": [5, 6], "sound": 1})
    for day in (26, 27):
        assert run(alarms, at(day, "21:00")) == ["Study"]
        alarms.stop(alarms.ringing()[0]["id"])
    assert run(alarms, at(28, "21:00")) == [] and alarms.all()[0]["on"] is True


def test_snooze_rings_again_later(alarms):
    alarms.save({"time": "21:00", "label": "Study", "days": [], "sound": 1})
    run(alarms, at(SAT, "21:00"))
    alarms.snooze(alarms.ringing()[0]["id"])
    assert run(alarms, at(SAT, "21:00") + SNOOZE_SECONDS - 1) == []
    assert run(alarms, at(SAT, "21:00") + SNOOZE_SECONDS) == ["Study"]


def test_an_alarm_does_not_ring_for_ever(alarms):
    alarms.save({"time": "21:00", "label": "Study", "days": [], "sound": 1})
    run(alarms, at(SAT, "21:00"))
    assert run(alarms, at(SAT, "21:00") + RING_SECONDS) == []
    assert alarms.sound[-1] is None and alarms.told[0][0] == "Study"


def test_a_laptop_that_was_asleep(alarms):
    alarms.save({"time": "21:00", "label": "Late", "days": [], "sound": 1})
    alarms.save({"time": "20:30", "label": "Too late", "days": [], "sound": 1})
    assert run(alarms, at(SAT, "21:00") + LATE_SECONDS - 1) == ["Late"]
    assert [label for label, _ in alarms.told] == ["Too late"]


def test_two_alarms_at_once_keep_ringing_until_both_are_stopped(alarms):
    for label in "ab":
        alarms.save({"time": "21:00", "label": label, "days": [], "sound": 1})
    assert run(alarms, at(SAT, "21:00")) == ["a", "b"]
    first, second = alarms.ringing()
    alarms.stop(first["id"])
    assert alarms.sound[-1] == 1
    alarms.stop(second["id"])
    assert alarms.sound[-1] is None


def test_changing_and_removing(alarms):
    made = alarms.save({"time": "21:00", "label": "Study", "days": [], "sound": 1})
    alarms.switch(made, False)
    assert run(alarms, at(SAT, "21:00")) == [] and alarms.next() is None
    alarms.switch(made, True)
    assert alarms.next()["next"] == at(27, "21:00")
    alarms.save({"time": "22:00", "label": "Read", "days": [], "sound": 1}, made)
    assert alarms.next()["next"] == at(SAT, "22:00") and len(alarms.all()) == 1
    run(alarms, at(SAT, "22:00"))
    alarms.remove(made)
    assert alarms.all() == alarms.ringing() == [] and alarms.sound[-1] is None


def test_a_task_can_ring_too(alarms):
    alarms.ring("block-1", "Maths class")
    assert [a["label"] for a in alarms.ringing()] == ["Maths class"] and alarms.all() == []
    alarms.snooze("block-1")
    assert run(alarms, alarms.now + SNOOZE_SECONDS) == ["Maths class"]


def test_the_api(tmp_path):
    store = Store(tmp_path)
    sounds = Sounds()
    api = TestClient(create_app(store, alarms=Alarms(store, sound=sounds)), base_url="http://127.0.0.1", headers={"X-ADA-Client": "t"})
    good = {"time": "07:00", "label": " Wake  up ", "days": [4, 0, 0], "sound": 2}
    assert api.post("/api/alarms", json=good).status_code == 200
    [alarm] = api.get("/api/alarms").json()["alarms"]
    assert (alarm["label"], alarm["days"], alarm["on"]) == ("Wake up", [0, 4], True)
    assert api.get("/api/status").json()["alarm"]["id"] == alarm["id"]
    for bad in ({"time": "25:00"}, {"days": [7]}, {"sound": 11}, {"label": "x" * 81}):
        assert api.post("/api/alarms", json={**good, **bad}).status_code == 422
    assert api.put(f"/api/alarms/{alarm['id']}", json={**good, "time": "08:00"}).status_code == 200
    assert api.post(f"/api/alarms/{alarm['id']}/switch", json={"on": False}).status_code == 200
    assert api.get("/api/status").json()["alarm"] is None
    assert api.post("/api/alarms/try", json={"sound": 4}).status_code == 200 and sounds == [4]
    assert api.put("/api/alarms/nope", json=good).status_code == 404
    assert api.delete(f"/api/alarms/{alarm['id']}").status_code == 200
    assert api.get("/api/alarms").json()["alarms"] == []
