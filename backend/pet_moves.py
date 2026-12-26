"""How the robot moves: what each part of it aims for, and how it glides there. No Tk, no Windows and no clock.

A move is a list of (second, what its parts should do). The parts glide from one to the next, so nothing ever jumps.
"""
import math
import random
from collections import deque

from .pet import (BACK, DIZZY, FILM, GAME, HAPPY, HELD, IDLE, LATE, LESSON, LOCKED, MUSIC, PROUD, READING, SCROLLED, SHORTS, SLEEPING, STRETCHING,
                  TALKING, TYPING, WORKING, YAWNING, Act)
from .pet_art import SIT, STEPS, Figure

REST = {"look_x": 0.0, "look_y": 0.0, "lid": 0.0, "head_x": 0.0, "head_y": 0.0, "tilt": 0.0, "neck": 0.0, "down": SIT,
        "left": 0.0, "right": 0.0, "aside": 0.0, "worry": 0.0}
SPEED = {"look_x": 9, "look_y": 9, "head_x": 6, "head_y": 7, "tilt": 6, "neck": 8, "down": 14, "left": 11, "right": 11, "lid": 14, "worry": 5}
MATTERS = {"tilt": 12, "worry": 4, "aside": 0}  # how much a part shows, in squares. The others: 1
STEP_SECONDS = {"walk": 0.12, "laptop": 0.14, "talk": 0.11, "dangle": 0.16, "sleep": 0.8, "hearts": 0.3, "notes": 0.3}
BLINK_SECONDS = 0.35
PROP_SPEED, PROP_DEPTH = 16, 10   # props come up from below, from so many squares
WORN_SPEED, WORN_HEIGHT = 9, 5    # accessories come from above
VARY_SECONDS = (12, 22)           # so long until a reaction that goes on changes a little
STAND = {"down": 0.0, "legs": "stand"}

def _again(seconds, every, *turns):
    """The same turns again and again."""
    return [(n * every, turns[n % len(turns)]) for n in range(round(seconds / every))]


