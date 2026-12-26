"""Every row of ADA's state table and every measure. Times are in seconds from the start of a session."""
import pytest

from backend.focus.engine import (AWAY, BREAK, DISTRACTED, PRACTISING, STUDYING, UNSORTED, Event, measure, streak_now, timeline)

MIN = 60
LABELS = {"lecture": "study", "thor": "distraction", "maybe": "unsure"}
GROUPS = {"code": "practice", "github.com": "study", "spotify": "break", "whatsapp": "break",
          "instagram.com": "distraction", "game": "distraction", "explorer": "neutral"}


def day(*parts):
    """parts = (minutes, what, extra fields). 'video:x' is a YouTube video, anything with a dot is a website."""
    events, now = [], 0
    for minutes, what, *extra in parts:
        fields = dict(extra[0]) if extra else {}
        if what.startswith("video:"):
            fields = {"app": "chrome", "site": "youtube.com", "video": what[6:], "playing": True, **fields}
        elif "." in what:
            fields = {"app": "chrome", "site": what, **fields}
        else:
            fields = {"app": what, **fields}
        events.append(Event(start=now, end=now + minutes * MIN, **fields))
        now += minutes * MIN
    return events


def line(*parts):
    return timeline(day(*parts), LABELS.get, GROUPS.get)


def states(*parts):
    return [(s.state, (s.end - s.start) / MIN) for s in line(*parts)]


IDLE = {"idle": True}
PAUSED = {"playing": False}


# --- The state table ---

def test_studying_with_a_study_video_or_a_study_page():
    assert states((3, "video:lecture"), (2, "github.com")) == [(STUDYING, 3), (STUDYING, 2)]


def test_a_direct_short_labelled_study_counts_as_studying_but_the_feed_never_does():
    assert states((1, "video:lecture", {"shorts": "direct"})) == [(STUDYING, 1)]
    assert states((1, "video:lecture", {"shorts": "feed"})) == [(DISTRACTED, 1)]


def test_practising_in_an_editor():
    assert states((10, "code")) == [(PRACTISING, 10)]


@pytest.mark.parametrize("what", ["video:thor", "instagram.com", "game"])
def test_distraction_starts_immediately(what):
    assert states((5, "code"), (0.1, what)) == [(PRACTISING, 5), (DISTRACTED, 0.1)]


def test_break_turns_into_distraction_after_5_minutes():
    assert states((8, "spotify")) == [(BREAK, 5), (DISTRACTED, 3)]


def test_changing_app_does_not_restart_the_break_but_studying_does():
    assert states((3, "spotify"), (4, "whatsapp")) == [(BREAK, 3), (BREAK, 2), (DISTRACTED, 2)]
    assert states((4, "spotify"), (1, "code"), (4, "spotify")) == [(BREAK, 4), (PRACTISING, 1), (BREAK, 4)]


def test_away_after_5_idle_minutes_which_are_removed_from_study_time():
    # 12 minutes in the editor, but the last 5 had no input. Then ADA notices I'm gone.
    assert states((12, "code"), (10, "code", IDLE)) == [(PRACTISING, 7), (AWAY, 15)]


def test_a_playing_study_video_needs_no_input():
    assert states((5, "video:lecture"), (30, "video:lecture", IDLE)) == [(STUDYING, 35)]


def test_idle_time_with_a_playing_study_video_is_kept_when_it_stops():
    got = states((5, "video:lecture"), (20, "video:lecture", IDLE), (5, "video:lecture", {**PAUSED, **IDLE}))
    assert got == [(STUDYING, 25), (AWAY, 5)]


def test_a_paused_study_video_still_counts_until_i_am_away():
    assert states((4, "video:lecture", PAUSED)) == [(STUDYING, 4)]


def test_the_idle_minutes_before_away_do_not_hide_a_distraction():
    assert states((5, "game"), (2, "game", IDLE)) == [(DISTRACTED, 5), (AWAY, 2)]


# --- Windows that aren't in the table ---

