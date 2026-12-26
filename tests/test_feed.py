"""What ADA decides as pages change in each browser tab."""
from backend.feed import Feed

MIN = 60 * 1000
T0 = 1_800_000_000_000
S = "youtube.com/shorts/"


def scroll(feed, tab, ids, start=T0):
    for i, short in enumerate(ids):
        result = feed.see(tab, S + short, start + i * 1000)
    return result


def locked_feed():
    feed = Feed()
    scroll(feed, "t1", "abcd")
    return feed


def test_card_shows_on_entry_and_on_lock_only():
    feed = Feed()
    assert [feed.see("t", S + s, T0).card for s in "aabcdd"] == [True, False, False, False, True, False]


def test_two_scrolls_in_one_account_and_one_in_another_lock_both():
    feed = Feed()
    scroll(feed, "chrome-1", "abc")
    assert not feed.see("chrome-2", S + "x", T0 + 5000).locked
    assert feed.see("chrome-2", S + "y", T0 + 6000).locked
    assert feed.see("chrome-1", S + "z", T0 + 7000).covered


def test_switching_between_tabs_is_not_a_scroll():
    feed = Feed()
    for tab, short in [("t1", "a"), ("t2", "b"), ("t1", "a"), ("t2", "b")]:
        feed.see(tab, S + short, T0)
    assert feed.scrolls_left(T0) == 3


def test_the_short_on_screen_when_the_lock_starts_is_not_covered():
    assert not locked_feed().see("t1", S + "d", T0 + 5000).covered


def test_moving_on_while_locked_is_covered_until_i_go_back():
    feed = locked_feed()
    assert feed.see("t1", S + "e", T0 + 5000).covered
    assert feed.see("t1", S + "e", T0 + 6000).covered
    assert not feed.see("t1", S + "d", T0 + 7000).covered


def test_direct_short_plays_while_locked_but_cannot_be_scrolled_on_from():
    feed = locked_feed()
    feed.see("t1", "youtube.com/results?search_query=x", T0 + 5000)
    assert not feed.see("t1", S + "x", T0 + 6000).covered
    assert feed.see("t1", S + "y", T0 + 7000).covered


def test_shorts_button_is_covered_while_locked_and_free_otherwise():
    feed = locked_feed()
    feed.see("t2", "youtube.com", T0 + 5000)
    assert not feed.see("t2", "youtube.com/shorts/", T0 + 6000).covered
    assert feed.see("t2", S + "x", T0 + 6100).covered

    feed = Feed()
    feed.see("t2", "youtube.com/shorts/", T0)
    assert not feed.see("t2", S + "x", T0).covered
    assert feed.scrolls_left(T0) == 3


def test_a_link_i_typed_counts_as_opened_directly():
    feed = locked_feed()
    assert not feed.see("t1", S + "x", T0 + 5000, typed=True).covered


def test_when_the_lock_ends_the_covered_short_is_scroll_one():
    feed = locked_feed()
    feed.see("t1", S + "e", T0 + 5000)
    later = T0 + 62 * MIN
    assert not feed.see("t1", S + "e", later).covered
    assert feed.scrolls_left(later) == 2


def test_input_is_blocked_only_on_shorts_while_locked():
    feed = Feed()
    assert not feed.see("t1", S + "a", T0).block
    feed = locked_feed()
    assert feed.see("t1", S + "d", T0 + 5000).block
    assert not feed.see("t1", "youtube.com/watch?v=x", T0 + 6000).block


def test_starts_from_a_saved_lock():
    feed = Feed(locked_feed().state)
    assert feed.see("t9", S + "x", T0 + 5000).locked


def test_knows_which_shorts_were_opened_directly():
    feed = Feed()
    assert feed.see("t", S + "a", T0).direct
    assert feed.see("t", S + "a", T0).direct
    assert not feed.see("t", S + "b", T0).direct
    feed.see("t2", "youtube.com/shorts/", T0)
    assert not feed.see("t2", S + "x", T0).direct


def test_the_limit_can_change_while_ada_runs():
    feed = Feed()
    scroll(feed, "t", "abc")
    feed.limit, feed.lock_ms = 5, 15 * MIN
    assert feed.scrolls_left(T0) == 3
    assert not scroll(feed, "t", "de").locked and scroll(feed, "t", "f").locked


def test_a_running_lock_stays_when_the_limit_changes():
    feed = locked_feed()
    feed.limit, feed.lock_ms = 10, 5 * MIN
    assert feed.see("t1", S + "d", T0 + 30 * MIN).locked


def test_which_way_leads_back_to_my_last_short():
    feed = locked_feed()  # a, b, c, d and then the lock
    assert feed.see("t1", S + "d", T0 + 5000).back == ""
    assert feed.see("t1", S + "e", T0 + 6000).back == "up"
    assert feed.see("t1", S + "c", T0 + 7000).back == "down"  # I went to an earlier one
    feed.see("t2", "youtube.com/shorts/", T0 + 8000)
    assert feed.see("t2", S + "x", T0 + 8000).covered and feed.see("t2", S + "x", T0 + 8000).back == ""  # nothing to go back to