# name -> (how long, its steps). What a step doesn't name goes back to rest. "aside" is in robot widths.
MOVES = {
    "look": (3.4, [(0, {"look_x": -1, "head_x": -1.3, "tilt": -0.05}), (1.1, {"look_x": 1, "head_x": 1.3, "tilt": 0.05}),
                   (2.2, {"look_y": -1, "head_y": -0.8, "neck": 1})]),
    "tilt": (2.8, [(0, {"tilt": 0.18, "head_x": 0.5, "look_x": 0.4}), (1.4, {"tilt": -0.18, "head_x": -0.5, "look_x": -0.4})]),
    "nod": (1.4, _again(1.4, 0.18, {"head_y": 1.1, "look_y": 0.5}, {"head_y": -0.6, "look_y": -0.2})),
    "no": (1.3, _again(1.3, 0.2, {"head_x": -3, "lid": 0.4, "mouth": "flat"}, {"head_x": 3, "lid": 0.4, "mouth": "flat"})),
    "wave": (2.2, _again(2.2, 0.2, {"right": 2.9, "tilt": -0.1, "mouth": "smile"}, {"right": 1.5, "tilt": -0.1, "mouth": "smile"})),
    "stretch": (2.6, [(0, {**STAND, "neck": -0.8, "head_y": 0.6, "lid": 0.6}),
                      (0.4, {**STAND, "neck": 3, "left": 2.8, "right": 2.8, "eyes": "shut", "mouth": "open"}),
                      (1.9, {**STAND, "left": 1.2, "right": 1.2, "mouth": "smile"})]),
    "yawn": (2.4, [(0, {"head_y": -0.9, "tilt": -0.08, "lid": 0.7, "mouth": "yawn", "right": 2.4}), (1.5, {"head_y": 0.9, "lid": 0.8})]),
    "dance": (4.0, _again(4.0, 0.32, {**STAND, "head_x": -1.3, "tilt": -0.14, "left": 2.5, "right": 0.5, "eyes": "happy", "mouth": "smile", "fx": "notes"},
                          {**STAND, "head_x": 1.3, "tilt": 0.14, "left": 0.5, "right": 2.5, "eyes": "happy", "mouth": "smile", "fx": "notes"})),
    "hop": (1.0, [(0, {**STAND, "left": 1.6, "right": 1.6, "mouth": "smile", "hops": True})]),
    "read": (9.0, _again(9.0, 0.75, {"prop": "book", "head_y": 0.7, "look_y": 0.9, "look_x": -0.8, "head_x": -0.4},
                         {"prop": "book", "head_y": 0.7, "look_y": 0.9, "look_x": 0.0},
                         {"prop": "book", "head_y": 0.7, "look_y": 0.9, "look_x": 0.8, "head_x": 0.4})),
    "stroll": (7.0, [(0, {**STAND, "legs": "walk", "aside": 1.6, "head_x": 1.2, "look_x": 0.9}),
                     (2.6, {**STAND, "look_x": 0.9, "look_y": -0.8, "head_y": -0.7, "neck": 1.2}),
                     (3.6, {**STAND, "look_x": -0.6, "tilt": 0.12}),
                     (4.4, {**STAND, "legs": "walk", "head_x": -1.2, "look_x": -0.9})]),
    # What it does because of me
    "hunt": (1.0, [(0, {**STAND, "neck": 2.4, "right": 2.6, "left": 1.4, "mouth": "open", "fx": "alert", "aside": 0.35, "hops": True})]),
    "bounce": (0.5, [(0, {"left": 0.8, "right": 0.8, "eyes": "happy", "mouth": "smile", "hops": True})]),
    "land": (0.5, [(0, {"neck": -1, "head_y": 0.6, "left": 1.2, "right": 1.2, "lid": 0.5}), (0.2, {"neck": 0.8})]),
    "dizzy": (2.2, _again(2.2, 0.3, {"head_x": -1.2, "tilt": -0.14, "eyes": "dizzy", "mouth": "sad"},
                          {"head_x": 1.2, "tilt": 0.14, "eyes": "dizzy", "mouth": "sad"})),
}
# What it does by itself, and how many seconds it rests in between. The Bot page calls them Still, Calm and Lively.
LEVELS = {"calm": None, "normal": (("look", "tilt", "wave", "stretch", "yawn", "nod"), (9, 20)),
          "playful": (("look", "tilt", "wave", "stretch", "dance", "hop", "stroll", "nod"), (3, 8))}
STUDY = ("read",), (15, 35)  # quiet, or it would be a distraction itself


def glide(at, to, seconds, speed):
    """A part of the way there: fast at first and then slower, however often this is called."""
    return at + (to - at) * (1 - math.exp(-speed * seconds))


def aim(pointer, eyes, size):
    """Where to look, -1 to 1 each way. Near the robot a small move of the mouse is a small move of the eyes."""
    return tuple(math.tanh((p - e) / (1.2 * size)) for p, e in zip(pointer, eyes))


def hop(age):
    """How high it is after so many seconds of jumping, in its own heights."""
    return 0.22 * abs(math.sin(age * math.pi / 0.5))


def lid_at(age):
    """The eyelids during a blink: down and up again."""
    return math.sin(math.pi * age / BLINK_SECONDS) if 0 <= age < BLINK_SECONDS else 0


class Mouse:
    """What the pointer does to the robot. It sees only where the pointer is."""
    FAST = 14               # robot widths per second
    STROKES = 1.6           # so far over its head, back and forth, is a stroke

    def __init__(self):
        self.seen = deque(maxlen=40)  # (when, x, y) with the robot's feet at 0, 0 and its width as 1
        self.purrs_until = 0.0

    def see(self, now, x, y):
        self.seen.append((now, x, y))
        while now - self.seen[0][0] > 1.2:
            self.seen.popleft()
        points = list(self.seen)
        over = [abs(b[1] - a[1]) for a, b in zip(points, points[1:]) if self.on_head(*b[1:]) and self.on_head(*a[1:])]
        if sum(over) > self.STROKES and over[-1:] != [0]:
            self.purrs_until = now + 0.9

    @staticmethod
    def on_head(x, y):
        return abs(x) < 0.45 and -1 < y < -0.35

    def purrs(self, now):
        return now < self.purrs_until

    def rushes(self):
        """Did it just shoot past, not far away?"""
        if len(self.seen) < 3:
            return False
        (t1, x1, y1), (t2, x2, y2) = self.seen[-3], self.seen[-1]
        return t2 > t1 and math.hypot(x2 - x1, y2 - y1) / (t2 - t1) > self.FAST and math.hypot(x2, y2) < 5


