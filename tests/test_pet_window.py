from types import SimpleNamespace

import pytest

from backend import app as app_module
from backend import pet
from backend.app import App
from backend.pet_art import BODIES, EYES, GLOWS, HATS, Design, draw, see_through
from backend.pet_window import (
    BLINK_SECONDS, MOST_STAY, Pet, aim, beside, covers, glide, home, hop, inside, lid_at)
from backend.store import Store
from backend.ui import MAIN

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


# --- Its movements ---

def test_the_eyes_glide_there_without_a_jump():
    at, steps = (0.0, 0.0), []
    for _ in range(12):
        before, at = at, glide(at, (1.0, -1.0), 1 / 15)
        steps.append(at[0] - before[0])
    assert max(steps) < 0.4 and steps == sorted(steps, reverse=True) and at[0] > 0.98 and at[1] == -at[0]


def test_the_eyes_follow_the_mouse_and_stay_in_the_head():
    assert aim((500, 500), (500, 500), 96) == (0, 0)
    near, far = aim((520, 500), (500, 500), 96), aim((-9000, 9000), (500, 500), 96)
    assert 0 < near[0] < 0.25 and near[1] == 0 and far == pytest.approx((-1, 1), abs=0.01)


def test_a_blink_closes_and_opens():
    assert lid_at(-1) == lid_at(BLINK_SECONDS) == 0 and lid_at(BLINK_SECONDS / 2) == 1
    assert 0 < lid_at(BLINK_SECONDS / 8) < lid_at(BLINK_SECONDS / 4) < 1


def test_it_jumps_up_and_lands():
    assert hop(0, 96) == 0 and hop(0.25, 96) > 15 and hop(0.5, 96) == 0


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


# --- Its picture ---

def count(image, colour):
    wanted = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    return sum(image.getpixel((x, y)) == wanted for x in range(image.width) for y in range(image.height))


def test_every_cell_of_the_battery_is_one_square():
    lit = [count(draw(Design(), n, pet.IDLE, 0, 1), MAIN) for n in range(pet.CELLS + 1)]
    assert [n - lit[0] for n in lit] == list(range(pet.CELLS + 1))


def test_the_eyes_move_by_less_than_a_square():
    seen = {draw(Design(), 9, pet.IDLE, 0, 4, (n / 4, 0)).tobytes() for n in range(5)}
    assert len(seen) == 5
    assert draw(Design(), 9, pet.IDLE, 0, 4, lid=1).tobytes() not in seen


@pytest.mark.parametrize("pose, steps", [(pet.WORKING, 4), (pet.TALKING, 4), (pet.LOCKED, 4), (pet.SLEEPING, 4)])
def test_these_poses_move(pose, steps):
    assert len({draw(Design(), 9, pose, n, 2).tobytes() for n in range(steps)}) > 1


def test_every_choice_looks_different_and_the_area_around_it_is_see_through():
    designs = ([Design(body=name) for name in BODIES] + [Design(glow=name) for name in GLOWS if name != "emerald"]
               + [Design(eyes=name) for name in EYES if name != "square"] + [Design(hat=name) for name in HATS if name != "arrow"])
    pictures = [draw(design, 9, pet.IDLE, 0, 2) for design in designs]
    assert len({p.tobytes() for p in pictures}) == len(designs)
    assert all(p.getpixel((0, 0)) == p.getpixel((47, 0)) == (1, 3, 2) for p in pictures)
    assert see_through(pictures[0]).getpixel((0, 0))[3] == 0


# --- In the app ---

class FakePet:
    broken = False

    def __init__(self, *_):
        self.seen, self.walks, self.walking, self.typing, self.lost, self.stand_in = [], 0, False, False, False, None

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
    app.now, app.store, app.pet, app.pet_rest, app.root = now, Store(tmp_path), None, 0.0, None
    app.feed = SimpleNamespace(limit=3, lock_ms=0, state=None, scrolls_left=lambda now: 2)
    app.overlay = SimpleNamespace(card=None, cover=None, alarm=None)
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
    return app.pet.seen[-1][0]


def test_it_gets_the_battery_the_task_and_my_choices(app):
    app.store.set("robot", {"name": "Bolt", "hat": "crown"})
    app.use_settings()
    assert app.step() == 50  # and says when it wants to move again
    app.step(locked_until=5)
    first, locked = app.pet.seen
    assert first[:4] == (pet.IDLE, 14, "", "Micrograd") and locked[:2] == (pet.IDLE, 0)
    assert first[4]["name"] == "Bolt" and first[4]["hat"] == "crown" and first[4]["body"] == "steel"


def test_what_it_does_follows_what_happens(app, monkeypatch):
    assert state(app) == pet.IDLE
    app.away = 400, False
    assert state(app) == pet.SLEEPING
    app.away = 400, True  # I'm watching a lecture
    assert state(app) == pet.IDLE
    app.away = 0, False
    app.films = True
    assert state(app) == pet.PEEK
    app.view = SimpleNamespace(on_shorts=True)
    assert state(app) == pet.SUSPICIOUS
    app.view = None
    app.deck.showing = app_module.Card(app_module.DISTRACTION, None)
    assert state(app) == pet.SUSPICIOUS
    app.cheer()
    assert state(app) == pet.HAPPY
    app.pet.typing = True
    assert state(app) == pet.WORKING
    app.pet.typing = False
    monkeypatch.setattr(app_module.sarvam, "working", lambda: True)
    assert state(app) == pet.WORKING
    app.voice.playing = "Feed locked"
    assert state(app) == pet.TALKING and app.pet.seen[-1][2] == "Feed locked"
    app.pet.walking = True
    assert state(app) == pet.LOCKED


def test_happy_lasts_two_seconds(app):
    app.step()
    app.cheer()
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
    assert app.pet.seen[-1][0] == pet.HIDDEN


def test_hide_robot_only_changes_that_setting(app):
    app.step()
    app.store.set("robot", {"name": "Bolt"})
    app.hide_pet()
    app.step()
    assert app.pet.seen[-1][0] == pet.HIDDEN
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


def test_the_cover_still_comes_when_the_robot_is_broken(app, monkeypatch):
    covered = []
    app.alarms = SimpleNamespace(ringing=lambda: [], stop=None, snooze=None)
    app.overlay = SimpleNamespace(card=None, cover=None, alarm=None, show_alarm=lambda *a: None,
                                  show_cover=lambda *a: covered.append(a))
    app.cards, app.deck, app.quit_at = app_module.queue.Queue(), app_module.Deck(), None
    app.view = SimpleNamespace(covered=(0, 0, 9, 9), on_shorts=True)
    monkeypatch.setattr(app_module.rules, "fresh", lambda state, now: {"locked_until": now + 1000})
    monkeypatch.setattr(FakePet, "broken", True)
    app.update_windows()
    app.update_windows()
    assert len(covered) == 2
