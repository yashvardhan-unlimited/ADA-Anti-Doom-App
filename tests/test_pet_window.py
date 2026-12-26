from types import SimpleNamespace

import pytest

from backend import app as app_module
from backend import pet
from backend.app import App
from backend.pet_window import GRID, beside, draw, home, inside
from backend.store import Store
from backend.ui import CLEAR, MAIN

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


# --- Its picture ---

def count(image, colour):
    wanted = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    return sum(image.getpixel((x, y)) == wanted for x in range(GRID) for y in range(GRID))


def test_every_cell_of_the_battery_is_one_square():
    lit = [count(draw(n), MAIN) for n in range(pet.CELLS + 1)]
    assert [n - lit[0] for n in lit] == list(range(pet.CELLS + 1))


def test_the_eyes_move_and_the_area_around_it_is_see_through():
    assert len({draw(9, (x, y)).tobytes() for x in (-1, 0, 1) for y in (-1, 0, 1)}) == 9
    assert draw(9, eyes="shut").tobytes() != draw(9).tobytes()
    assert count(draw(9), CLEAR) > GRID * GRID / 4


# --- In the app ---

class FakePet:
    broken = False

    def __init__(self, *_):
        self.seen = []

    def update(self, *what):
        if self.broken:
            raise RuntimeError("no such window")
        self.seen.append(what)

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
    app.tracker = SimpleNamespace(session=None)
    app.store.set("settings", {"name": "Yash"})
    app.use_settings()
    app.step = lambda **state: app.update_pet("Micrograd", {"locked_until": None, **state})
    return app


def test_it_gets_the_battery_and_the_task(app):
    app.step()
    app.step(locked_until=5)
    assert app.pet.seen == [(pet.IDLE, 14, "Micrograd", None), (pet.IDLE, 0, "Micrograd", None)]


@pytest.mark.parametrize("window", ["cover", "alarm"])
def test_it_hides_behind_the_cover_and_an_alarm(app, window):
    app.step()
    setattr(app.overlay, window, object())
    app.step()
    assert app.pet.seen[-1][0] == pet.HIDDEN


def test_hide_robot_only_changes_that_setting(app):
    app.step()
    dict(app.pet_menu())["Hide robot"]()
    app.step()
    assert app.pet.seen[-1][0] == pet.HIDDEN
    assert app.store.get("settings")["robot"] is False and app.store.get("settings")["name"] == "Yash"


def test_it_waits_for_the_welcome_page(app):
    app.store.set("pet", (5, 5))
    app.store.forget()  # Delete my data
    app.use_settings()
    app.step()
    assert app.pet is None and app.store.get("pet") is None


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
    app.view = SimpleNamespace(covered=(0, 0, 9, 9))
    monkeypatch.setattr(app_module.rules, "fresh", lambda state, now: {"locked_until": now + 1000})
    monkeypatch.setattr(FakePet, "broken", True)
    app.update_windows()
    app.update_windows()
    assert len(covered) == 2