# --- What it does because of me ---

def swing(age, seconds, most=1.0):
    """There and back once in so many seconds."""
    return most * math.sin(age * 2 * math.pi / seconds)


def turns(age, *steps):
    """(seconds, what) one after the other, again and again: which one is it now, and since when?"""
    age %= sum(seconds for seconds, _ in steps)
    for seconds, what in steps:
        if age < seconds:
            return what, age
        age -= seconds


def _talk(m, age, way, x, y):
    return {"tilt": swing(age, 1.6, 0.08), "head_y": swing(age, 0.9, 0.4) - 0.3, "right": 1.2 + swing(age, 2.1, 0.9), "left": 0.5 - swing(age, 2.1, 0.4),
            "look_x": x, "look_y": y, "head_x": x * 1.3}, {"mouth": "talk"}


def _march(m, age, way, x, y):
    return {**STAND, "head_y": 0.9, "look_y": 0.8, "lid": 0.35, "tilt": swing(age, 0.48, 0.06), "worry": 1}, {"legs": "walk", "mouth": "sad"}


def _scrolled(m, age, way, x, y):
    """A look at its battery, and a protest that grows."""
    mouth = "flat" if m.worry < 0.4 else "sad" if m.worry < 0.99 else "open"
    to = {"worry": m.worry, "look_y": 0.9, "head_y": 0.6}
    if way == 0:
        to.update(head_x=swing(age, 0.45, 2.4), look_y=0.2, head_y=0)
    elif way == 1:
        to.update(left=2.5, right=2.5, neck=0.8, look_y=0.9 if age < 0.8 else 0)
    else:
        to.update(tilt=swing(age, 0.9, 0.1), left=0.6, right=1.6)
    return to, {"mouth": mouth}


def _shorts(m, age, way, x, y):
    hands = 2.6 * max(0, min(1, m.worry * 4 - 2))  # to its head, for the last few
    return ({"look_x": x, "look_y": y, "head_x": x * 1.3, "head_y": y * 0.7, "lid": 0.55 * (1 - m.worry), "neck": 0.8, "tilt": (0.09, -0.09)[way],
             "worry": m.worry, "left": hands, "right": hands}, {"mouth": "flat" if m.worry < 0.5 else "sad"})


def _happy(m, age, way, x, y):
    flag = m.act.holds == "flag"
    to = {**STAND, "neck": 0.6, "tilt": swing(age, 1.05, 0.12)}
    if way == 0:
        to.update(left=2.4 + swing(age, 0.52, 0.5), right=2.4 - swing(age, 0.52, 0.5))
    elif way == 1:
        to.update(left=2.6 if age % 1 < 0.5 else 0.6, right=0.6 if age % 1 < 0.5 else 2.6, head_x=swing(age, 1, 1.4))
    else:
        to.update(left=0.7, right=2.8 if age % 0.5 < 0.25 else 1.8, head_y=-0.6)
    if flag:
        to["right"] = 2.4
    m.up = hop(age)
    return to, {"eyes": "happy", "mouth": "smile", "legs": "stand", "item": "flag" if flag else "", "step": int(age / 0.18) % STEPS}


def _late(m, age, way, x, y):
    """It looks at its watch, and then at me."""
    (watch, _), tap = turns(age, (2.6, True), (1.8, False)), int(age / 0.3) % 2
    to = {"look_y": 1, "head_y": 0.8, "tilt": (0.05, -0.05)[way]} if watch else {"look_x": x, "look_y": y, "head_x": x, "worry": 0.5}
    return to, {"mouth": "flat" if watch else "sad", "step": tap if watch else 0}


