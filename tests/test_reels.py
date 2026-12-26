"""Instagram Reels share the limit with Shorts. Posts, stories and messages are never touched."""
import pytest

from backend import rules
from backend.feed import Feed
from backend.focus.engine import Event, measure, timeline
from backend.videos import video_id

T0 = 1_800_000_000_000
IG, YT = "instagram.com/", "youtube.com/shorts/"


def go(feed, tab, *pages):
    for n, page in enumerate(pages):
        seen = feed.see(tab, page, T0 + n * 1000)
    return seen


def locked_feed():
    feed = Feed()
    assert go(feed, "t", IG + "reels/", IG + "reels/a/", IG + "reels/b/", IG + "reels/c/", IG + "reels/d/").locked
    return feed


@pytest.mark.parametrize("url, expected", [
    ("https://www.instagram.com/reels/C8_a-b/", "ig/C8_a-b"), ("instagram.com/reels/C8/?igsh=1", "ig/C8"),
    ("https://www.instagram.com/reel/C8/", "ig/C8"), ("instagram.com/some.one/reel/C8/", "ig/C8"),
    ("instagram.com/reels/", ""), ("instagram.com/reels", ""),
    ("instagram.com/", None), ("instagram.com/p/C8/", None), ("instagram.com/stories/some.one/123/", None),
    ("instagram.com/direct/inbox/", None), ("instagram.com/direct/t/123/", None), ("instagram.com/some.one/", None),
    ("instagram.com/some.one/reels/", None), ("instagram.com/reels/audio/123/", None), ("instagram.com/explore/", None),
    ("notinstagram.com/reels/C8/", None), ("example.com/?u=instagram.com/reels/C8/", None),
])
def test_which_addresses_are_reels(url, expected):
    assert rules.short_id(url) == expected
    assert video_id(url) is None  # Prism judges YouTube only


def test_opening_the_reels_is_free_and_each_scroll_counts():
    feed = Feed()
    go(feed, "t", IG + "reels/", IG + "reels/a/")
    assert feed.scrolls_left(T0) == 3
    go(feed, "t", IG + "reels/b/", IG + "reels/a/", IG + "reels/b/")  # back and forth is one scroll
    assert feed.scrolls_left(T0) == 2


def test_shorts_and_reels_share_one_count():
    feed = Feed()
    go(feed, "one", YT + "a", YT + "b", YT + "c")
    assert go(feed, "two", IG + "reels/", IG + "reels/a/", IG + "reels/b/").locked
    assert go(feed, "one", YT + "d").covered


@pytest.mark.parametrize("url", ["reel/x/", "some.one/reel/x/"])
def test_a_reel_i_open_directly_is_free_even_while_locked_but_scrolling_on_is_not(url):
    feed = locked_feed()
    direct = go(feed, "new tab", IG + url)
    assert direct.direct and not direct.covered
    assert go(feed, "new tab", IG + "reels/y/").covered


def test_a_reel_from_a_message_is_free_whatever_its_address():
    feed = locked_feed()
    assert not go(feed, "t", IG + "direct/t/1/", IG + "reels/x/").covered
    assert go(feed, "t", IG + "reels/y/").covered
    assert not go(feed, "t", IG + "direct/t/1/").block


def test_scrolling_on_from_a_direct_reel_counts():
    feed = Feed()
    go(feed, "t", IG + "reel/x/", IG + "reels/y/")
    assert feed.scrolls_left(T0) == 2


def test_the_reels_feed_is_covered_while_locked_also_if_ada_never_saw_the_empty_feed():
    feed = locked_feed()
    assert go(feed, "new tab", IG + "reels/x/").covered
    assert go(feed, "t", IG, IG + "reels/x/").covered


def test_the_reel_on_screen_when_the_lock_starts_stays_and_the_next_is_covered_at_once():
    feed = locked_feed()
    assert not go(feed, "t", IG + "reels/d/").covered
    after = go(feed, "t", IG + "reels/e/")
    assert after.covered and after.back == ""  # sliding back is only tested on YouTube


@pytest.mark.parametrize("page", ["", "p/x/", "stories/some.one/1/", "direct/inbox/", "some.one/", "explore/"])
def test_the_rest_of_instagram_works_while_locked(page):
    seen = go(locked_feed(), "t", IG + page)
    assert seen.locked and not seen.block and not seen.covered


def test_the_focus_page_calls_them_reels():
    segments = timeline([Event(0, 60, "chrome.exe", "instagram.com", shorts="feed")], lambda video: None, lambda key: None)
    assert (segments[0].state, segments[0].what) == ("distracted", "Instagram Reels")


PAGE = (0, 100, 1200, 900)


@pytest.mark.parametrize("shapes, area", [
    ([(200, 100, 1200, 900), (500, 140, 900, 850), (520, 200, 560, 260)], (500, 140, 900, 850)),  # not the wide box around it
    ([(500, -600, 900, 90), (500, 140, 900, 850), (500, 890, 900, 1600)], (500, 140, 900, 850)),  # the ones above and below
    ([(500, 60, 900, 760)], (500, 100, 900, 760)),  # it never covers the address bar
    ([], (300, 100, 900, 900)),                     # not found: the middle, so that the menu stays usable
])
def test_only_the_reel_is_covered(shapes, area):
    from backend.windows import pick_reel
    assert pick_reel(shapes, PAGE) == area
