"""Parts that crash start again, ADA says what is wrong, and the problem report tells nothing about me."""
import logging
import threading
import time

import pytest

from backend import health
from backend.health import Errors, Keeper, Part, checks, report


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


@pytest.fixture
def keeper(monkeypatch):
    clock, stopping, told = Clock(), threading.Event(), []
    keeper = Keeper(stopping, told.append, clock)
    keeper.clock, keeper.told = clock, told
    monkeypatch.setattr(health, "FAILS", 1)

    def later(seconds):
        """The supervisor looks once per second. The part gets time to start."""
        for _ in range(seconds):
            clock.now += 1
            for part in keeper.parts.values():
                if part.dies:
                    part.thread.join(5)
            keeper.look()
    keeper.later = later
    yield keeper
    stopping.set()


def dying(keeper, name="lock", **more):
    starts, cleaned = [], []

    def begin():
        starts.append(keeper.clock.now)
        raise SystemExit  # what a web server does that finds its port taken
    part = Part(name, lambda: None, every=0, begin=begin, clean=lambda: cleaned.append(1), **more)
    part.dies = True
    keeper.add(part)
    return starts, cleaned


def test_a_part_starts_again_three_times_then_i_hear_it_once(keeper):
    starts, cleaned = dying(keeper)
    keeper.later(60)
    assert len(starts) == 1 + health.RESTARTS and keeper.told == ["lock"] and cleaned
    assert not keeper.works("lock")


def test_it_tries_again_after_ten_minutes_and_never_more_than_three_times(keeper):
    starts, _ = dying(keeper)
    keeper.later(2000)
    assert len(starts) > 1 + health.RESTARTS
    for start in starts[1:]:
        assert len([s for s in starts[1:] if start <= s < start + health.WINDOW - 1]) <= health.RESTARTS


def test_one_error_isnt_a_crash(monkeypatch):
    stopping, steps, cleaned = threading.Event(), [], []
    monkeypatch.setattr(stopping, "wait", lambda seconds: time.sleep(0.001) or stopping.is_set())

    def step():
        steps.append(1)
        if len(steps) in (2, 3, 4):
            raise ValueError
    keeper = Keeper(stopping, lambda name: pytest.fail(name))
    keeper.add(Part("lock", step, clean=lambda: cleaned.append(1)))
    until(lambda: len(steps) > 10)
    assert keeper.parts["lock"].thread.is_alive() and keeper.works("lock") and len(cleaned) == 3
    stopping.set()


def until(true, seconds=5):
    end = time.monotonic() + seconds
    while not true():
        assert time.monotonic() < end
        time.sleep(0.01)


def test_a_part_that_hangs_is_replaced(keeper):
    hanging, runs = threading.Event(), []

    def step():
        runs.append(threading.current_thread())
        if len(runs) == 1:
            hanging.wait(10)
    part = Part("guard", step, every=0.01, patience=20)
    part.dies = False
    keeper.add(part)
    until(lambda: runs)
    keeper.later(19)
    first = runs[0]
    assert part.thread is first
    keeper.later(2)
    until(lambda: len(set(runs)) == 2)
    hanging.set()
    first.join(2)
    assert not first.is_alive() and part.thread.is_alive()  # the old one ends as soon as it can


def test_sleep_isnt_a_crash(keeper):
    hold = threading.Event()
    part = Part("lock", lambda: hold.wait(5), every=0, patience=20)
    part.dies = False
    keeper.add(part)
    thread = part.thread
    keeper.clock.now += 8 * 3600
    keeper.look()
    assert part.thread is thread and not part.crashes
    hold.set()


SETTINGS = {"name": "Yash", "screen_time": True, "voice": True, "language": "english", "scrolls": 3, "weekday": ("17:00", "23:00")}


class Works:
    def __init__(self, *broken):
        self.broken = broken

    def works(self, name):
        return name not in self.broken


def look(settings=SETTINGS, keeper=Works(), key=True, last=None, voice="", recording=True, internet=True, full=False):
    return {c["name"]: c for c in checks(settings, keeper, key, last or {"trouble": "", "worked": 0}, voice, recording, internet, full)}


def test_everything_works():
    found = look()
    assert list(found) == ["Shorts lock", "Screen time", "Voice", "Sarvam key", "Internet"]
    assert {c["state"] for c in found.values()} == {"ok"}


@pytest.mark.parametrize("name, state, more", [
    ("Shorts lock", "bad", {"keeper": Works("lock")}), ("Screen time", "bad", {"keeper": Works("lock")}), ("Screen time", "bad", {"recording": False}),
    ("Screen time", "off", {"settings": {**SETTINGS, "screen_time": False}}), ("Voice", "off", {"settings": {**SETTINGS, "voice": False}}),
    ("Voice", "off", {"key": False}), ("Voice", "off", {"full": True}), ("Voice", "bad", {"voice": "Check your speakers."}), ("Sarvam key", "off", {"key": False}),
    ("Sarvam key", "bad", {"last": {"trouble": "Sarvam didn't accept your key.", "worked": 1}}), ("Internet", "bad", {"internet": False}),
    ("Internet", "off", {"internet": None}), ("Alarms", "bad", {"keeper": Works("alarms")}), ("The Guard", "bad", {"keeper": Works("guard")})])
def test_what_is_wrong_and_how_to_fix_it(name, state, more):
    found = look(**more)[name]
    assert found["state"] == state and len(found["text"]) > 10 and found["text"] != "Working"


SECRETS = ("Yash", "sk_secret", "DSA homework", "whatsapp", "Vsauce")


def fails(name):
    title = "DSA homework"
    raise ValueError(f"{name} {title} sk_secret_123")


def test_the_report_tells_nothing_about_me(tmp_path):
    errors = Errors(tmp_path / "errors.json")
    logger = logging.Logger("test")
    logger.addHandler(errors)
    try:
        fails("Yash")
    except ValueError:
        logger.exception("Vsauce in whatsapp.exe")  # not from ADA's own files, so not even the words
    text = report(SETTINGS, list(look().values()), errors.recent(), True, False)
    assert "ValueError" in text and "test_health.py" in text and "fails" in text and "scrolls: 3" in text and "Windows 10" in text
    assert not any(secret in text for secret in SECRETS) and "17:00" not in text and "Users" not in text
    assert not any(secret in (tmp_path / "errors.json").read_text() for secret in SECRETS)


def test_adas_own_words_come_without_their_values(tmp_path):
    errors = Errors(tmp_path / "errors.json")
    errors.emit(logging.LogRecord("root", 30, health.__file__, 1, "window: %s", ("Yash's window",), None))
    errors.emit(logging.LogRecord("root", 30, health.__file__, 1, "window: %s", ("Vsauce",), None))
    assert [(e["what"], e["times"]) for e in errors.recent()] == [("window: %s", 2)]


def test_only_the_last_errors_and_never_an_error_of_its_own(tmp_path):
    errors = Errors(tmp_path / "errors.json")
    for n in range(50):
        errors.emit(logging.LogRecord("root", 30, health.__file__, 1, f"{n}", (), None))
    assert len(errors.recent()) == Errors.MOST and errors.recent()[-1]["what"] == "49"
    errors.file.write_text("{broken")
    assert errors.recent() == []
    Errors(tmp_path / "missing" / "errors.json").emit(logging.LogRecord("root", 30, health.__file__, 1, "x", (), None))


def test_a_report_without_errors():
    assert report(SETTINGS, [], [], False, True).endswith("Recent errors\n  None")