def _held(m, age, way, x, y):
    return {"left": 1.5, "right": 1.5, "look_y": 0.6}, {"mouth": "open"}


def _back(m, age, way, x, y):
    """It wakes up, blinks and waves once."""
    if age < 0.7:
        return {"lid": abs(math.sin(age * math.pi / 0.35)), "neck": 1.2, "head_y": -0.5}, {"mouth": "dot"}
    hand = 2.4 + swing(age, 0.45, 0.5)
    to = {"tilt": (-0.1, 0.1, 0)[way], "look_x": x, "look_y": y, "neck": 0.5}
    to |= {"right": hand} if way == 0 else {"left": hand} if way == 1 else {"left": hand, "right": hand}
    return to, {"mouth": "smile"}


def _proud(m, age, way, x, y):
    return {"right": 1.4 + swing(age, 1.2, 0.1), "tilt": 0.06, "look_x": x, "look_y": y}, {"mouth": "smile", "item": "thumb", "full": True, "eyes": "happy" if age > 1 else ""}


def _dizzy(m, age, way, x, y):
    turn = (1, -1)[way]
    return {"head_x": swing(age, 0.9, 1.3 * turn), "head_y": 0.4 * math.cos(age * 7), "tilt": swing(age, 0.9, 0.14 * turn)}, {"eyes": "dizzy", "mouth": "sad"}


def _work(m, age, way, x, y):
    return {"look_x": swing(age, 2.1, 0.7), "look_y": 0.9, "head_x": swing(age, 4.2, 0.8), "head_y": 0.6 + swing(age, 0.57, 0.4), "lid": 0.15,
            "tilt": swing(age, 4.2, 0.04)}, {}


def _type(m, age, way, x, y):
    """It reads what it types. The hands follow my rhythm, and rest when I pause."""
    taps = m.phase * 2
    to = {"look_x": swing(age, 3.2, 0.7), "look_y": 0.9, "head_y": 0.7 + 0.25 * math.sin(taps * math.pi), "lid": 0.12, "head_x": swing(age, 6.4, 0.7)}
    if way == 1:
        to.update(tilt=0.09, look_x=swing(age, 2.6, 0.5), head_x=0.8)
    elif way == 2 and age % 6 > 4.8:  # a look at the screen
        to.update(look_y=-0.6, look_x=0, head_y=-0.2)
    if m.act.glows:
        to.update(head_x=0, tilt=0, lid=0.2, look_x=swing(age, 3.2, 0.5))
    return to, {"step": int(taps) % STEPS, "glows": m.act.glows}


def _game(m, age, way, x, y):
    lean = swing(age, 3.4, 0.1) + swing(age, 1.3, 0.04)
    return {"look_x": 0.7 * m.side, "look_y": -0.5, "tilt": lean * (1, -1)[way], "head_x": lean * 10, "head_y": -0.3}, {"step": (0, 1, 2, 1, 3, 2, 0, 3)[int(age / 0.22) % 8]}


def _film(m, age, way, x, y):
    """One piece after the other, with its eyes on the film."""
    (step, _), chews = turns(age, (0.5, 0), (0.2, 1), (0.45, 2), ((1.9, 3.4)[way], 3)), int(age / 0.25) % 2
    mouth = "open" if step == 2 else ("flat" if chews else "dot") if step == 3 else "dot"
    return {"look_x": 0.7 * m.side, "look_y": -0.5, "head_x": 0.8 * m.side, "head_y": -0.4, "tilt": (0.04, -0.06)[way] * m.side}, {"step": step, "mouth": mouth}


def _lesson(m, age, way, x, y):
    writes, since = turns(age, ((5, 8)[way], False), (1.6, True))
    if writes:
        return {"look_x": -0.4, "look_y": 0.9, "head_y": 0.7, "head_x": -0.4}, {"step": 1 + int(since / 0.2) % 3}
    return {"look_x": 0.7 * m.side, "look_y": -0.5, "head_x": 0.8 * m.side, "head_y": -0.3, "tilt": (0, 0.06)[way]}, {}


