"""The same cases as rules.test.js. Both files must stay in step."""
import copy

import pytest

from backend import rules as R

MIN = 60 * 1000
T0 = 1_800_000_000_000
THREE = [(None, "a", 0), ("a", "b", 1), ("b", "c", 2), ("c", "d", 3)]


def play(moves, state=None):
    """Plays a list of (from, to, minutes after T0) and returns the final state."""
    for origin, to, minute in moves:
        state = R.move(state, origin, to, T0 + minute * MIN)
    return state


def test_first_short_is_free():
    assert R.scrolls_left(play([(None, "a", 0)]), T0) == 3


def test_new_short_uses_one_scroll():
    assert R.scrolls_left(play([(None, "a", 0), ("a", "b", 1)]), T0 + MIN) == 2


def test_going_back_to_a_seen_short_is_free():
    s = play([(None, "a", 0), ("a", "b", 1), ("b", "a", 2), ("a", "b", 3)])
    assert R.scrolls_left(s, T0 + 3 * MIN) == 2


def test_short_opened_directly_during_the_window_counts_as_seen():
    s = play([(None, "a", 0), ("a", "b", 1), (None, "x", 2), ("x", "b", 3), ("b", "x", 4)])
    assert R.scrolls_left(s, T0 + 4 * MIN) == 2


def test_short_already_open_in_another_tab_counts_as_seen():
    s = play([(None, "x", 0), ("a", "b", 1), ("x", "y", 2), ("y", "x", 3)])
    assert R.scrolls_left(s, T0 + 3 * MIN) == 1


def test_two_scrolls_do_not_lock_the_third_does():
    assert not R.is_locked(play(THREE[:3]), T0 + 2 * MIN)
    assert R.is_locked(play(THREE), T0 + 3 * MIN)
    assert R.scrolls_left(play(THREE), T0 + 3 * MIN) == 0


def test_lock_lasts_60_minutes_from_the_third_scroll_then_resets():
    s = play(THREE)
    assert R.is_locked(s, T0 + 63 * MIN - 1)
    assert not R.is_locked(s, T0 + 63 * MIN)
    assert R.scrolls_left(s, T0 + 63 * MIN) == 3


def test_late_third_scroll_still_gives_a_full_lock():
    s = play([(None, "a", 0), ("a", "b", 0), ("b", "c", 1), ("c", "d", 59)])
    assert R.is_locked(s, T0 + 118 * MIN)
    assert not R.is_locked(s, T0 + 119 * MIN)


def test_window_starts_at_the_first_scroll():
    s = play([(None, "a", 0), ("a", "b", 50)])
    assert R.scrolls_left(s, T0 + 109 * MIN) == 2
    assert R.scrolls_left(s, T0 + 110 * MIN) == 3


def test_after_the_window_an_old_short_counts_as_new():
    s = play([(None, "a", 0), ("a", "b", 0), (None, "c", 61), ("c", "a", 62)])
    assert R.scrolls_left(s, T0 + 62 * MIN) == 2


def test_opening_directly_while_locked_does_not_change_the_lock():
    assert play([(None, "z", 30)], play(THREE))["locked_until"] == T0 + 63 * MIN


def test_entering_through_the_feed_button_is_free():
    assert R.scrolls_left(play([("", "a", 0)]), T0) == 3


def test_move_does_not_change_the_state_it_was_given():
    s = play(THREE[:2])
    before = copy.deepcopy(s)
    R.move(s, "b", "c", T0 + 2 * MIN)
    assert s == before


# The app reads the address bar, which may or may not show https:// and www.
@pytest.mark.parametrize("url, expected", [
    ("https://www.youtube.com/shorts/abc_-123", "abc_-123"),
    ("youtube.com/shorts/abc/", "abc"),
    ("youtube.com/shorts/abc?feature=share", "abc"),
    ("youtube.com/shorts", ""),
    ("youtube.com/shorts/", ""),
    ("youtube.com/shorts?themeRefresh=1", ""),
    ("youtube.com/watch?v=abc", None),
    ("youtube.com/@someone/shorts", None),
    ("youtube.com/shortsfan", None),
    ("notyoutube.com/shorts/abc", None),
    ("example.com/?u=youtube.com/shorts/abc", None),
    ("", None),
])
def test_short_id(url, expected):
    assert R.short_id(url) == expected


@pytest.mark.parametrize("text, expected", [
    ("https://github.com/x", "https://github.com/x"),
    ("  github.com/x ", "https://github.com/x"),
    ("", ""),
    (None, ""),
    ("javascript:alert(1)", ""),
    ("file:///C:/x", ""),
    ("not a link", ""),
])
def test_clean_link(text, expected):
    assert R.clean_link(text) == expected


def test_i_can_choose_the_limit_and_the_length_of_the_lock():
    s = None
    for n, (origin, to) in enumerate([(None, "a"), ("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")]):
        s = R.move(s, origin, to, T0, limit=5, lock_ms=15 * MIN)
        assert not R.is_locked(s, T0) and R.scrolls_left(s, T0, 5) == 5 - n
    s = R.move(s, "e", "f", T0, limit=5, lock_ms=15 * MIN)
    assert R.is_locked(s, T0 + 15 * MIN - 1) and not R.is_locked(s, T0 + 15 * MIN)


def test_a_lower_limit_than_what_i_used_locks_at_the_next_scroll():
    s = play([(None, "a", 0), ("a", "b", 1), ("b", "c", 2)])
    assert R.scrolls_left(s, T0, 1) == 0 and not R.is_locked(s, T0)
    assert R.is_locked(R.move(s, "c", "d", T0, limit=1), T0)