def test_neutral_windows_keep_the_state_i_was_in():
    assert states((5, "code"), (1, "explorer"), (2, "code")) == [(PRACTISING, 8)]
    assert states((5, "game"), (1, "explorer")) == [(DISTRACTED, 6)]
    assert states((1, "explorer")) == [(UNSORTED, 1)]


def test_unknown_apps_and_unsure_videos_are_unsorted():
    for what in ("mystery", "video:maybe", "video:new"):
        assert states((2, what)) == [(UNSORTED, 2)]


def test_unsorted_time_pauses_a_streak_and_is_not_counted():
    m = measure([line((5, "code"), (2, "mystery"), (5, "code"))])
    assert (m["effective"], m["streaks"]) == (10 * MIN, [10 * MIN])


def test_a_gap_in_the_records_means_away():
    events = [Event(0, 600, "code"), Event(4200, 4800, "code")]
    assert [(s.state, s.end - s.start) for s in timeline(events, LABELS.get, GROUPS.get)] == [
        (PRACTISING, 600), (AWAY, 3600), (PRACTISING, 600)]


def test_no_events():
    assert timeline([], LABELS.get, GROUPS.get) == []


# --- The measures ---

def test_effective_time_is_studying_plus_practising():
    m = measure([line((10, "video:lecture"), (5, "code"), (3, "game"), (2, "spotify"))])
    assert m["effective"] == 15 * MIN


def test_distraction_and_away_end_a_streak_but_a_short_break_only_pauses_it():
    m = measure([line((10, "code"), (3, "spotify"), (10, "code"), (1, "game"), (4, "code"))])
    assert m["streaks"] == [20 * MIN, 4 * MIN]
    m = measure([line((15, "code"), (5, "code", IDLE), (6, "code"))])
    assert m["streaks"] == [10 * MIN, 6 * MIN]


def test_attention_span_is_the_average_streak_and_longest_is_shown_too():
    m = measure([line((10, "code"), (1, "game"), (20, "code"), (1, "game"))])
    assert (m["attention_span"], m["longest"]) == (15 * MIN, 20 * MIN)


def test_a_long_break_ends_the_streak():
    assert measure([line((10, "code"), (6, "spotify"), (5, "code"))])["streaks"] == [10 * MIN, 5 * MIN]


def test_recovery_is_the_average_time_from_distraction_back_to_study():
    m = measure([line((5, "code"), (2, "game"), (5, "code"), (3, "instagram.com"), (1, "spotify"), (5, "code"))])
    assert m["recovery"] == 3 * MIN  # 2 minutes, then 3 + 1


def test_a_distraction_i_never_came_back_from_has_no_recovery_time():
    assert measure([line((5, "code"), (9, "game"))])["recovery"] is None


def test_biggest_distraction_is_what_ended_the_most_streaks():
    m = measure([line((1, "code"), (30, "game"), (1, "code"), (1, "instagram.com"), (1, "code"),
                      (1, "instagram.com"))])
    assert m["biggest_distraction"] == "instagram.com"


def test_shorts_are_named_as_shorts():
    m = measure([line((1, "code"), (1, "video:x", {"shorts": "feed"}))])
    assert m["biggest_distraction"] == "YouTube Shorts"


def test_each_session_ends_its_own_streak():
    assert measure([line((5, "code")), line((7, "code"))])["streaks"] == [5 * MIN, 7 * MIN]


def test_measures_of_nothing():
    assert measure([]) == {"effective": 0, "streaks": [], "attention_span": None, "longest": None,
                           "recovery": None, "biggest_distraction": None}


@pytest.mark.parametrize("parts, minutes", [
    ([(10, "code"), (3, "spotify"), (10, "video:lecture")], 20), ([(10, "code"), (3, "spotify")], 10),  # a short break changes nothing
    ([(10, "code"), (1, "game")], 0), ([(10, "code"), (1, "game"), (4, "code")], 4), ([(5, "code"), (5, "code", IDLE)], 0), ([], 0)])
def test_the_streak_that_runs_now(parts, minutes):
    assert streak_now(line(*parts)) == minutes * MIN
