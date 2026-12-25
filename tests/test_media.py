"""Which media ADA pauses, and whose channel it reports."""
from types import SimpleNamespace as Fake

import pytest

windows = pytest.importorskip("backend.windows", reason="needs Windows")
PLAYING, PAUSED = windows.PlaybackStatus.PLAYING, windows.PlaybackStatus.PAUSED


def paused(window_title, sessions):
    done = []

    def session(app, title, status):
        pause = lambda: Fake(get=lambda: done.append(title))
        return Fake(source_app_user_model_id=app, try_pause_async=pause,
                    get_playback_info=lambda: Fake(playback_status=status),
                    try_get_media_properties_async=lambda: Fake(get=lambda: Fake(title=title)))

    media = object.__new__(windows.Media)  # skips __init__, which would connect to the real sessions
    media.manager = Fake(get_sessions=lambda: [session(*s) for s in sessions])
    media.pause(window_title)
    return done


@pytest.mark.parametrize("app", ["Chrome", "MSEdge", "Brave"])
def test_pauses_the_video_named_in_the_window_title(app):
    assert paused("Funny cat - YouTube - Google Chrome", [(app, "Funny cat", PLAYING)]) == ["Funny cat"]


def test_leaves_music_calls_and_other_apps_alone():
    assert paused("Funny cat - YouTube - Google Chrome", [
        ("Chrome", "Lofi beats", PLAYING), ("Chrome", "Meet - abc", PLAYING), ("Chrome", "", PLAYING),
        ("Spotify.exe", "Funny cat", PLAYING), ("Chrome", "Funny cat", PAUSED)]) == []


def test_pauses_an_incognito_video_with_a_hidden_title():
    assert paused("Funny cat - YouTube", [("Chrome", "A site is playing media", PLAYING)]) == ["A site is playing media"]


def channel(video_title, *playing):
    """playing = (app, title, artist)"""
    def session(app, title, artist):
        return Fake(source_app_user_model_id=app,
                    try_get_media_properties_async=lambda: Fake(get=lambda: Fake(title=title, artist=artist)))
    media = object.__new__(windows.Media)
    media.manager = Fake(get_sessions=lambda: [session(*p) for p in playing])
    return media.channel(video_title)


def test_channel_comes_from_the_matching_video():
    assert channel("Neural networks", ("Spotify.exe", "Neural networks", "A band"),
                   ("Chrome", "Lofi beats", "Lofi Girl"), ("Chrome", "Neural networks", "3Blue1Brown")) == "3Blue1Brown"


def test_no_channel_during_an_ad_or_in_incognito():
    assert channel("Neural networks", ("Chrome", "Buy this phone", "Phone Shop")) == ""
    assert channel("Neural networks", ("Chrome", "A site is playing media", "")) == ""
