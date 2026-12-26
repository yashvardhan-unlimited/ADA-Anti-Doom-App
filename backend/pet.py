"""What ADA's robot does. Pure logic: pet_senses.py finds the signals, pet_moves.py has the poses, pet_window.py shows them."""
from math import ceil
from typing import NamedTuple

from .focus.engine import AWAY_SECONDS

HIDDEN, TALKING, LOCKED, SCROLLED, HAPPY, LATE, HELD = "hidden", "talking", "locked", "scrolled", "happy", "late", "held"
BACK, PROUD, DIZZY, WORKING, SHORTS = "back", "proud", "dizzy", "working", "shorts"
GAME, FILM, LESSON, READING, TYPING = "game", "film", "lesson", "reading", "typing"
STRETCHING, YAWNING, SLEEPING, MUSIC, IDLE = "stretching", "yawning", "sleeping", "music", "idle"
CELLS = 20  # the battery: five bars of four
YAWN_AFTER, YAWN_SECONDS = 120, 4


class Act(NamedTuple):
    does: str
    wears: tuple = ()  # what stays on, whatever it does
    holds: str = ""
    glows: bool = False


HOLDS = {WORKING: "laptop", TYPING: "keys", READING: "book", LESSON: "notebook", FILM: "popcorn", GAME: "pad", PROUD: "thumb"}


def react(on=True, covered=False, call=False, fullscreen=False, line="", walking=False, scrolled=False, done="", risk=False, held=False,
          back=False, proud=False, dizzy=False, working=False, doing="", typing=False, focused=False, stopped=False, music=False, idle=0, playing=False,
          power="", night=False):
    """Signals in, action and accessories out. The highest reason wins.

    covered: the lock cover or an alarm is on screen. call: I'm in one, or I share my screen. walking: the feed just locked.
    done: "task", or "high" for a High priority one. risk: I have to stop soon, for a task or because of a limit.
    doing: "shorts", "game", "film", "lesson", "reading" or "". focused: I've typed for long. stopped: just now. idle: seconds without input.
    playing: a video in front plays. power: "plug" or "low". night: my free hours are over."""
    if not on or covered or call or fullscreen:
        return Act(HIDDEN)
    if idle >= AWAY_SECONDS and not playing:  # nobody is there
        doing, risk = "", False
    does = next((action for action, reason in (
        (TALKING, line), (LOCKED, walking), (SCROLLED, scrolled), (HAPPY, done), (SLEEPING, idle >= AWAY_SECONDS and not playing), (LATE, risk),
        (HELD, held), (BACK, back), (PROUD, proud), (DIZZY, dizzy), (WORKING, working), (doing, doing), (TYPING, typing), (STRETCHING, stopped),
        (YAWNING, YAWN_AFTER <= idle < YAWN_AFTER + YAWN_SECONDS and not playing), (MUSIC, music)) if reason), IDLE)
    wears = tuple(name for name, on in (("phones", music), ("glasses", doing == READING), (power, power), ("cap", night)) if on)
    holds = HOLDS.get(does, "")
    if does == LATE:
        holds = f"watch {HOLDS.get(doing, '')}".strip() if doing in (FILM, GAME) else "watch"
    elif does == HAPPY and done == "high":
        holds = "flag"
    elif night and does in (IDLE, MUSIC):
        holds = "lamp"
    return Act(does, wears, holds, does == TYPING and focused)


def battery(left, limit, locked=False):
    """How many of the CELLS are full. Every scroll takes some, and only the last one empties it."""
    if locked or left <= 0:
        return 0
    return min(CELLS, ceil(CELLS * left / limit))


def worry(left, limit, locked=False):
    """0 to 1: how worried it looks at Shorts."""
    return 1 if locked else 1 - max(0, min(left, limit)) / limit
