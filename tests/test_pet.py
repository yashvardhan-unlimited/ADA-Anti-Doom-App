import pytest

from backend import pet
from backend.pet import (HAPPY, HIDDEN, IDLE, LOCKED, PEEK, SLEEPING, SUSPICIOUS, TALKING, WORKING, battery, state_of)

# What makes the robot do each thing, highest priority first
REASONS = [
    (HIDDEN, {"on": False}), (HIDDEN, {"covered": True}), (LOCKED, {"walking": True}), (TALKING, {"line": "Hi"}),
    (WORKING, {"working": True}), (HAPPY, {"happy": True}), (SUSPICIOUS, {"on_shorts": True}),
    (SUSPICIOUS, {"distraction": True}), (PEEK, {"fullscreen": True}), (SLEEPING, {"idle_seconds": 300}), (IDLE, {})]


@pytest.mark.parametrize("place", range(len(REASONS)))
def test_the_highest_reason_wins(place):
    everything_below = {}
    for _, reason in reversed(REASONS[place:]):
        everything_below |= reason
    assert state_of(**REASONS[place][1]) == REASONS[place][0]
    assert state_of(**everything_below) == REASONS[place][0]


def test_it_sleeps_only_after_five_minutes_without_a_video():
    assert state_of(idle_seconds=299) == IDLE
    assert state_of(idle_seconds=9999, playing=True) == IDLE


@pytest.mark.parametrize("limit", [1, 3, 20])
def test_the_battery_drops_with_every_scroll(limit):
    levels = [battery(left, limit) for left in range(limit, -1, -1)]
    assert levels[0] == pet.CELLS and levels[-1] == 0
    assert all(more > less for more, less in zip(levels, levels[1:]))


def test_the_battery_is_empty_while_locked():
    assert battery(2, 5, locked=True) == 0  # I raised the limit during the lock


def test_the_battery_never_leaves_its_range():
    assert battery(9, 3) == pet.CELLS and battery(-1, 3) == 0
