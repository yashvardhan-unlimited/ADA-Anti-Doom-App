"""What ADA's robot does. Pure logic: pet_window.py does the drawing."""
from math import ceil

from .focus.engine import AWAY_SECONDS

HIDDEN, LOCKED, TALKING, WORKING, HAPPY = "hidden", "locked", "talking", "working", "happy"
SUSPICIOUS, PEEK, SLEEPING, IDLE = "suspicious", "peek", "sleeping", "idle"
CELLS = 20  # the battery: one for each scroll of the highest limit


def state_of(on=True, covered=False, walking=False, line="", working=False, happy=False, on_shorts=False,
             distraction=False, fullscreen=False, idle_seconds=0, playing=False):
    """The highest reason wins.

    covered: the lock cover or an alarm is on screen. walking: on its way because the feed just locked. After that
    the battery stays empty, but the robot reacts as usual. line: what ADA is saying right now."""
    if not on or covered:
        return HIDDEN
    if walking:
        return LOCKED
    if line:
        return TALKING
    if working:
        return WORKING
    if happy:
        return HAPPY
    if on_shorts or distraction:
        return SUSPICIOUS
    if fullscreen:
        return PEEK
    if idle_seconds >= AWAY_SECONDS and not playing:
        return SLEEPING
    return IDLE


def battery(left, limit, locked=False):
    """How many of the CELLS are full. Every scroll takes some, and only the last one empties it."""
    if locked or left <= 0:
        return 0
    return min(CELLS, ceil(CELLS * left / limit))