def _read(m, age, way, x, y):
    line, page = age % 2.4 / 2.4, age % 11 - 10.4
    to = {"look_x": -0.8 + 1.6 * line if line < 0.85 else -0.8, "look_y": 0.9, "head_y": 0.7, "head_x": -0.3 + 0.6 * line, "tilt": (0, 0.07)[way]}
    return to, {"step": 1 + int(page / 0.2) if page >= 0 else 0}


def _stretch(m, age, way, x, y):
    if way == 0:  # the arms go out, and the fingers get some air
        return {"left": 1.6 + swing(age, 0.4, 0.15), "right": 1.6 - swing(age, 0.4, 0.15), "lid": 0.5, "neck": 0.5}, {"mouth": "smile"}
    return {"left": 2.9, "right": 2.9, "neck": 2, "lid": 0.7, "head_y": -0.4}, {"mouth": "open" if age < 1.1 else "smile"}


def _yawn(m, age, way, x, y):
    if age > 2.4:
        return {"head_y": 0.7, "lid": 0.6}, {}
    to = {"head_y": -0.9, "tilt": -0.08, "lid": 0.75, "right": 2.4}
    return (to if way == 0 else {**to, "tilt": 0.08, "right": 2.8, "left": 2.8, "neck": 1.5}), {"mouth": "yawn"}


def _sleep(m, age, way, x, y):
    return {"head_y": 1.0 + swing(age, 5.7, 0.3), "tilt": 0.1, "head_x": 0.5}, {"eyes": "shut", "mouth": "", "fx": "sleep"}


def _music(m, age, way, x, y):
    """A slow nod of its own. It doesn't hear the music."""
    nod = 0.45 + swing(age, 1.7, 0.6)
    to = {"look_x": x, "look_y": y, "head_x": x, "head_y": nod}
    if way == 1:
        to.update(tilt=swing(age, 3.4, 0.09), head_x=swing(age, 3.4, 0.7))
    return to, {"mouth": "smile", "eyes": "happy" if way == 2 else ""}


# action -> (its pose, how many variations it has)
POSES = {TALKING: (_talk, 1), LOCKED: (_march, 1), SCROLLED: (_scrolled, 3), HAPPY: (_happy, 3), LATE: (_late, 2), HELD: (_held, 1), BACK: (_back, 3),
         PROUD: (_proud, 1), DIZZY: (_dizzy, 2), WORKING: (_work, 1), SHORTS: (_shorts, 2), GAME: (_game, 2), FILM: (_film, 2), LESSON: (_lesson, 2),
         READING: (_read, 2), TYPING: (_type, 3), STRETCHING: (_stretch, 2), YAWNING: (_yawn, 2), SLEEPING: (_sleep, 1), MUSIC: (_music, 3)}
SLOW = (SLEEPING, SHORTS, READING, LESSON)  # few pictures are enough, unless something glides


