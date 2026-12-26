import random
from datetime import datetime

import pytest

from backend.pet_senses import Senses, doing_of, is_night, is_pdf
from backend.planner.schedule import Hours

POLL = 0.05


class World:
    """My laptop, with a clock that only moves when I say so."""

    def __init__(self):
        self.senses, self.now, self.input, self.pointer = Senses(), 100.0, 5000, (5, 5)
        self.more = {"left": 5}
        self.step()

    def step(self, seconds=POLL, **more):
        self.more |= more
        self.now += seconds
        self.found = self.senses.see(self.now, self.input, self.pointer, **self.more)
        return self.found

    def wait(self, seconds, **more):
        return [self.step(**more) for _ in range(round(seconds / POLL))]

    def type(self, seconds, keys=6, chance=random.Random(3)):
        """Each key goes down and up. Windows says only when."""
        seen, due = [], self.now
        moments = []
        while due < self.now + seconds:
            moments += [due, due + 0.08]
            due += chance.uniform(0.6, 1.4) / keys
        for _ in range(round(seconds / POLL)):
            self.input += sum(self.now <= at < self.now + POLL for at in moments)
            seen.append(self.step())
        return seen


@pytest.fixture
def world():
    return World()


def test_it_notices_typing_from_the_time_of_the_input_alone(world):
    assert not world.found["typing"]
    seen = world.type(3)
    assert seen[-1]["typing"] and [s["typing"] for s in seen].index(True) * POLL < 0.8
    assert not world.wait(4)[-1]["typing"]


def test_faster_typing_gives_faster_taps(world):
    world.type(4, keys=3)
    slow = world.senses.taps
    world.type(4, keys=8)
    assert 1 < slow < world.senses.taps <= 7
    world.wait(2)
    assert world.senses.taps == 0


@pytest.mark.parametrize("what", ["the mouse moves", "a click", "a double click", "the touchpad scrolls"])
def test_other_input_is_no_typing(world, what):
    for n in range(60):
        if what == "the mouse moves":
            world.input, world.pointer = world.input + 1, (n, 5)
        elif what == "the touchpad scrolls" or n in {"a click": (20, 22), "a double click": (20, 22, 25, 27)}[what]:
            world.input += 1
        assert not world.step()["typing"], n


def test_its_eyes_glow_after_ten_minutes_with_short_pauses(world):
    for _ in range(18):
        world.type(10)
        assert not world.found["focused"]
        world.wait(20)
    for _ in range(3):
        world.type(10)
        world.wait(20)
    world.type(2)
    assert world.found["focused"]
    world.wait(70)  # a break
    world.type(5)
    assert world.found["typing"] and not world.found["focused"]


def test_it_stretches_its_fingers_once_after_i_really_typed(world):
    assert not any(s["stopped"] for s in world.type(3) + world.wait(10))  # only a word
    seen = world.type(15) + world.wait(10)
    stretches = [s["stopped"] for s in seen]
    assert any(stretches) and 1 < sum(stretches) * POLL < 3 and not stretches[-1]
    assert not any(s["stopped"] and s["typing"] for s in seen)


def test_a_new_app_counts_after_two_seconds(world):
    world.wait(3, doing="reading")
    assert world.found["doing"] == "reading"
    assert {s["doing"] for s in world.wait(1.9, doing="game")} == {"reading"}
    assert {s["doing"] for s in world.wait(3, doing="reading")} == {"reading"}
    assert [s["doing"] for s in world.wait(2.2, doing="game")][-1] == "game"


def test_more_than_eight_switches_in_two_minutes_make_it_dizzy_for_two_seconds(world):
    seen = [s for n in range(9) for s in world.wait(5, front="ab"[n % 2])]
    assert not any(s["dizzy"] for s in seen)  # the first one is no switch
    seen = world.wait(5, front="c")
    assert sum(s["dizzy"] for s in seen) * POLL == pytest.approx(2, abs=0.1)
    assert not any(s["dizzy"] for n in range(8) for s in world.wait(1, front="ab"[n % 2]))  # it counts from the start again


def test_slow_switching_or_a_window_in_between_makes_nobody_dizzy(world):
    assert not any(s["dizzy"] for n in range(20) for s in world.wait(16, front="ab"[n % 2]))
    world.wait(130)
    assert not any(s["dizzy"] for n in range(30) for s in world.wait(1, front=("a", "")[n % 2]))  # "": Alt+Tab, ADA or incognito


