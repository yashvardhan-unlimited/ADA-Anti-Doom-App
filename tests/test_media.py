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


def progress(video_title, title, status, position, length, seconds_ago):
    from datetime import datetime, timedelta, timezone
    session = Fake(source_app_user_model_id="Chrome",
                   get_playback_info=lambda: Fake(playback_status=status),
                   get_timeline_properties=lambda: Fake(
                       position=timedelta(seconds=position), end_time=timedelta(seconds=length),
                       last_updated_time=datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)),
                   try_get_media_properties_async=lambda: Fake(get=lambda: Fake(title=title)))
    media = object.__new__(windows.Media)
    media.manager = Fake(get_sessions=lambda: [session])
    return media.progress(video_title)


def test_progress_of_a_paused_and_a_playing_video():
    assert progress("A", "A", PAUSED, 760, 3000, 90) == (False, 760, False)
    playing, position, finished = progress("A", "A", PLAYING, 760, 3000, 10)  # Windows last heard 10 s ago
    assert playing and round(position) == 770 and not finished


def test_progress_of_a_finished_or_another_video():
    assert progress("A", "A", PAUSED, 2998, 3000, 5)[2] is True
    assert progress("A", "B", PLAYING, 10, 3000, 5) == (False, None, False)


@pytest.mark.parametrize("name, private", [  # as Chrome, Edge and Brave really name their windows
    ("Example Domain - Google Chrome", False), ("Example Domain - Google Chrome (Incognito)", True),
    ("Example Domain - Google Chrome (गुप्त)", True), ("Example Domain - Google Chrome (anonym)", True),
    ("Example Domain - Microsoft Edge (InPrivate)", True), ("Example Domain - Brave (Private)", True),
    ("A song (Official Video) - YouTube - Google Chrome", False), ("Maths - Google Chrome - Yash (college)", False)])
def test_incognito_windows_are_recognised_in_every_language(name, private):
    assert windows.private_name(name) is private


@pytest.mark.parametrize("sessions, front, music", [
    ([("Spotify.exe", "x", PLAYING)], "code.exe", True), ([("Spotify.exe", "x", PAUSED)], "code.exe", False), ([], "code.exe", False),
    ([("SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify", "x", PLAYING)], "spotify.exe", True),  # its own window in front
    ([("Chrome", "x", PLAYING)], "code.exe", True),      # something plays behind what I do
    ([("Chrome", "x", PLAYING)], "chrome.exe", False),   # a video, not music
    ([("vlc.exe", "x", PLAYING)], "vlc.exe", False), ([("vlc.exe", "x", PLAYING), ("Spotify.exe", "x", PLAYING)], "vlc.exe", True)])
def test_music_is_what_plays_behind_or_in_a_music_app(sessions, front, music):
    media = object.__new__(windows.Media)
    asked = []
    media.manager = Fake(get_sessions=lambda: [Fake(source_app_user_model_id=app, get_playback_info=lambda status=status: Fake(playback_status=status),
                                                    try_get_media_properties_async=lambda: asked.append(app)) for app, _, status in sessions])
    assert media.music(front, front == "spotify.exe") is music
    assert not asked  # it never asks for the title


def test_a_music_website_in_front_is_music_too():
    media = object.__new__(windows.Media)
    media.manager = Fake(get_sessions=lambda: [Fake(source_app_user_model_id="Chrome", get_playback_info=lambda: Fake(playback_status=PLAYING))])
    assert media.music("chrome.exe", True) and not media.music("chrome.exe", False)


def test_the_power_is_known_or_nothing():
    plugged, percent = windows.power()
    assert (plugged, percent) == (None, None) or (plugged in (True, False) and 0 <= percent <= 100)
