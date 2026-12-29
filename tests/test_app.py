"""What app.py must survive, and how it keeps me out of a locked feed. The windows themselves are tested by hand."""
import gc
import weakref
from types import SimpleNamespace

import pytest

from backend import app as app_module
from backend.app import App

PAGE, PLAYER = (0, 100, 1000, 800), (300, 120, 700, 780)


def test_one_error_in_a_window_does_not_stop_the_others_for_good(caplog):
    app, again = App.__new__(App), []
    app.root = SimpleNamespace(after=lambda ms, job: again.append(job))

    def broken():
        raise RuntimeError("no such window")
    app.update_windows = broken
    app.follow()
    assert again == [app.follow] and "no such window" in caplog.text


def test_leftovers_are_tidied_up_every_minute():
    """Each closed connection of the page leaves 64 KB in a ring of objects, and Python itself looks for those too rarely."""
    class Leftover:
        pass
    app, again = App.__new__(App), []
    app.root = SimpleNamespace(after=lambda ms, job: again.append((ms, job)))
    gc.disable()
    try:
        ring = Leftover()
        ring.itself, gone = ring, weakref.ref(ring)
        del ring
        app.tidy()
        assert gone() is None and again == [(60_000, app.tidy)]
    finally:
        gc.enable()


@pytest.fixture
def app(monkeypatch):
    """app.at(seconds, back) -> what is covered then. app.pressed = the keys sent to the browser."""
    app, now = App.__new__(App), [100.0]
    monkeypatch.setattr(app_module.time, "monotonic", lambda: now[0])
    app.kept_out_since, app.next_key, app.pressed, app.typing, app.player = None, 0.0, [], False, PLAYER
    app.windows = SimpleNamespace(send_key=lambda hwnd, key: app.pressed.append(key))
    app.reader = SimpleNamespace(in_text_box=lambda: app.typing, player_area=lambda hwnd: app.player)

    def at(seconds, back):
        now[0] = 100.0 + seconds
        return app.keep_out(1, PAGE, back)
    app.at = at
    return app


def test_the_next_short_slides_back_and_nothing_is_covered(app):
    assert app.at(0, "up") is None and app.at(0.1, "up") is None
    assert app.pressed == ["up"]  # once, and then it gets time to arrive
    assert app.at(1, "up") is None and app.pressed == ["up", "up"]  # I had moved on by two


def test_if_it_cannot_slide_back_only_the_video_is_covered(app):
    for tenth in range(0, 100):
        area = app.at(tenth / 10, "up")
    assert area == PLAYER and 3 <= len(app.pressed) <= 5  # it doesn't press keys for ever


def test_a_feed_i_open_while_locked_covers_only_the_video(app):
    assert app.at(0, "") == PLAYER and app.pressed == []


def test_without_a_video_to_find_the_page_is_covered_after_a_moment(app):
    app.player = None
    assert app.at(0, "") is None and app.at(1, "") is None and app.at(2.5, "") == PAGE


def test_no_key_goes_into_a_text_box(app):
    app.typing = True
    assert app.at(0, "up") is None and app.pressed == []


def test_all_of_ada_can_be_put_together(tmp_path, monkeypatch):
    """Its parts need each other, so their order matters. Without this, only a real start would show it."""
    monkeypatch.setenv("ADA_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(app_module.sarvam, "meter", app_module.sarvam.meter)   # ADA puts her own there, and the other tests want theirs back
    app = App()
    assert app.roadmaps.planner is app.planner


def test_an_error_in_the_goal_plans_reaches_nothing_else(tmp_path, monkeypatch):
    monkeypatch.setenv("ADA_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(app_module.sarvam, "meter", app_module.sarvam.meter)
    app = App()
    monkeypatch.setattr(app.sync, "fresh", lambda: True)
    app.windows = SimpleNamespace(idle_seconds=lambda: 0)
    monkeypatch.setattr(app.roadmaps, "_look_after", lambda road: 1 / 0)
    monkeypatch.setattr(app.roadmaps, "_roads", lambda: ["one"])
    app.store.set("roadmap_news", ["TOC: You missed yesterday, so today is 20 minutes longer."])
    app.keep_plans()
    assert app.cards.get_nowait().data == "TOC: You missed yesterday, so today is 20 minutes longer." and app.store.get("roadmap_news") == []
