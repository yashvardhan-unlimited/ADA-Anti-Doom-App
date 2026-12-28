from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend import app as app_module
from backend import pet
from backend.app import App
from backend.pet_art import HIGH, SKINS
from backend.pet_senses import Senses
from backend.pet_window import MOST_STAY, Pet, beside, covers, home, inside
from backend.planner.schedule import Hours, Task
from backend.store import Store

SCREEN = (0, 0, 1920, 1040)  # without the taskbar


# --- Its place ---

def test_home_is_at_the_bottom_right_above_the_taskbar():
    x, y = home(SCREEN, 96)
    assert y == 1040 and 1700 < x and inside((x, y), SCREEN, 96) == (x, y)


@pytest.mark.parametrize("feet, there", [((-500, 5000), (48, 1040)), ((9000, 0), (1872, 96)), ((700, 500), (700, 500))])
def test_the_whole_robot_stays_on_the_screen(feet, there):
    assert inside(feet, SCREEN, 96) == there


def test_a_wide_task_moves_aside_at_the_edge():
    assert beside(1856, 300, SCREEN) == 1620 and beside(48, 300, SCREEN) == 0 and beside(900, 300, SCREEN) == 750


def test_a_monitor_left_of_the_main_one():
    assert inside((-3000, 900), (-1920, 0, 0, 1080), 96) == (-1872, 900)


def test_a_film_covers_the_whole_monitor_and_a_window_doesnt():
    whole = (0, 0, 1920, 1080)
    assert covers(whole, whole) and covers((-8, -8, 1928, 1088), whole) and not covers((0, 0, 1920, 1040), whole)


@pytest.mark.parametrize("hero", ["Iron", "Trickster"])
def test_the_task_stands_above_every_hero(hero):
    robot = Pet.__new__(Pet)
    robot.design, robot.line, robot.window, robot.robot, robot.plate = SKINS[hero], "", MagicMock(), MagicMock(), MagicMock()
    robot.plate.winfo_reqwidth.return_value, robot.plate.winfo_reqheight.return_value = 120, 22
    robot.arrange("Study DSA", SCREEN, (1800, 1040), 4, HIGH, 0, 1)
    assert robot.window.geometry.called and robot.top < 1040 - 13 * 4 - 22


# --- Its walk when the feed locks ---

@pytest.fixture
def walker():
    """walker(seconds) -> (x of its feet, is it standing)"""
    robot = Pet.__new__(Pet)
    robot.shown, robot.grab, robot.talk, robot.trip, robot.line, robot.feet = True, None, None, ((1800, 1040), 0.0, None, None), "", (1800, 1040)

    def at(seconds):
        (x, _), stands = robot.step_of_trip(seconds, SCREEN, 96)
        return x, stands
    at.robot = robot
    return at


def test_it_walks_to_the_middle_waits_and_goes_home(walker):
    assert walker(0) == (1800, False) and 960 < walker(1)[0] < 1800
    assert walker(3.6) == (960, True) and walker(6) == (960, True)  # nothing to say, so only a moment
    assert walker(6.7)[1] is False and 960 < walker(8)[0] < 1800
    assert walker(12) == (1800, True) and not walker.robot.walking


def test_it_stays_while_ada_speaks_but_not_for_ever(walker):
    walker(3.6)
    walker.robot.line = "Feed locked"
    assert walker(12) == (960, True)
    walker(3.6 + MOST_STAY)
    assert walker(3.6 + MOST_STAY + 1)[0] > 960


# --- In the app ---

class FakePet:
    broken = False

    def __init__(self, *_):
        self.seen, self.walks, self.walking, self.typing, self.lost, self.stand_in = [], 0, False, False, False, None
        self.held = self.working = False

    def walk(self):
        self.walks += 1

    def screen(self):
        return 0, 0, 1920, 1080

    def update(self, *what):
        if self.broken:
            raise RuntimeError("no such window")
        self.seen.append(what)
        return 0.05

    def close(self):
        raise RuntimeError("closing doesn't work either")