class Motion:
    def __init__(self, chance=random):
        self.chance, self.at, self.to = chance, dict(REST), dict(REST)
        self.act, self.since, self.moved, self.began, self.planned = Act(IDLE), 0.0, 0.0, 0.0, None
        self.move, self.next, self.blink, self.up, self.side = None, None, None, 0.0, 1
        self.way, self.ways, self.vary, self.phase, self.worry, self.pace = 0, {}, 0.0, 0.0, 0.0, 1.0
        self.last_move = None
        self.words, self.busy = {}, False
        self.prop, self.drop, self.worn, self.shows = "", 0.0, {}, ()

    @property
    def state(self):
        return self.act.does

    def play(self, move, now, side=1):
        """side: 1 or -1, to the right or to the left."""
        self.move, self.began, self.side = move, now, side

    def plan(self, now, act, aim=(0.0, 0.0), level="normal", studying=False, purring=False, taps=0.0, hold=None, still=False, worry=0.0, legs=""):
        """What every part should do now. Returns if it moves so much that it needs many pictures.

        aim: where the mouse is, as from aim(). taps: how fast I type. hold: how fast I drag it, or None.
        still: no moves of its own, because its panel is open. worry: 0 to 1. legs: "walk" while it goes somewhere."""
        if self.blink is None:
            self.blink, self.next = now + 3, now + self.chance.uniform(4, 8)
        gone, self.planned = now - (self.planned if self.planned is not None else now), now
        frozen = level == "calm"  # "Still" on the Bot page: only its eyes move, and what it holds
        self.pace = 0.6 if studying else 1.0
        if act.does != self.act.does:
            self.since = now
            self.choose(act.does, now)
            if act.does not in (IDLE, MUSIC, SHORTS):
                self.move = None
        elif now >= self.vary:
            self.choose(act.does, now)
        self.act, self.worry = act, worry
        self.phase += 0 if frozen else taps * gone * self.pace
        if now >= self.blink + BLINK_SECONDS:
            self.blink = now + self.chance.uniform(2.5, 6)
        if self.move and now - self.began >= MOVES[self.move][0]:
            self.move, self.next = None, now + self.chance.uniform(*self.pause(level, studying)[1])
        if act.does != IDLE or still or purring or act.holds:
            self.next = max(self.next, now + 1.5)
        elif not self.move and now >= self.next:
            moves, pause = self.pause(level, studying)
            self.next = now + pause[0]
            if moves:
                self.last_move = self.chance.choice([m for m in moves if m != self.last_move] or moves)
                self.play(self.last_move, now, self.side)

        age, (x, y), self.up = 0.0 if frozen else (now - self.since) * self.pace, aim, 0.0
        to, self.words, always = {"look_x": x, "look_y": y, "head_x": x * 1.3, "head_y": y * 0.7, "tilt": x * 0.05}, {}, True
        if self.move:
            found = [step for at, step in MOVES[self.move][1] if at <= now - self.began][-1]
            to = {**to, "look_x": 0, "look_y": 0, "head_x": 0, "head_y": 0, "tilt": 0, **{k: v for k, v in found.items() if k in REST}}
            for part in ("aside", "look_x", "head_x", "tilt"):
                to[part] = to.get(part, 0) * self.side
            if self.side < 0:
                to["left"], to["right"] = to.get("right", 0), to.get("left", 0)
            self.words = {k: v for k, v in found.items() if k in ("legs", "eyes", "mouth", "prop", "fx")}
            self.up = hop(now - self.began) if found.get("hops") else 0.0
        elif purring and act.does in (IDLE, MUSIC):
            to = {"head_y": 0.5, "tilt": swing(now, 1.26, 0.12), "head_x": x, "left": 0.4, "right": 0.4}
            self.words = {"eyes": "happy", "mouth": "smile", "fx": "hearts"}
        elif act.does in POSES:
            to, self.words = POSES[act.does][0](self, age, self.way, x, y)
            to = {**to}
            self.words = {**{k: v for k, v in to.items() if k not in REST}, **self.words}
            always = act.does not in SLOW and not frozen
        else:
            always = False
            if act.holds == "lamp":
                to.update(right=1.9, lid=0.3)
                self.words = {"item": "lamp", "step": 0 if frozen else int(now / 1.5) % 2}
            if not frozen:
                to["head_y"] += 0.22 * math.sin(now * 1.5)  # it breathes
        if act.holds and self.words.get("item", "") != act.holds and not self.move:
            self.words["prop"] = act.holds
        if hold is not None:
            to.update(neck=2.2, down=0, tilt=max(-0.28, min(0.28, -hold * 0.03)))
            self.words["legs"] = "dangle"
            always = True
        elif legs:
            to["down"], self.words["legs"], always = 0, legs, True
        if "low" in act.wears:
            to["lid"] = max(to.get("lid", 0), 0.4)
        if studying and not self.move:  # small, so it never pulls my eyes away
            for part in ("head_x", "head_y", "tilt", "neck", "left", "right"):
                to[part] = to.get(part, 0) * (0.85 if part in ("left", "right") else 0.5)
            self.up *= 0.4
        self.to = {**REST, **{k: v for k, v in to.items() if k in REST}}
        self.to["lid"] = max(self.to["lid"], lid_at(now - self.blink))
        self.wear(act.wears)
        glides = any(abs(self.to[part] - self.at[part]) * MATTERS.get(part, 1) > 0.12 for part in REST)
        self.busy = always or self.blink <= now or glides or self.words.get("prop", "") != self.prop or self.drop > 0.02 or any(
            abs(up - (0 if name in act.wears else WORN_HEIGHT)) > 0.2 for name, up in self.worn.items())
        return self.busy

    def choose(self, does, now):
        """Another variation than the last time."""
        count = POSES[does][1] if does in POSES else 1
        others = [n for n in range(count) if n != self.ways.get(does)] or [0]
        self.way = self.ways[does] = self.chance.choice(others) if len(others) > 1 else others[0]
        self.vary = now + self.chance.uniform(*VARY_SECONDS)

    def wear(self, names):
        for name in names:
            self.worn.setdefault(name, WORN_HEIGHT)
        self.shows = names

    @staticmethod
    def pause(level, studying):
        """(the moves to choose from, the seconds between them)"""
        return (STUDY if studying and level != "calm" else LEVELS[level]) or ((), (9, 20))

    def figure(self, now):
        """Go a part of the way there, and say how it stands."""
        seconds, self.moved = min(0.08, now - self.moved), now
        walks = abs(self.to["aside"] - self.at["aside"]) > 0.02
        for part, to in self.to.items():
            if part == "aside":  # a walk, at the same speed all the time
                far = to - self.at[part]
                self.at[part] += max(-0.9 * seconds, min(0.9 * seconds, far))
            else:
                self.at[part] = glide(self.at[part], to, seconds, SPEED[part] * self.pace)
        for name, up in list(self.worn.items()):
            self.worn[name] = glide(up, 0 if name in self.shows else WORN_HEIGHT + 1, seconds, WORN_SPEED)
            if self.worn[name] > WORN_HEIGHT:
                del self.worn[name]
        words, at = {"legs": "sit" if self.at["down"] > 1.2 else "stand", **self.words}, self.at
        wanted = words.pop("prop", "")
        if wanted != self.prop:  # first the old one goes down
            self.drop = glide(self.drop, PROP_DEPTH + 1, seconds, PROP_SPEED) if self.prop else PROP_DEPTH
            if self.drop >= PROP_DEPTH - 1.5:
                self.prop = wanted
        else:
            self.drop = glide(self.drop, 0, seconds, PROP_SPEED)
        if walks and words["legs"] != "dangle":
            words["legs"] = "walk"
        elif words["legs"] == "walk" and self.move:
            words["legs"] = "stand"
        beat = next((STEP_SECONDS[w] for w in (self.prop, words.get("mouth"), words["legs"], words.get("fx")) if w in STEP_SECONDS), None)
        if "step" not in words or words["legs"] in ("walk", "dangle"):
            words["step"] = int((now - self.since) / beat) % STEPS if beat else 0
        return Figure(look=(at["look_x"], at["look_y"]), lid=at["lid"], head=(at["head_x"], at["head_y"]), tilt=at["tilt"], neck=at["neck"],
                      down=at["down"], arms=(max(0, at["left"]), max(0, at["right"])), prop=self.prop, drop=self.drop if self.prop else 0.0,
                      worn=tuple(sorted(self.worn.items())), worry=at["worry"], **words)


def steady(figure, k):
    """The same figure without differences that no pixel would show, so that it isn't drawn again for nothing."""
    near = lambda value, part=k: round(value * part) / part
    return figure._replace(look=tuple(map(near, figure.look)), head=tuple(map(near, figure.head)), lid=near(figure.lid, 3 * k), tilt=near(figure.tilt, 10 * k),
                           neck=near(figure.neck), down=near(figure.down), arms=tuple(near(a, 5) for a in figure.arms), drop=near(figure.drop),
                           worn=tuple((name, near(up)) for name, up in figure.worn), worry=near(figure.worry, 12))