def test_a_scroll_shows_at_once_and_only_when_the_battery_drops(world):
    assert world.step(left=4)["scrolled"]
    assert sum(s["scrolled"] for s in world.wait(4)) * POLL == pytest.approx(1.5, abs=0.1)
    assert not world.step(left=5)["scrolled"]


def test_it_greets_me_once_when_i_come_back(world):
    assert world.step(idle=400)["idle"] == 400 and not world.found["back"]
    world.input += 1
    found = world.step(idle=400)  # the watcher only looks once per second
    assert found["back"] and found["idle"] < 1
    seen = world.wait(6, idle=0)
    assert 1.5 < sum(s["back"] for s in seen) * POLL < 3 and not seen[-1]["back"]


def test_a_short_pause_needs_no_greeting(world):
    world.wait(1, idle=200)
    world.input += 1
    assert not any(s["back"] for s in world.wait(3, idle=0))


def test_a_film_that_ends_needs_no_greeting(world):
    world.wait(1, idle=4000, playing=True)
    world.input += 1
    assert not any(s["back"] for s in world.wait(3, idle=0))


def test_plugging_in_shows_a_plug_for_a_moment_and_a_low_battery_stays(world):
    assert world.step(plugged=True, percent=90)["power"] == ""  # it was plugged in before
    assert world.step(plugged=False, percent=60)["power"] == ""
    assert {s["power"] for s in world.wait(30, percent=20)} == {"low"}
    seen = [s["power"] for s in world.wait(12, plugged=True)]
    assert seen[0] == "plug" and seen[-1] == "" and 4 < seen.count("plug") * POLL < 9
    assert world.step(plugged=None, percent=None)["power"] == ""  # a computer without a battery


def test_every_25_minutes_without_drifting_it_is_proud(world):
    world.senses.streak = None  # ADA starts in the middle
    assert not world.step(streak=1700)["proud"]
    assert not world.step(streak=2999)["proud"]
    assert world.step(streak=3001)["proud"]
    assert not world.wait(8)[-1]["proud"]
    assert not world.step(streak=0)["proud"]
    assert world.step(streak=1500)["proud"]


@pytest.mark.parametrize("clock, night", [("23:29", False), ("23:31", True), ("00:30", True), ("04:59", True), ("05:01", False), ("12:00", False)])
def test_the_night_begins_after_my_free_hours(clock, night):
    moment = datetime.fromisoformat(f"2026-12-28 {clock}").timestamp()
    assert is_night(moment, Hours()) == night


def test_free_hours_that_end_early_or_late():
    at = lambda clock: datetime.fromisoformat(f"2026-12-28 {clock}").timestamp()
    early, late = Hours(("09:00", "18:00"), ("09:00", "18:00")), Hours(("10:00", "02:00"), ("10:00", "02:00"))
    assert not is_night(at("19:00"), early) and is_night(at("21:30"), early)
    assert not is_night(at("01:00"), late) and is_night(at("02:30"), late)


@pytest.mark.parametrize("seen, doing", [
    ({}, ""), ({"key": "code.exe", "kind": "work"}, ""), ({"key": "sumatrapdf.exe", "kind": "work"}, "reading"),
    ({"key": "local file", "kind": "work", "pdf": True}, "reading"), ({"key": "arxiv.org", "kind": "study"}, ""),
    ({"key": "cs2.exe", "kind": "games"}, "game"), ({"key": "netflix.com", "kind": "movies", "plays": True}, "film"),
    ({"key": "netflix.com", "kind": "movies"}, ""), ({"video": "a", "label": "study", "plays": True}, "lesson"),
    ({"video": "a", "label": "study"}, ""), ({"video": "a", "label": "distraction", "plays": True, "kind": "movies"}, "film"),
    ({"video": "a", "label": None, "plays": True}, ""), ({"video": "a", "label": "unsure", "plays": True}, ""),
    ({"shorts": True, "video": "a", "label": "distraction", "plays": True}, "shorts"), ({"key": "spotify.exe", "kind": "music", "plays": True}, "")])
def test_what_i_am_doing(seen, doing):
    assert doing_of(**seen) == doing


@pytest.mark.parametrize("url, pdf", [
    ("arxiv.org/pdf/1706.03762.pdf", True), ("https://a.in/Notes.PDF?download=1", True), ("file:///C:/Books/os.pdf#page=4", True), ("C:/Books/os.pdf", True),
    ("arxiv.org/abs/1706", False), ("a.in/pdf", False), ("a.in/how-to-open.pdf.html", False), ("google.com/search?q=notes.pdf", False), ("", False)])
def test_a_page_that_ends_in_pdf(url, pdf):
    assert is_pdf(url) == pdf