@pytest.fixture
def app(tmp_path, monkeypatch):
    app, now = App.__new__(App), [100.0]
    monkeypatch.setattr(app_module, "Pet", FakePet)
    monkeypatch.setattr(app_module.time, "monotonic", lambda: now[0])
    app.now, app.store, app.pet, app.pet_rest = now, Store(tmp_path), None, 0.0
    app.root = SimpleNamespace(winfo_pointerxy=lambda: (5, 5))
    app.senses, app.mood, app.happy_for, app.input = Senses(), dict(app_module.QUIET), "task", 5000
    monkeypatch.setattr(app_module.window, "last_input", lambda: app.input)
    app.feed = SimpleNamespace(limit=3, lock_ms=0, state=None, scrolls_left=lambda now: 2)
    app.overlay = SimpleNamespace(card=None, cover=None, alarm=None)
    app.tracker = SimpleNamespace(session=None)
    app.view, app.deck, app.away = None, app_module.Deck(), (0.0, False)
    app.voice, app.happy_until, app.was_locked, app.helper = SimpleNamespace(playing=""), 0.0, None, None
    app.films = False
    monkeypatch.setattr(app_module, "is_fullscreen", lambda screen: app.films)
    monkeypatch.setattr(app_module.sarvam, "working", lambda: False)
    app.store.set("settings", {"name": "Yash"})
    app.use_settings()
    app.step = lambda **state: app.update_pet("Micrograd", {"locked_until": None, **state})
    return app


def state(app, **more):
    app.step(**more)
    return app.pet.seen[-1][0].does


def soon(app, **mood):
    """What it does 2 seconds after I changed to something else."""
    app.mood |= mood
    app.step()
    app.now[0] += 2.1
    return state(app)


def test_it_gets_the_battery_the_task_and_my_choices(app):
    app.store.set("robot", {"name": "Bolt", "hat": "crown"})
    app.use_settings()
    assert app.step() == 50  # and says when it wants to move again
    app.step(locked_until=5)
    first, locked = app.pet.seen
    assert first[:4] == (pet.Act(pet.IDLE), 14, "", "Micrograd") and locked[:2] == (pet.Act(pet.SCROLLED), 0)  # it was the last scroll
    assert first[6] is False  # I'm not studying
    assert first[4]["name"] == "Bolt" and first[4]["hat"] == "crown" and first[4]["body"] == "steel"


def test_what_it_does_follows_what_happens(app, monkeypatch):
    assert state(app) == pet.IDLE
    app.away = 400, False
    assert state(app) == pet.SLEEPING
    app.away = 400, True  # I'm watching a lecture
    assert state(app) == pet.IDLE
    app.away = 0, False
    app.films = True
    assert state(app) == pet.HIDDEN
    app.films = False
    app.pet.typing = True
    assert state(app) == pet.TYPING
    app.pet.typing = False
    assert soon(app, doing="film") == pet.FILM
    assert soon(app, risk=True) == pet.LATE
    assert soon(app, risk=False, doing="shorts") == pet.SHORTS
    app.feed.scrolls_left = lambda now: 1
    assert state(app) == pet.SCROLLED and app.pet.seen[-1][1] == 7
    app.cheer(Task("DSA", "session", "2026-12-27"))
    assert state(app) == pet.SCROLLED
    app.now[0] += 1.6
    assert state(app) == pet.HAPPY
    app.now[0] += 1
    app.mood |= {"doing": "", "music": True}
    app.pet.working = True
    assert soon(app) == pet.WORKING and app.pet.seen[-1][0].wears == ("phones",)
    app.pet.working = False
    monkeypatch.setattr(app_module.sarvam, "working", lambda: True)
    assert state(app) == pet.WORKING
    app.voice.playing = "Feed locked"
    assert state(app) == pet.TALKING and app.pet.seen[-1][2] == "Feed locked"
    app.pet.walking = True
    assert state(app) == pet.TALKING  # it speaks while it walks
    app.voice.playing = ""
    assert state(app) == pet.LOCKED
    app.mood |= {"call": True}
    assert state(app) == pet.HIDDEN


