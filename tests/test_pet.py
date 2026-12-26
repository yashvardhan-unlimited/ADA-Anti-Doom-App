import pytest

from backend import pet
from backend.pet import (BACK, DIZZY, FILM, GAME, HAPPY, HELD, HIDDEN, IDLE, LATE, LESSON, LOCKED, MUSIC, PROUD, READING, SCROLLED, SHORTS, SLEEPING, STRETCHING,
                         TALKING, TYPING, WORKING, YAWNING, battery, react)

# What makes the robot do each thing, highest priority first
REASONS = [
    (HIDDEN, {"on": False}), (HIDDEN, {"covered": True}), (HIDDEN, {"call": True}), (HIDDEN, {"fullscreen": True}),
    (TALKING, {"line": "Hi"}), (LOCKED, {"walking": True}), (SCROLLED, {"scrolled": True}), (HAPPY, {"done": "task"}),
    (SLEEPING, {"idle": 300}), (LATE, {"risk": True}), (HELD, {"held": True}), (BACK, {"back": True}), (PROUD, {"proud": True}), (DIZZY, {"dizzy": True}),
    (WORKING, {"working": True}), (SHORTS, {"doing": "shorts"}), (TYPING, {"typing": True}), (STRETCHING, {"stopped": True}), (MUSIC, {"music": True}), (IDLE, {})]


@pytest.mark.parametrize("place", range(len(REASONS)))
def test_the_highest_reason_wins(place):
    everything_below = {}
    for _, reason in reversed(REASONS[place:]):
        everything_below |= reason
    assert react(**REASONS[place][1]).does == REASONS[place][0]
    assert react(**everything_below).does == REASONS[place][0]


@pytest.mark.parametrize("signals, does, wears, holds", [
    ({"typing": True}, TYPING, [], "keys"),
    ({"music": True}, MUSIC, ["phones"], ""),
    ({"music": True, "typing": True}, TYPING, ["phones"], "keys"),
    ({"doing": "reading"}, READING, ["glasses"], "book"),
    ({"doing": "reading", "music": True}, READING, ["glasses", "phones"], "book"),
    ({"doing": "lesson"}, LESSON, [], "notebook"),
    ({"doing": "film"}, FILM, [], "popcorn"),
    ({"doing": "film", "risk": True}, LATE, [], "watch popcorn"),
    ({"doing": "game"}, GAME, [], "pad"),
    ({"doing": "game", "risk": True}, LATE, [], "watch pad"),
    ({"risk": True}, LATE, [], "watch"),
    ({"doing": "shorts"}, SHORTS, [], ""),
    ({"scrolled": True, "doing": "shorts"}, SCROLLED, [], ""),
    ({"dizzy": True}, DIZZY, [], ""),
    ({"idle": 119}, IDLE, [], ""),
    ({"idle": 121}, YAWNING, [], ""),
    ({"idle": 200}, IDLE, [], ""),
    ({"idle": 300}, SLEEPING, [], ""),
    ({"stopped": True, "music": True}, STRETCHING, ["phones"], ""),
    ({"back": True}, BACK, [], ""),
    ({"done": "task"}, HAPPY, [], ""),
    ({"done": "high"}, HAPPY, [], "flag"),
    ({"proud": True}, PROUD, [], "thumb"),
    ({"power": "plug"}, IDLE, ["plug"], ""),
    ({"power": "low"}, IDLE, ["low"], ""),
    ({"night": True}, IDLE, ["cap"], "lamp"),
    ({"night": True, "music": True, "typing": True, "power": "low"}, TYPING, ["cap", "low", "phones"], "keys"),
    ({"night": True, "idle": 400}, SLEEPING, ["cap"], ""),
    ({"held": True}, HELD, [], ""),
    ({"working": True}, WORKING, [], "laptop"),
])
def test_every_row_of_the_table(signals, does, wears, holds):
    found = react(**signals)
    assert (found.does, sorted(found.wears), found.holds) == (does, wears, holds)


def test_it_sleeps_only_after_five_minutes_without_a_video():
    assert react(idle=299).does == IDLE
    assert react(idle=9999, playing=True).does == IDLE
    assert react(idle=121, playing=True).does == IDLE  # nor does it yawn at a lecture
    assert react(idle=9999, playing=True, doing="film").does == FILM


def test_after_five_minutes_i_am_not_doing_anything_any_more():
    assert react(idle=250, doing="reading").does == READING  # a long page
    assert react(idle=300, doing="reading") == (SLEEPING, (), "", False)
    assert react(idle=300, doing="game", risk=True).does == SLEEPING


def test_its_eyes_glow_only_while_i_type_with_concentration():
    assert react(typing=True, focused=True).glows and not react(typing=True).glows and not react(focused=True).glows


def test_it_takes_nothing_off_for_a_moment():
    for moment in ({"line": "Hi"}, {"done": "task"}, {"scrolled": True}, {"held": True}):
        assert react(music=True, doing="reading", **moment).wears == ("phones", "glasses")


@pytest.mark.parametrize("limit", [1, 3, 20])
def test_the_battery_drops_with_every_scroll(limit):
    levels = [battery(left, limit) for left in range(limit, -1, -1)]
    assert levels[0] == pet.CELLS and levels[-1] == 0
    assert all(more > less for more, less in zip(levels, levels[1:]))


def test_with_five_scrolls_each_one_takes_a_whole_bar():
    assert [battery(left, 5) for left in range(5, -1, -1)] == [20, 16, 12, 8, 4, 0]


def test_it_worries_more_with_every_scroll():
    assert [pet.worry(left, 4) for left in range(4, -1, -1)] == [0, 0.25, 0.5, 0.75, 1]
    assert pet.worry(9, 3) == 0 and pet.worry(-1, 3) == 1 and pet.worry(2, 5, locked=True) == 1


def test_the_battery_is_empty_while_locked():
    assert battery(2, 5, locked=True) == 0  # I raised the limit during the lock


def test_the_battery_never_leaves_its_range():
    assert battery(9, 3) == pet.CELLS and battery(-1, 3) == 0
