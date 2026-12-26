"""Recording a session: what is written, and when ADA nudges."""
import time

import pytest

from backend.focus.engine import DISTRACTED, PRACTISING, STUDYING, Event
from backend.focus.tracker import Tracker, position_text
from backend.store import Store

T0 = 1_800_000_000


@pytest.fixture
def tracker(tmp_path):
    return Tracker(Store(tmp_path))


def spend(tracker, start, seconds, app="code.exe", idle=0, **fields):
    for i in range(seconds):
        tracker.record(T0 + start + i, idle, app=app, **fields)


VIDEO = {"app": "chrome.exe", "site": "youtube.com", "title": "Micrograd lecture", "video": "v1"}
REELS = {"app": "chrome.exe", "site": "instagram.com"}


def test_nothing_is_recorded_without_a_session(tracker):
    spend(tracker, 0, 10)
    assert tracker.store.events(0) == [] and not tracker.today(T0 + 10)["session"]


def test_equal_seconds_become_one_row(tracker):
    tracker.start(T0)
    spend(tracker, 0, 30)
    spend(tracker, 30, 30, app="spotify.exe")
    assert [(e.app, e.end - e.start) for e in tracker.events()] == [("code.exe", 30), ("spotify.exe", 29)]


def test_away_is_worked_out_from_idle_time(tracker):
    tracker.start(T0)
    for i in range(400):
        tracker.record(T0 + i, i, app="code.exe")
    assert [e.idle for e in tracker.events()] == [False, True]


def test_today_has_state_numbers_and_timeline(tracker):
    tracker.start(T0)
    spend(tracker, 0, 60)
    spend(tracker, 60, 30, **REELS)
    today = tracker.today(T0 + 90)
    assert today["session"] and today["state"] == DISTRACTED
    assert today["effective"] == 60 and today["biggest_distraction"] == "instagram.com"
    assert [s["state"] for s in today["timeline"][-1]] == [PRACTISING, DISTRACTED]


def test_correcting_a_video_changes_time_already_counted(tracker):
    tracker.store.add_video("v1", "Micrograd lecture", "", 0.1)
    tracker.start(T0)
    spend(tracker, 0, 60, playing=True, **VIDEO)
    assert tracker.today(T0 + 60)["effective"] == 0
    tracker.store.correct_video("v1", True)
    assert tracker.today(T0 + 60)["effective"] == 59


def test_choosing_a_group_changes_time_already_counted(tracker):
    tracker.start(T0)
    spend(tracker, 0, 60, app="mystery.exe")
    assert tracker.today(T0 + 60)["apps"] == [{"key": "mystery.exe", "group": None}]
    tracker.store.set("groups", {"mystery.exe": "practice"})
    assert tracker.today(T0 + 60)["effective"] == 59


def test_unknown_app_is_asked_about_once_after_a_while(tracker):
    tracker.start(T0)
    asks = [tracker.should_ask("mystery.exe", T0 + i) for i in range(60)]
    assert asks.count(True) == 1 and not any(asks[:9])
    assert not any(tracker.should_ask("code.exe", T0 + 100 + i) for i in range(30))


def test_a_session_left_open_is_closed_at_its_last_record(tracker, tmp_path):
    tracker.start(T0)
    spend(tracker, 0, 30)
    again = Tracker(Store(tmp_path))
    assert not again.today(T0 + 5000)["session"]
    assert again.today(T0 + 5000)["effective"] == 29


def test_a_session_that_crosses_midnight_counts_only_the_new_day(tracker):
    midnight = time.mktime((2026, 12, 26, 0, 0, 0, 0, 0, -1))
    session = tracker.store.open_session(midnight - 3600)
    tracker.store.add_event(session, Event(midnight - 3600, midnight + 600, "code.exe"))
    tracker.store.close_session(session, midnight + 600)
    assert tracker.today(midnight - 1)["effective"] == 4200   # still yesterday: the whole session
    today = tracker.today(midnight + 900)
    assert today["effective"] == 600
    assert today["timeline"][0][0]["start"] == midnight


# --- The nudge ---

def drift(tracker, start, seconds, still_playing=False):
    """Spend time on Reels and return the seconds at which ADA nudged."""
    nudges = []
    for i in range(seconds):
        now = T0 + start + i
        tracker.record(now, 0, **REELS)
        if tracker.nudge(now, lambda title: still_playing):
            nudges.append(start + i)
    return nudges


def pause_a_study_video(tracker):
    tracker.store.add_video("v1", "Micrograd lecture", "", 0.9)
    tracker.start(T0)
    spend(tracker, 0, 20, playing=True, position=740, **VIDEO)
    spend(tracker, 20, 5, playing=False, position=760, **VIDEO)


def test_nudges_after_a_minute_and_then_at_most_every_10_minutes(tracker):
    pause_a_study_video(tracker)
    assert drift(tracker, 25, 700) == [85, 685]


def test_nudge_knows_where_i_paused(tracker):
    pause_a_study_video(tracker)
    drift(tracker, 25, 59)
    tracker.record(T0 + 85, 0, **REELS)
    paused = tracker.nudge(T0 + 85, lambda title: False)
    assert (paused.video, position_text(paused.position)) == ("v1", "12:40")


def test_no_nudge_if_the_video_is_still_playing_or_i_never_paused_one(tracker):
    tracker.start(T0)
    assert drift(tracker, 0, 200) == []
    pause_a_study_video(tracker)
    assert drift(tracker, 25, 200, still_playing=True) == []


def test_no_nudge_while_studying(tracker):
    pause_a_study_video(tracker)
    spend(tracker, 25, 100)
    assert tracker.nudge(T0 + 125, lambda title: False) is None


def test_position_text():
    assert [position_text(s) for s in (5, 760, 3725, None)] == ["0:05", "12:40", "1:02:05", ""]