def test_only_real_apps_count_as_a_switch(app):
    for n in range(30):  # Alt+Tab, ADA and incognito windows in between
        app.view = SimpleNamespace(key=("code.exe", "explorer.exe", "code.exe", app_module.PRIVATE, "ada.exe")[n % 5])
        app.now[0] += 1
        assert state(app) == pet.IDLE
    for n in range(9):
        app.view = SimpleNamespace(key=("github.com", "code.exe")[n % 2])
        app.now[0] += 1
        app.step()
    assert state(app) == pet.DIZZY


def test_a_high_priority_task_gets_a_flag(app):
    app.cheer(Task("DSA", "session", "2026-12-27", priority="high"))
    assert state(app) == pet.HAPPY and app.pet.seen[-1][0].holds == "flag"


def test_it_types_along_and_tells_how_fast(app):
    app.step()
    for n in range(40):
        app.now[0] += 0.05
        app.input += n % 3 == 0
        app.step()
    assert app.pet.seen[-1][0].does == pet.TYPING and 2 < app.pet.seen[-1][7] < 5


# --- What the Guard's thread finds out for it ---

@pytest.fixture
def moody(app, monkeypatch):
    app.program, app.media_too, app.mood_rest = "chrome.exe", SimpleNamespace(progress=lambda title: (True, 5, False), plays=lambda program: True, music=lambda *a: False), 0.0
    app.windows = SimpleNamespace(power=lambda: (True, 80))
    app.judge = SimpleNamespace(label=lambda video: "study")
    app.guard = SimpleNamespace(presses=False, tick=lambda *a: None, cover=None, should_ask=lambda key: False, kind_of=lambda key: "movies")
    app.planner = SimpleNamespace(hours=lambda: Hours())
    app.tracker = SimpleNamespace(session=None, streak=lambda: 0)
    monkeypatch.setattr(app_module, "mic_in_use", lambda root="mic": app.calls == root)
    app.calls = ""
    return app


def test_a_study_video_is_a_lesson_and_an_incognito_one_is_nothing(moody):
    moody.view = app_module.View(1, None, False, None, "abc", "Pointers in C", "youtube.com")
    moody.keep_guard()
    assert moody.mood["doing"] == "lesson"
    moody.view = app_module.View(1, None, False, None, "abc", "", app_module.PRIVATE)
    moody.media_too.progress = lambda title: (False, None, False)
    moody.keep_guard()
    assert moody.mood["doing"] == ""


def test_a_call_or_a_shared_screen_hides_it_but_talking_to_ada_does_not(moody):
    for calls in ("mic", app_module.SCREEN_USE):
        moody.calls, moody.view = calls, None
        moody.keep_guard()
        assert moody.mood["call"]
        moody.view = app_module.View(1, None, False, None, None, "", "ada.exe")
        moody.keep_guard()
        assert not moody.mood["call"]


def test_an_error_in_its_mood_never_stops_the_guard(moody, caplog):
    ticks = []
    moody.guard.tick = lambda *a: ticks.append(a)
    moody.view = app_module.View(1, None, False, None, "abc", "x", "youtube.com")
    moody.media_too.progress = None
    moody.keep_guard()
    moody.keep_guard()
    assert len(ticks) == 2 and moody.mood == app_module.QUIET and caplog.text.count("the robot's mood") == 1


def test_happy_lasts_two_seconds(app):
    app.step()
    app.cheer(Task("DSA", "session", "2026-12-27"))
    app.now[0] += 1.9
    assert state(app) == pet.HAPPY
    app.now[0] += 0.2
    assert state(app) == pet.IDLE


def test_it_walks_once_when_the_feed_locks(app):
    app.step()
    for _ in range(3):
        app.step(locked_until=5)
    assert app.pet.walks == 1
    app.step()
    app.step(locked_until=9)
    assert app.pet.walks == 2


