"""How the robot moves: what each part of it aims for, and how it glides there. No Tk, no Windows and no clock.

A move is a list of (second, what its parts should do). The parts glide from one to the next, so nothing ever jumps.
"""
import math
import random
from collections import deque

from .pet import HAPPY, IDLE, LOCKED, PEEK, SLEEPING, SUSPICIOUS, TALKING, WORKING
from .pet_art import SIT, STEPS, Figure

REST = {"look_x": 0.0, "look_y": 0.0, "lid": 0.0, "head_x": 0.0, "head_y": 0.0, "tilt": 0.0, "neck": 0.0, "down": SIT,
        "left": 0.0, "right": 0.0, "aside": 0.0}
SPEED = {"look_x": 9, "look_y": 9, "head_x": 6, "head_y": 7, "tilt": 6, "neck": 8, "down": 14, "left": 11, "right": 11, "lid": 14}
MATTERS = {"tilt": 12, "aside": 0}  # how much a part shows, in squares. The others: 1
STEP_SECONDS = {"walk": 0.12, "laptop": 0.14, "talk": 0.11, "dangle": 0.16, "sleep": 0.8, "hearts": 0.3, "notes": 0.3}
BLINK_SECONDS = 0.35
STAND = {"down": 0.0, "legs": "stand"}

def _swing(seconds, every, *turns):
    """The same turns again and again."""
    return [(n * every, turns[n % len(turns)]) for n in range(round(seconds / every))]


# name -> (how long, its steps). What a step doesn't name goes back to rest. "aside" is in robot widths.
MOVES = {
    "look": (3.4, [(0, {"look_x": -1, "head_x": -1.3, "tilt": -0.05}), (1.1, {"look_x": 1, "head_x": 1.3, "tilt": 0.05}),
                   (2.2, {"look_y": -1, "head_y": -0.8, "neck": 1})]),
    "tilt": (2.8, [(0, {"tilt": 0.18, "head_x": 0.5, "look_x": 0.4}), (1.4, {"tilt": -0.18, "head_x": -0.5, "look_x": -0.4})]),
    "nod": (1.4, _swing(1.4, 0.18, {"head_y": 1.1, "look_y": 0.5}, {"head_y": -0.6, "look_y": -0.2})),
    "no": (1.3, _swing(1.3, 0.2, {"head_x": -3, "lid": 0.4, "mouth": "flat"}, {"head_x": 3, "lid": 0.4, "mouth": "flat"})),
    "wave": (2.2, _swing(2.2, 0.2, {"right": 2.9, "tilt": -0.1, "mouth": "smile"}, {"right": 1.5, "tilt": -0.1, "mouth": "smile"})),
    "stretch": (2.6, [(0, {**STAND, "neck": -0.8, "head_y": 0.6, "lid": 0.6}),
                      (0.4, {**STAND, "neck": 3, "left": 2.8, "right": 2.8, "eyes": "shut", "mouth": "open"}),
                      (1.9, {**STAND, "left": 1.2, "right": 1.2, "mouth": "smile"})]),
    "yawn": (2.4, [(0, {"head_y": -0.9, "tilt": -0.08, "lid": 0.7, "mouth": "open", "right": 2.4}), (1.5, {"head_y": 0.9, "lid": 0.8})]),
    "dance": (4.0, _swing(4.0, 0.32, {**STAND, "head_x": -1.3, "tilt": -0.14, "left": 2.5, "right": 0.5, "eyes": "happy", "mouth": "smile", "fx": "notes"},
                          {**STAND, "head_x": 1.3, "tilt": 0.14, "left": 0.5, "right": 2.5, "eyes": "happy", "mouth": "smile", "fx": "notes"})),
    "hop": (1.0, [(0, {**STAND, "left": 1.6, "right": 1.6, "mouth": "smile", "hops": True})]),
    "read": (9.0, _swing(9.0, 0.75, {"prop": "book", "head_y": 0.7, "look_y": 0.9, "look_x": -0.8, "head_x": -0.4},
                         {"prop": "book", "head_y": 0.7, "look_y": 0.9, "look_x": 0.0},
                         {"prop": "book", "head_y": 0.7, "look_y": 0.9, "look_x": 0.8, "head_x": 0.4})),
    "stroll": (7.0, [(0, {**STAND, "legs": "walk", "aside": 1.6, "head_x": 1.2, "look_x": 0.9}),
                     (2.6, {**STAND, "look_x": 0.9, "look_y": -0.8, "head_y": -0.7, "neck": 1.2}),
                     (3.6, {**STAND, "look_x": -0.6, "tilt": 0.12}),
                     (4.4, {**STAND, "legs": "walk", "head_x": -1.2, "look_x": -0.9})]),
    # What it does because of me
    "hunt": (1.0, [(0, {**STAND, "neck": 2.4, "right": 2.6, "left": 1.4, "mouth": "open", "fx": "alert", "aside": 0.35, "hops": True})]),
    "land": (0.5, [(0, {"neck": -1, "head_y": 0.6, "left": 1.2, "right": 1.2, "lid": 0.5}), (0.2, {"neck": 0.8})]),
    "dizzy": (2.2, _swing(2.2, 0.3, {"head_x": -1.2, "tilt": -0.14, "eyes": "dizzy", "mouth": "sad"},
                          {"head_x": 1.2, "tilt": 0.14, "eyes": "dizzy", "mouth": "sad"})),
}
# What it does by itself, and how many seconds it rests in between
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


