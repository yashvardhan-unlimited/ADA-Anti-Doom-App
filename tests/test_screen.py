"""Screen time: what counts, and the numbers made from it."""
from datetime import datetime

import pytest

from backend.focus.screen import AWAY_SECONDS, KEEP_DAYS, Screen, measure
from backend.store import Store

at = lambda clock, day=26: datetime.fromisoformat(f"2026-12-{day}T{clock}").timestamp()
NOON = at("12:00")


@pytest.fixture
def screen(tmp_path):
    return Screen(Store(tmp_path))


def use(screen, start, key, seconds, idle=0, playing=False):
    for n in range(seconds + 1):
        screen.record(start + n, idle, key, playing)


def test_time_is_added_up_for_each_app(screen):
    use(screen, NOON, "code.exe", 600)
    use(screen, NOON + 601, "youtube.com", 300)
    use(screen, NOON + 902, "code.exe", 60)
    day = screen.day(NOON + 1000)
    assert day["total"] == pytest.approx(960, abs=5)
    assert [(a["key"], round(a["seconds"], -1)) for a in day["apps"]] == [("code.exe", 660), ("youtube.com", 300)]
    assert day["apps"][0]["group"] == "practice"
    assert day["hours"][12] == pytest.approx(960, abs=5) and sum(day["hours"]) == pytest.approx(day["total"])


def test_attention_span_is_the_average_stay(screen):
    use(screen, NOON, "code.exe", 600)
    use(screen, NOON + 601, "youtube.com", 200)
    day = screen.day(NOON + 1000)
    assert day["attention_span"] == pytest.approx(400, abs=3)
    assert day["longest"] == pytest.approx(600, abs=3) and day["switches"] == 1


def test_a_glance_does_not_end_a_stay():
    stays = [(0, 300, "code.exe"), (301, 303, "explorer.exe"), (304, 600, "code.exe")]
    found = measure(stays)
    assert found["attention_span"] == pytest.approx(600, abs=1) and found["switches"] == 0


def test_a_pause_ends_a_stay():
    assert measure([(0, 300, "code.exe"), (2000, 2100, "code.exe")])["longest"] == 300


def test_away_does_not_count_unless_a_video_plays(screen):
    use(screen, NOON, "code.exe", 60)
    screen.record(NOON + 400, AWAY_SECONDS, "code.exe")
    assert screen.day(NOON + 500)["total"] == pytest.approx(60, abs=1)
    use(screen, NOON + 1000, "youtube.com", 60, idle=900, playing=True)
    assert screen.day(NOON + 2000)["total"] == pytest.approx(120, abs=2)


def test_the_lock_screen_and_sleep_do_not_count(screen):
    use(screen, NOON, "lockapp.exe", 60)
    use(screen, NOON + 100, "", 60)
    screen.record(NOON + 200, 0, "code.exe")
    screen.record(NOON + 5000, 0, "code.exe")
    assert screen.day(NOON + 6000)["total"] == 0


def test_a_stay_over_midnight_belongs_to_both_days(screen):
    use(screen, at("23:55"), "code.exe", 600)
    assert screen.day(at("23:59"))["total"] == pytest.approx(300, abs=1)
    after = screen.day(at("09:00", 27))
    assert after["total"] == pytest.approx(300, abs=1)
    assert [round(d["seconds"]) for d in after["week"]][-2:] == [300, 300] and len(after["week"]) == 7


def test_an_earlier_day(screen):
    use(screen, NOON, "code.exe", 100)
    assert screen.day(at("09:00", 27), "2026-12-26")["total"] == pytest.approx(100, abs=1)
    assert screen.day(at("09:00", 27))["total"] == 0


def test_no_numbers_without_data(screen):
    day = screen.day(NOON)
    assert day["total"] == 0 and day["attention_span"] is None and day["apps"] == []


def test_old_days_are_deleted(screen):
    use(screen, NOON, "code.exe", 10)
    later = NOON + (KEEP_DAYS + 2) * 86400
    Screen(screen.store).record(later, 0, "code.exe")
    assert screen.store.stays(0, later + 10) == [(later, later, "code.exe")]


def test_it_can_be_turned_off_and_deleted(screen):
    screen.store.set("settings", {"screen_time": False})
    use(screen, NOON, "code.exe", 10)
    assert screen.day(NOON + 20)["total"] == 0
    screen.store.set("settings", {"screen_time": True})
    use(screen, NOON, "code.exe", 10)
    screen.store.forget()
    assert screen.day(NOON + 20)["total"] == 0
    screen.record(NOON + 11, 0, "code.exe")  # its row is gone, so a new one starts
    screen.record(NOON + 12, 0, "code.exe")
    assert screen.day(NOON + 20)["total"] == 1