def test_it_does_not_walk_for_a_lock_from_before_ada_started(app):
    app.step(locked_until=5)
    app.step(locked_until=5)
    assert app.pet.walks == 0


def test_a_place_i_reset_brings_it_home(app):
    app.speak = lambda *a: None
    app.voice.prepare = None
    app.store.set("pet", (5, 5))
    app.step()
    app.settings_changed()
    assert not app.pet.lost
    app.store.set("pet", None)
    app.settings_changed()
    assert app.pet.lost


# --- Typing to it doesn't switch off the lock ---

def test_the_browser_behind_the_panel_still_counts_as_the_one_in_front(app):
    front = [(70, "chrome.exe", "Shorts")]
    app.windows = SimpleNamespace(front_window=lambda: front[0], about=lambda hwnd: (hwnd, "chrome.exe", "Shorts"))
    assert app.front_window()[0] == 70  # also before the robot is there
    app.step()
    front[0] = (99, "pythonw.exe", "ADA's panel")
    assert app.front_window()[0] == 99
    app.pet.stand_in = 99, 70  # I clicked into its text box while Chrome was in front
    assert app.front_window() == (70, "chrome.exe", "Shorts")
    front[0] = (55, "code.exe", "VS Code")
    assert app.front_window()[0] == 55  # and then I went on with something else


def test_the_page_it_should_open_is_told_once(app, monkeypatch):
    opened = []
    monkeypatch.setattr(app_module.window, "show", opened.append)
    app.open_page("alarms")
    assert opened == [app_module.DASHBOARD_URL] and [app.wanted_page(), app.wanted_page()] == ["alarms", ""]


@pytest.mark.parametrize("window", ["cover", "alarm"])
def test_it_hides_behind_the_cover_and_an_alarm(app, window):
    app.step()
    setattr(app.overlay, window, object())
    app.step()
    assert app.pet.seen[-1][0].does == pet.HIDDEN


def test_hide_robot_only_changes_that_setting(app):
    app.step()
    app.store.set("robot", {"name": "Bolt"})
    app.hide_pet()
    app.step()
    assert app.pet.seen[-1][0].does == pet.HIDDEN
    assert app.store.get("robot")["show"] is False and app.store.get("robot")["name"] == "Bolt"


def test_it_waits_for_the_welcome_page(app):
    app.store.set("pet", (5, 5))
    app.store.set("robot", {"name": "Bolt"})
    app.store.forget()  # Delete my data
    app.use_settings()
    app.step()
    assert app.pet is None and app.store.get("pet") is None and app.robot["name"] == "ADA"


def test_an_error_in_the_robot_never_stops_the_others(app, caplog):
    app.step()
    FakePet.broken = True
    try:
        app.step()
    finally:
        FakePet.broken = False
    assert "no such window" in caplog.text and app.pet is None
    app.step()
    assert app.pet is None  # not again at once, or the log would fill up
    app.now[0] += app_module.PET_REST_SECONDS
    app.step()
    assert app.pet.seen


@pytest.mark.parametrize("talk", [SimpleNamespace(now=lambda: None, close=lambda: None), SimpleNamespace(close=lambda: None)])  # and with a broken talk
def test_the_cover_still_comes_when_the_robot_is_broken(app, monkeypatch, talk):
    covered, app.talk = [], talk
    app.alarms = SimpleNamespace(ringing=lambda: [], stop=None, snooze=None)
    app.overlay = SimpleNamespace(card=None, cover=None, alarm=None, show_alarm=lambda *a: None, show_talk=lambda *a: None,
                                  show_cover=lambda *a: covered.append(a))
    app.cards, app.deck, app.quit_at = app_module.queue.Queue(), app_module.Deck(), None
    app.view, app.looked_at = SimpleNamespace(covered=(0, 0, 9, 9), on_shorts=True), app.now[0]
    monkeypatch.setattr(app_module.rules, "fresh", lambda state, now: {"locked_until": now + 1000})
    monkeypatch.setattr(FakePet, "broken", True)
    app.update_windows()
    app.update_windows()
    assert len(covered) == 2