class Typing:
    """Am I typing somewhere? Windows only says when the last input was, not what. Input while the mouse rests is likely a key."""

    def __init__(self):
        self.last, self.pointer, self.times = None, None, deque(maxlen=20)

    def see(self, now, last_input, pointer):
        if self.last is not None and last_input != self.last and pointer == self.pointer:
            self.times.append(now)
        self.last, self.pointer = last_input, pointer
        while self.times and now - self.times[0] > 1.2:
            self.times.popleft()
        return len(self.times) >= 3


class Motion:
    def __init__(self, chance=random):
        self.chance, self.at, self.to = chance, dict(REST), dict(REST)
        self.state, self.since, self.moved, self.began = IDLE, 0.0, 0.0, 0.0
        self.move, self.next, self.blink, self.up, self.side = None, None, None, 0.0, 1
        self.words, self.busy = {}, False

    def play(self, move, now, side=1):
        """side: 1 or -1, to the right or to the left."""
        self.move, self.began, self.side = move, now, side

    def plan(self, now, state, aim=(0.0, 0.0), level="normal", studying=False, purring=False, typing=False, hold=None, still=False):
        """What every part should do now. Returns if it moves so much that it needs many pictures.

        aim: where the mouse is, as from aim(). typing: I type somewhere. hold: how fast I drag it, or None.
        still: no moves of its own, because its panel is open."""
        if self.blink is None:
            self.blink, self.next = now + 3, now + self.chance.uniform(4, 8)
        if state != self.state:
            self.state, self.since = state, now
            if state not in (IDLE, SUSPICIOUS):
                self.move = None
        if now >= self.blink + BLINK_SECONDS:
            self.blink = now + self.chance.uniform(2.5, 6)
        if self.move and now - self.began >= MOVES[self.move][0]:
            self.move, self.next = None, now + self.chance.uniform(*self.pause(level, studying)[1])
        if state != IDLE or still or typing or purring:
            self.next = max(self.next, now + 1.5)
        elif not self.move and now >= self.next:
            moves, pause = self.pause(level, studying)
            self.next = now + pause[0]
            if moves:
                self.play(self.chance.choice(moves), now, self.side)

        age, (x, y), self.up, self.words = now - self.since, aim, 0.0, {}
        to = {"look_x": x, "look_y": y, "head_x": x * 1.3, "head_y": y * 0.7, "tilt": x * 0.05}
        beat = lambda speed: math.sin(age * speed)
        always = True
        if hold is not None:
            to = {"neck": 2.2, "down": 0, "tilt": max(-0.28, min(0.28, -hold * 0.03)), "left": 1.5, "right": 1.5, "look_y": 0.6}
            self.words = {"legs": "dangle", "mouth": "open"}
        elif state == LOCKED:
            to = {"down": 0, "head_y": 0.9, "look_y": 0.8, "lid": 0.35, "tilt": 0.06 * beat(13)}
            self.words = {"legs": "walk", "mouth": "sad"}
        elif state == TALKING:
            to.update(tilt=0.08 * beat(4), head_y=0.4 * beat(7) - 0.3, right=1.2 + 0.9 * beat(3), left=0.5 - 0.4 * beat(3))
            self.words = {"mouth": "talk"}
        elif state == WORKING or typing and state == IDLE:  # it reads what it types
            to = {"look_x": 0.7 * beat(3), "look_y": 0.9, "head_x": 0.8 * beat(1.5), "head_y": 0.6 + 0.4 * beat(11), "lid": 0.15, "tilt": 0.04 * beat(1.5)}
            self.words = {"prop": "laptop"}
        elif state == HAPPY:
            to = {"down": 0, "left": 2.4 + 0.5 * beat(12), "right": 2.4 - 0.5 * beat(12), "tilt": 0.12 * beat(6), "neck": 0.6}
            self.words, self.up = {"legs": "stand", "eyes": "happy", "mouth": "smile"}, hop(age)
        elif state == SLEEPING:
            to = {"head_y": 1.0 + 0.3 * beat(1.1), "tilt": 0.1, "head_x": 0.5}
            self.words, always = {"eyes": "shut", "mouth": "", "fx": "sleep"}, False
        elif purring and state == IDLE:
            to = {"head_y": 0.5, "tilt": 0.12 * beat(5), "head_x": x, "left": 0.4, "right": 0.4}
            self.words = {"eyes": "happy", "mouth": "smile", "fx": "hearts"}
        elif self.move:
            found = [step for at, step in MOVES[self.move][1] if at <= now - self.began][-1]
            to = {**to, "look_x": 0, "look_y": 0, "head_x": 0, "head_y": 0, "tilt": 0, **{k: v for k, v in found.items() if k in REST}}
            for part in ("aside", "look_x", "head_x", "tilt"):
                to[part] = to.get(part, 0) * self.side
            if self.side < 0:
                to["left"], to["right"] = to.get("right", 0), to.get("left", 0)
            self.words = {k: v for k, v in found.items() if k in ("legs", "eyes", "mouth", "prop", "fx")}
            self.up = hop(now - self.began) if found.get("hops") else 0.0
            always = self.move != "read"
        else:
            always = False
            if state == SUSPICIOUS:
                to.update(lid=0.55, neck=0.8, tilt=0.09)
                self.words = {"mouth": "flat"}
            elif state == IDLE and level != "calm":
                to["head_y"] += 0.22 * math.sin(now * 1.5)  # it breathes
        self.to = {**REST, **to}
        self.to["lid"] = max(self.to["lid"], lid_at(now - self.blink))
        self.busy = always or self.blink <= now or any(
            abs(self.to[part] - self.at[part]) * MATTERS.get(part, 1) > 0.12 for part in REST)
        return self.busy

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
                self.at[part] = glide(self.at[part], to, seconds, SPEED[part])
        at = self.at
        words = {"legs": "sit" if at["down"] > 1.2 else "stand", **self.words}
        if walks and words["legs"] != "dangle":
            words["legs"] = "walk"
        elif words["legs"] == "walk" and self.move:
            words["legs"] = "stand"
        beat = next((STEP_SECONDS[w] for w in (words.get("prop"), words.get("mouth"), words["legs"], words.get("fx")) if w in STEP_SECONDS), None)
        return Figure(look=(at["look_x"], at["look_y"]), lid=at["lid"], head=(at["head_x"], at["head_y"]), tilt=at["tilt"], neck=at["neck"],
                      down=at["down"], arms=(max(0, at["left"]), max(0, at["right"])), step=int((now - self.since) / beat) % STEPS if beat else 0, **words)


def steady(figure, k):
    """The same figure without differences that no pixel would show, so that it isn't drawn again for nothing."""
    near = lambda value, part=k: round(value * part) / part
    return figure._replace(look=tuple(map(near, figure.look)), head=tuple(map(near, figure.head)), lid=near(figure.lid, 3 * k), tilt=near(figure.tilt, 10 * k),
                           neck=near(figure.neck), down=near(figure.down), arms=tuple(near(a, 5) for a in figure.arms))
