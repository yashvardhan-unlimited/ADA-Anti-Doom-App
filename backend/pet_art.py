"""The robot's pictures, drawn in code. No Tk and no files, so the Bot page can show the same robot.

Lengths are in squares, and a square has 2 x 2 dots. Each part is drawn in dots, gets a dark edge and is made bigger with
hard edges. Then the parts are put together in real pixels, so the head and the eyes glide and don't jump from dot to dot.
"""
from functools import lru_cache
from math import cos, hypot, sin
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw

from .logo import DARK, MAIN
from .pet_heroes import MASKS, MASK_INK, back, chest, headgear, mask_eyes, mask_face, mix

DOTS = 2                   # each way in a square
GRID = 24                  # the robot's own squares each way, 4 pixels each at 100% scaling: 96 in all
LEFT, TOP = 4, 10          # empty squares around it, for ears, raised arms and the long neck
WIDE, HIGH = GRID + 2 * LEFT, GRID + TOP
SIT = 2                    # so many squares lower than when it stands
STEPS = 4                  # pictures in each movement of hands, legs and mouth
WHITE = "#eff4f1"

# (light, middle, shade). The others are worked out from one colour, as is a colour of my own.
BODIES = {"steel": ("#dfe7e3", "#a9b8b0", "#5b6b64"), "emerald": ("#8fe3b4", "#2f9c65", "#0f5535"),
          "midnight": ("#93a8c4", "#4b607e", "#26354b"), "gold": ("#fbe6a2", "#d3a53a", "#7d5b17"),
          "crimson": ("#f3aaa0", "#b8483c", "#662019"), "violet": ("#d3c0f5", "#8468bd", "#45326e"),
          "arctic": ("#ffffff", "#dfe8ec", "#93a5ae"), "coal": ("#6b7680", "#343b42", "#191d21"),
          "ocean": "#2f86b8", "rose": "#e58aa8", "lime": "#8cc63f", "copper": "#c8743a", "banana": "#f2cf3b", "mint": "#8fd8c0"}
GLOWS = {"emerald": MAIN, "ice": "#7fd4ff", "amber": "#ffc14d", "pink": "#ff8fc0", "red": "#ff5548", "white": "#f2f6f4", "violet": "#b48cff"}
PUPILS = {"emerald": "#168350", "ice": "#1c6fa8", "amber": "#a35f00", "pink": "#b93877", "red": "#a32a1f", "white": "#3c4a52", "violet": "#6a3fc0"}
# x, y: which dot
PATTERNS = {"plain": lambda x, y: False, "stripes": lambda x, y: y % 6 < 3, "zebra": lambda x, y: (x + round(2 * sin(y / 2))) % 7 < 3,
            "checks": lambda x, y: (x // 3 + y // 3) % 2 == 0, "spots": lambda x, y: hypot((x + y // 7 * 4) % 8 - 3.5, y % 7 - 3) < 1.9,
            "halves": lambda x, y: x >= 24, "camo": lambda x, y: sin(x * 0.55 + y * 0.2) + sin(y * 0.75 - x * 0.25) > 0.35,
            "circuit": lambda x, y: x % 6 == 2 and y % 12 < 8 or y % 6 == 1 and x % 9 < 6 or x % 9 in (6, 7) and y % 12 in (1, 2),
            "fade": lambda x, y: (y - 8) / 34 > ((x % 2) * 2 + (y % 2) * 3 ^ (x % 2)) / 4 + 0.1,
            "scales": lambda x, y: hypot((x + y // 4 * 3) % 6 - 2.5, y % 4 + 0.5) > 3.1}
EYES = ("square", "round", "glow", "dots", "single", "visor")
# Rows above the head, so that my task stands above them
HATS = {"arrow": 3, "antenna": 3, "crown": 3, "headphones": 2, "ears": 3, "bunny": 5, "horns": 3, "sprout": 4, "halo": 3,
        "party": 5, "cap": 3, "santa": 4, "propeller": 3, "none": 0}
EXTRAS = ("none", "glasses", "scarf", "bowtie", "cape")
SMALLEST, LARGEST = 50, 250  # percent


class Design(NamedTuple):
    body: str = "steel"
    trim: str = "same"      # arms, legs and the pattern
    pattern: str = "plain"
    glow: str = "emerald"
    eyes: str = "square"
    hat: str = "arrow"
    extra: str = "none"
    mask: str = "none"      # the face, headgear and costume of a hero, from pet_heroes.py


SKINS = {
    "Classic": Design(),
    "Iron": Design("#b3242c", "#d9a62e", "plain", "ice", hat="none", mask="iron"),
    "Doom": Design("#2f6e40", "#8d9b95", "plain", "emerald", hat="none", extra="cape", mask="doom"),
    "Spider": Design("#c9252d", "#2456a6", "plain", "ice", hat="none", mask="spider"),
    "Cyclops": Design("#2350a0", "#e8b92e", "plain", "red", hat="none", mask="cyclops"),
    "Panther": Design("#2b2d36", "#3b3e4a", "plain", "violet", hat="none", mask="panther"),
    "Captain": Design("#2a5caa", "#c22f36", "plain", "ice", hat="none", mask="captain"),
    "Thunder": Design("#4b5561", "#98a6ae", "plain", "ice", hat="none", extra="cape", mask="thunder"),
    "Giant": Design("#5da53c", "#4f9133", "plain", "emerald", "round", "none", mask="giant"),
    "Claws": Design("#efc22a", "#2a55a5", "plain", "ice", hat="none", mask="claws"),
    "Mercenary": Design("#b9222a", "#2c2d33", "plain", "red", hat="none", mask="mercenary"),
    "Sorcerer": Design("#27477f", "#d9a62e", "plain", "amber", hat="none", mask="sorcerer"),
    "Titan": Design("#30497c", "#d9a62e", "plain", "violet", hat="none", mask="titan"),
    "Trickster": Design("#256b45", "#d9a62e", "plain", "emerald", hat="none", extra="cape", mask="trickster"),
    "Symbiote": Design("#1d1f27", "#2b2e39", "plain", "white", hat="none", mask="symbiote"),
    "Tree": Design("#8a5a33", "#6d4526", "plain", "amber", "round", "none", mask="tree"),
}


CAPES = {"doom": "#3f9a59", "thunder": "#e0353d", "trickster": "#3a9a63"}  # the others have a cape in the colour of their light


NIGHTCAP = 5  # squares over the head


def headroom(design, worn=()):
    """Squares over the head that its hat needs."""
    return max(HATS[design.hat], MASKS[design.mask], NIGHTCAP * any(name == "cap" for name, _ in worn))


class Figure(NamedTuple):
    """How it stands at one moment. Lengths are in squares, and x goes to the right."""
    look: tuple = (0.0, 0.0)  # where the eyes point, -1 to 1 each way
    lid: float = 0.0          # 0 is open and 1 is shut
    head: tuple = (0.0, 0.0)
    tilt: float = 0.0         # in radians, to the right
    neck: float = 0.0         # how far it is pulled out
    down: float = SIT
    arms: tuple = (0.0, 0.0)  # left and right: 0 hangs down and 3 is up
    legs: str = "sit"         # sit, stand, walk or dangle
    eyes: str = ""            # happy, shut or dizzy
    mouth: str = "dot"        # dot, flat, smile, sad, talk, open, yawn
    prop: str = ""            # from PROPS, or "watch popcorn" and "watch pad"
    fx: str = ""              # sleep, hearts, notes or alert
    step: int = 0
    drop: float = 0.0         # how far the prop still is below its place
    item: str = ""            # in its right hand: flag, lamp or thumb
    worn: tuple = ()          # (phones, glasses, cap, plug or low; how far it is above its place), one for each
    worry: float = 0.0        # 0 to 1
    glows: bool = False       # its eyes
    full: bool = False        # its battery, for a moment


@lru_cache
def tones(name):
    """(light, middle, shade) of a colour from the list or of my own, such as #a0b1c2."""
    found = BODIES.get(name, name)
    return found if isinstance(found, tuple) else (mix(found, "#ffffff", 0.5), found, mix(found, "#000000", 0.5))


def limbs(design):
    """(hands and feet, arms and legs)"""
    light, middle, shade = tones(design.body if design.trim == "same" else design.trim)
    return (light, shade) if design.trim == "same" else (middle, mix(middle, shade, 0.6))


# --- The parts ---

class Pen:
    """Draws on the dots. x2 and y2 are where the shape ends, and half squares are fine."""

    def __init__(self, image):
        self.image, self.pen = image, ImageDraw.Draw(image)

    def box(self, x1, y1, x2, y2, colour):
        x1, x2, y1, y2 = (round((x1 + LEFT) * DOTS), round((x2 + LEFT) * DOTS), round((y1 + TOP) * DOTS), round((y2 + TOP) * DOTS))
        if x2 > x1 and y2 > y1:
            self.pen.rectangle((x1, y1, x2 - 1, y2 - 1), fill=colour)

    def round(self, x1, y1, x2, y2, colour, corner=(1, 0.5)):
        """A box with steps for corners: how far each half row from the edge goes in."""
        for n, inset in enumerate(corner):
            for y in (y1 + n / 2, y2 - n / 2 - 0.5):
                self.box(x1 + inset, y, x2 - inset, y + 0.5, colour)
        self.box(x1, y1 + len(corner) / 2, x2, y2 - len(corner) / 2, colour)

    def rows(self, x, y, rows, colours):
        """Small pictures: one letter for each dot."""
        for n, row in enumerate(rows):
            for m, letter in enumerate(row):
                if letter in colours:
                    self.box(x + m / 2, y + n / 2, x + m / 2 + 0.5, y + n / 2 + 0.5, colours[letter])

    def shade(self, plain, pattern, second):
        """The pattern goes on every dot of the main colour."""
        plain, second = ((*bytes.fromhex(c[1:]), 255) for c in (plain, second))
        for x in range(self.image.width):
            for y in range(self.image.height):
                if self.image.getpixel((x, y)) == plain and pattern(x - LEFT * DOTS, y - TOP * DOTS):
                    self.image.putpixel((x, y), second)


def _part(paint):
    """paint(pen, *choices) draws one part. It is kept, because most pictures use the same ones again."""
    @lru_cache(maxsize=96)
    def made(k, edge, *choices):
        small = Image.new("RGBA", (WIDE * DOTS, HIGH * DOTS))
        paint(Pen(small), *choices)
        if edge:  # one dark dot all around
            solid, wider = small.getchannel("A"), small.getchannel("A")
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                wider = ImageChops.lighter(wider, solid.transform(solid.size, Image.AFFINE, (1, 0, dx, 0, 1, dy)))
            behind = Image.new("RGBA", small.size, edge)
            behind.putalpha(wider)
            behind.alpha_composite(small)
            small = behind
        return small.resize((round(WIDE * k), round(HIGH * k)), Image.NEAREST)
    return made


def _pattern(pen, design):
    light, main, dark = tones(design.body)
    pen.shade(main, PATTERNS[design.pattern], mix(main, dark, 0.7) if design.trim == "same" else tones(design.trim)[1])


@_part
def _cape(pen, design):
    back(pen, design.mask)
    if design.extra != "cape":
        return
    glow = CAPES.get(design.mask, GLOWS[design.glow])
    cloth, fold = mix(glow, "#000000", 0.2), mix(glow, "#000000", 0.45)
    pen.round(4.5, 14, 19.5, 18, cloth)
    pen.box(4, 16, 20, 19, cloth)
    pen.box(3, 19, 21, 21.5, cloth)
    for x in (4, 6, 18, 20):
        pen.box(x - 0.5, 17, x, 22, fold)
    for x in (3, 5, 18, 20):
        pen.box(x, 21.5, x + 1.5, 22, cloth)


@_part
def _torso(pen, design, battery, full):
    light, main, dark = tones(design.body)
    glow = GLOWS[design.glow]
    pen.round(6, 14, 18, 21.5, main)
    _pattern(pen, design)
    pen.box(6, 15, 6.5, 20.5, light)
    pen.box(6.5, 14.5, 7, 20.5, mix(light, main, 0.5))
    pen.box(17.5, 15, 18, 20.5, dark)
    pen.box(17, 14.5, 17.5, 21, mix(dark, main, 0.5))
    pen.box(7, 21, 17, 21.5, dark)
    pen.box(16, 15.5, 16.5, 16, dark)  # screws
    pen.box(16, 19.5, 16.5, 20, dark)
    chest(pen, design.mask)
    if full:  # it shines
        pen.round(7, 14, 15.5, 20.5, mix(glow, "#ffffff", 0.35), (0.5,))
    pen.round(7.5, 14.5, 15, 20, mix(dark, "#000000", 0.35), (0.5,))  # a battery that drains from the right
    pen.round(15, 16, 16, 18, mix(dark, "#000000", 0.35), (0.5,))
    pen.box(8, 15, 14.5, 19.5, DARK)
    shine, low = mix(glow, "#ffffff", 0.55), mix(glow, "#000000", 0.25)
    for cell in range(20 if full else battery):
        x, y = 8.5 + cell // 4, 18 - cell % 4
        pen.box(x, y, x + 1, y + 1, glow)
        pen.box(x, y, x + (cell < 4) * 0.5, y + 1, shine)
        pen.box(x + 0.5, y + 0.5, x + 1, y + 1, low if cell % 4 == 0 else glow)
    if design.extra in ("scarf", "cape"):
        own = CAPES.get(design.mask, glow)
        cloth, fold = mix(own, "#000000", 0.12), mix(own, "#000000", 0.45)
        pen.round(6, 13.5, 18, 15, cloth, (0.5,))
        pen.box(6.5, 14.5, 17.5, 15, fold)
        if design.extra == "scarf":
            pen.round(15, 14.5, 18, 20, cloth, (0.5,))
            for y in (16, 18):
                pen.box(15, y, 18, y + 0.5, WHITE)
            for x in (15, 16, 17):
                pen.box(x, 20, x + 0.5, 20.5, fold)
        else:
            pen.round(11, 13.5, 13, 15.5, GLOWS["amber"], (0.5,))  # its buckle
    elif design.extra == "bowtie":
        pen.rows(8.5, 13.5, ("aa.........aa", "aaaa.bbb.aaaa", "acaaabbbaaaca", "aaaa.bbb.aaaa", "aa.........aa"),
                 {"a": glow, "b": mix(glow, "#000000", 0.35), "c": shine})


@_part
def _legs(pen, design, legs, step):
    hand, limb = limbs(design)
    sole, bright = mix(limb, "#000000", 0.35), mix(hand, "#ffffff", 0.35)
    if legs == "sit":  # they point forward, so the soles show
        for x in (5.5, 13.5):
            pen.round(x, 21.5, x + 5, 24, hand)
            pen.round(x + 1, 22, x + 4, 23.5, limb, (0.5,))
            pen.box(x + 1.5, 22.5, x + 3.5, 23, sole)
            pen.box(x + 1, 21.5, x + 3, 22, bright)
        return
    lift = (step in (0, 1), step in (2, 3)) if legs in ("walk", "dangle") else (False, False)
    for x, up in zip((7, 13), lift):
        pen.box(x + 0.5, 20, x + 3.5, 23 - up, limb)
        pen.box(x + 0.5, 20, x + 1, 23 - up, mix(limb, hand, 0.4))
        pen.box(x + 0.5, 21.5 - up * 0.5, x + 3.5, 22 - up * 0.5, sole)  # the knee
        pen.round(x, 22.5 - up, x + 4, 24 - up, hand, (0.5,))
        pen.box(x + 0.5, 22.5 - up, x + 2, 23 - up, bright)
        pen.box(x, 23.5 - up, x + 4, 24 - up, sole)


@_part
def _arms(pen, design, left, right, item, step):
    hand, limb = limbs(design)
    bright, joint = mix(limb, hand, 0.45), mix(limb, "#000000", 0.3)
    for shoulder, way, angle in ((4, -1, left), (18, 1, right)):
        last = 3.5 + (angle > 1)
        at = lambda far: (round((shoulder + way * far * sin(angle)) * 2) / 2, round((15 + far * cos(angle)) * 2) / 2)
        for n in range(round(last * 2)):
            x, y = at(n / 2)
            pen.box(x, y, x + 2, y + 2, limb)
        for n in range(round(last * 2)):  # light on its upper side, and a joint in the middle
            x, y = at(n / 2)
            pen.box(x, y, x + 0.5, y + 0.5, bright)
        x, y = at(last / 2)
        pen.box(x + 0.5, y + 0.5, x + 1.5, y + 1.5, joint)
        x, y = at(last)
        pen.round(x - 0.5, y - 0.5, x + 2.5, y + 2, hand, (0.5,))
        pen.box(x, y - 0.5, x + 1.5, y, mix(hand, "#ffffff", 0.4))
        thumb = x + 2.5 if way < 0 else x - 1
        pen.box(thumb, y + 0.5 * (angle < 1), thumb + 0.5, y + 1 + 0.5 * (angle < 1), hand)
        if design.mask == "claws" and not (item and way > 0):
            for finger in (0, 1, 2):
                for n in range(2, 6):
                    pen.box(x + finger * abs(cos(angle)) + way * n / 2 * sin(angle), y + finger * abs(sin(angle)) - 0.25 + n / 2 * cos(angle),
                            x + finger * abs(cos(angle)) + way * n / 2 * sin(angle) + 0.5, y + finger * abs(sin(angle)) + 0.25 + n / 2 * cos(angle), "#e3ebee")
        if item and way > 0 and angle > 0.7:
            _item(pen, design, item, x, y, step)
        elif design.mask == "titan" and way > 0:  # the glove with its stones
            for n, gem in enumerate(("#b48cff", "#ff5548", "#7fd4ff", "#5fdc7a")):
                pen.box(x - 0.5 + n * 0.75, y + 0.5, x + n * 0.75, y + 1, gem)


def _item(pen, design, item, x, y, step):
    """In its right hand, which is at x, y."""
    (hand, limb), glow = limbs(design), GLOWS[design.glow]
    if item == "flag":
        pen.box(x + 1, y - 8, x + 1.5, y + 2, "#d9c7a0")
        pen.box(x + 1, y - 8.5, x + 1.5, y - 8, GLOWS["amber"])
        for n in range(8):  # the cloth waves
            up = (0, 0.5, 0.5, 0, 0, -0.5, -0.5, 0)[(n + 2 * step) % 8] * (n > 1)
            pen.box(x + 1.5 + n / 2, y - 8 + up, x + 2 + n / 2, y - 4.5 + up, mix(glow, "#000000", 0.25 * (n % 4 > 1)))
        pen.round(x - 0.5, y - 0.5, x + 2.5, y + 2, hand, (0.5,))
    elif item == "thumb":
        pen.round(x - 0.5, y - 1, x + 3.5, y + 2.5, hand, (0.5,))
        pen.round(x - 0.5, y - 3.5, x + 1.5, y, hand, (0.5,))
        pen.box(x, y - 3.5, x + 1, y - 3, mix(hand, "#ffffff", 0.5))
        for n in range(3):
            pen.box(x + 1.5, y + n, x + 3.5, y + 0.5 + n, limb)  # the other fingers
    elif item == "lamp":
        pen.box(x + 0.5, y + 1.5, x + 1.5, y + 3, "#8a6a2c")
        pen.round(x - 0.5, y + 2.5, x + 2.5, y + 7, "#8a6a2c", (0.5,))
        pen.box(x, y + 3.5, x + 2, y + 6, GLOWS["amber"])
        pen.box(x + 0.5, y + 4, x + 1.5, y + 6, "#fff3c4")
        pen.box(x + 0.5, y + 3.5 + step % 2 / 2, x + 1, y + 5, "#ffffff")
        for dx, dy in ((-2, 3), (3.5, 3), (-2.5, 5), (4, 5)):
            pen.box(x + dx, y + dy, x + dx + 0.5, y + dy + 0.5, GLOWS["amber"])


PROPS = ("laptop", "keys", "book", "notebook", "popcorn", "pad", "watch", "watch popcorn", "watch pad")


@_part
def _prop(pen, design, prop, step):
    (hand, limb), glow, (light, main, dark) = limbs(design), GLOWS[design.glow], tones(design.body)

    def fist(x, y):
        pen.round(x, y, x + 3, y + 2, hand, (0.5,))
        pen.box(x + 0.5, y, x + 2, y + 0.5, mix(hand, "#ffffff", 0.4))
        pen.box(x + 1, y + 1.5, x + 1.5, y + 2, limb)

    if prop == "laptop":
        lid = "#2b363c"
        pen.round(6, 17, 18, 23, lid, (0.5,))  # its back, with ADA's arrow
        pen.box(6.5, 17, 17.5, 17.5, "#5a6871")
        pen.box(6, 17.5, 6.5, 22.5, "#46545c")
        pen.rows(10.5, 18, ("..aa..", ".aaaa.", "aaaaaa", "..aa..", "..aa..", "..aa.."), {"a": glow})
        pen.round(4, 22.5, 20, 24, light, (0,))
        pen.box(4, 23.5, 20, 24, dark)
        for n in range(11):
            pen.box(6.5 + n, 23, 7 + n, 23.5, main)
        for x, up in ((3, step in (0, 1)), (18, step in (2, 3))):  # one hand after the other
            pen.box(x + 0.5, 17, x + 2.5, 22 - up, limb)
            fist(x, 21 - up)
    elif prop == "keys":
        case, cap = "#2b363c", "#dfe7e3"
        pen.round(3.5, 19.5, 20.5, 24, case, (0.5,))
        pen.box(4, 19.5, 20, 20, "#5a6871")
        lit = ((0, 1), (1, 3), (2, 10), (1, 9))[step]
        for row, (y, inset) in enumerate(((20.5, 0), (21.5, 0.5), (22.5, 1))):
            for n in range(11 - row):
                x = 4.5 + inset + n * 1.4
                pen.box(x, y, x + 1, y + 0.5, glow if (row, n) == lit else cap)
        for x, up in ((4 + step / 4, step in (2, 3)), (16.5 - step % 2 / 2, step in (0, 1))):  # one hand after the other
            y = 18.5 - 1.5 * up
            pen.box(x + 0.5, 16, x + 2.5, y + 0.5, limb)
            fist(x, y)
    elif prop == "notebook":
        pen.round(4.5, 17, 11.5, 24, "#3f7fc4", (0.5,))
        pen.box(5, 18, 11, 23.5, "#f7f4e8")
        for n in range(5):
            pen.box(5.5 + n * 1.2, 16.5, 6 + n * 1.2, 18, "#74838c")  # its rings
        for n, long in enumerate((4.5, 3.5, 4.5, 2)):
            pen.box(5.5, 19 + n, 5.5 + long, 19.5 + n, "#7d92a8")
        pen.box(3.5, 16, 5.5, 20, limb)
        fist(2.5, 19.5)
        x, y = ((15.5, 19), (9, 18.5), (10.5, 19), (8.5, 19.5))[step]
        for n in range(8):  # a pencil that points at the page
            pen.box(x - 2 + n / 2, y + 3.5 - n / 2, x - 1.5 + n / 2, y + 4 - n / 2, "#3a2a1a" if n == 0 else "#f3d9a4" if n == 1 else GLOWS["amber"])
        for n in range(12):  # the arm, from its shoulder to the pencil
            a, b = 18.5 + (x + 1 - 18.5) * n / 11, 15.5 + (y + 0.5 - 15.5) * n / 11
            pen.box(round(a * 2) / 2, round(b * 2) / 2, round(a * 2) / 2 + 2, round(b * 2) / 2 + 1.5, limb)
        fist(x, y)
    elif prop == "popcorn":
        _bucket(pen, 6.5, 17, 7)
        pen.box(3.5, 16, 5.5, 20, limb)
        fist(4, 19.5)
        x, y = ((11.5, 15), (15, 13.5), (12.5, 11), (17.5, 18))[step]
        for n in range(12):
            a, b = 18.5 + (x + 1 - 18.5) * n / 11, 15.5 + (y + 0.5 - 15.5) * n / 11
            pen.box(round(a * 2) / 2, round(b * 2) / 2, round(a * 2) / 2 + 2, round(b * 2) / 2 + 1.5, limb)
        if step in (1, 2):
            pen.round(x - 1, y - 1, x + 1, y + 1, "#fff0b8", (0.5,))
        fist(x, y)
    elif prop == "pad":
        _gamepad(pen, glow, 6, 17.5 + step % 2 / 2, step)
        for x, up in ((3.5, step in (1, 2)), (17.5, step in (2, 3))):
            y = 18.5 + step % 2 / 2 - up / 2
            pen.box(x + 0.5, 16, x + 2.5, y + 1, limb)
            fist(x, y)
    elif prop.startswith("watch"):
        pen.box(3.5, 15.5, 5.5, 20, limb)  # the left arm, across its chest
        pen.round(4, 18, 16, 20.5, limb, (0.5,))
        pen.box(4.5, 18, 15, 18.5, mix(limb, hand, 0.45))
        fist(15, 18)
        pen.round(9, 14.5, 13, 23.5, "#8a4a2a", (0.5,))  # the strap
        pen.box(9.5, 14.5, 10, 23.5, "#b8683c")
        pen.round(7.5, 15.5, 14.5, 22.5, GLOWS["amber"], (1.5, 1, 0.5))
        pen.round(8, 16, 14, 22, "#ffffff", (1.5, 1, 0.5))
        for x, y in ((11, 16.5), (11, 21), (8.5, 19), (13, 19)):
            pen.box(x - 0.5, y - 0.5 * (x != 11), x, y + 0.5 * (x == 11), "#74838c")
        pen.box(10.5, 17, 11, 19.5, "#14161b")
        pen.box(10.5, 19, 12.5, 19.5, "#d6453a")
        if prop == "watch":  # it taps on it
            y = 17 - step % 2
            pen.box(18.5, 15.5, 20.5, y + 1.5, limb)
            pen.box(16.5, y, 20, y + 1.5, limb)
            fist(15, y - 0.5)
            pen.box(13.5, y, 15.5, y + 0.5, hand)
        else:
            pen.box(18.5, 16, 20.5, 20, limb)
            if prop.endswith("popcorn"):
                _bucket(pen, 17, 20, 5)
            else:
                _gamepad(pen, glow, 16, 20.5, 0, 0.6)
            fist(18.5, 19)
    else:
        cover = mix(glow, "#000000", 0.4)
        if step:  # a page goes over
            left, right = ((12.5, 17), (11.5, 13.5), (7, 11.5))[step - 1]
            pen.box(left, 14 - (step == 2), right, 16.5, WHITE)
            pen.box(left, 14 - (step == 2), right, 14.5 - (step == 2), "#c3cdc8")
        for x in (4.5, 12):
            pen.box(x, 16.5, x + 7.5, 23, cover)
            pen.box(x + 0.5, 16, x + 7, 17, WHITE)
            pen.box(x + 0.5, 17, x + 7, 17.5, "#c3cdc8")
        pen.box(11.5, 16.5, 12.5, 23, mix(glow, "#000000", 0.65))
        pen.box(5.5, 18, 10.5, 18.5, mix(cover, "#ffffff", 0.2))
        pen.box(13.5, 18.5, 18.5, 20, mix(glow, "#ffffff", 0.4))  # its title
        pen.box(14, 21, 18, 21.5, mix(cover, "#ffffff", 0.2))
        for x in (3, 18):
            pen.box(x + 0.5, 16, x + 2.5, 19, limb)
            fist(x, 18.5)


def _bucket(pen, x, y, wide):
    """Popcorn"""
    for n in range(round((24 - y) * 2)):
        inset = n * 0.5 // 3 * 0.5
        for m in range(round((wide - 2 * inset) * 2)):
            pen.box(x + inset + m / 2, y + n / 2, x + inset + m / 2 + 0.5, y + n / 2 + 0.5, "#d6453a" if m // 2 % 2 else "#ffffff")
    pen.box(x, y, x + wide, y + 0.5, "#8c1a21")
    for row in (1, 0):  # a heap
        for n in range(round(wide / 1.5) - row):
            a, b = x + (row + n) * 1.5 - 0.5 * row, y - 1 - row - (n % 2) * 0.5
            pen.round(a, b, a + 1.5, b + 1.5, "#fff0b8", (0.5,))
            pen.box(a + 0.5, b + 0.5, a + 1, b + 1, "#e8c25a")


def _gamepad(pen, glow, x, y, step, size=1):
    wide = 12 * size
    pen.round(x, y, x + wide, y + 4 * size, "#39454d", (1, 0.5))
    pen.box(x + 1, y, x + wide - 1, y + 0.5, "#74838c")
    for a in (x, x + wide - 3.5 * size):
        pen.round(a, y + 2 * size, a + 3.5 * size, y + 6 * size, "#39454d", (0.5,))
    if size < 1:
        pen.box(x + 1.5, y + 1, x + 2.5, y + 2, "#dfe7e3")
        pen.box(x + 5, y + 1, x + 6, y + 2, GLOWS["red"])
        return
    pen.box(x + 5, y + 1, x + 7, y + 1.5, glow)
    pen.box(x + 2, y + 2, x + 4.5, y + 2.5 + 0.5, "#dfe7e3")
    pen.box(x + 3, y + 1, x + 4, y + 4, "#dfe7e3")
    for n, (dx, dy, colour) in enumerate(((8.5, 1, "amber"), (9.5, 2, "red"), (7.5, 2, "ice"), (8.5, 3, "emerald"))):
        pen.box(x + dx, y + dy, x + dx + 1, y + dy + 1, "#ffffff" if n == step else GLOWS[colour])


@_part
def _wear(pen, design, name):
    """An accessory, over whatever else it wears on its head or beside it."""
    glow = GLOWS[design.glow]
    if name == "phones":
        _phones(pen, glow)
    elif name == "cap":  # a nightcap whose tip hangs down on the right
        cloth, fold = "#5b6fc0", "#3f4f94"
        for n, (a, b) in enumerate(((11, 15), (9, 17), (8, 18.5), (7, 20), (6.5, 21), (6, 21.5), (5.5, 21.5), (5, 21.5))):
            pen.box(a, -1.5 + n / 2, b, -1 + n / 2, cloth)
            pen.box(b - 1.5, -1.5 + n / 2, b, -1 + n / 2, fold)
        for x, y in ((9.5, 0), (13, 0.5), (11, 1.5), (16, 1)):  # stars
            pen.box(x, y, x + 0.5, y + 0.5, "#ffe9a8")
        pen.box(19.5, 1.5, 22, 5, fold)
        pen.round(20, 4.5, 23, 7, WHITE, (0.5,))
        pen.round(4, 2, 20, 4, WHITE, (0.5,))
        pen.box(5, 3.5, 19, 4, "#c3cdc8")
    elif name == "plug":
        pen.rows(-3, 3, ("..cc..cc..", "..cc..cc..", "..cc..cc..", "aaaaaaaaaa", "abbbbbbbba", "abbbbbbbba", ".abbbbbba.", "..aaaaaa..", "....aa....", "....aa....",
                         "....aa....", "....aaa...", ".....aaaaa"), {"a": "#39454d", "b": glow, "c": "#dfe7e3"})
    elif name == "low":
        pen.rows(-3.5, 3, ("...aaaaa...", ".aaaaaaaaa.", ".accccccca.", ".accccccca.", ".accccccca.", ".accccccca.", ".accccccca.", ".abbbbbbba.", ".abbbbbbba.", ".aaaaaaaaa."),
                 {"a": "#dfe7e3", "b": GLOWS["red"], "c": DARK})


def _phones(pen, glow):
    pen.round(4, 1.5, 20, 3, "#3a454d", (1, 0.5))
    pen.box(6, 1.5, 17, 2, "#74838c")
    for x in (3, 19):
        pen.box(x, 3, x + 2, 6, "#3a454d")
    for x in (1.5, 19):
        pen.round(x, 5.5, x + 3.5, 11.5, glow)
        pen.box(x + 0.5, 6.5, x + 1, 9.5, mix(glow, "#ffffff", 0.5))
        pen.box(x + 2.5, 6.5, x + 3, 11, mix(glow, "#000000", 0.35))


def _hat(pen, design):
    light, main, dark = tones(design.body)
    glow, amber = GLOWS[design.glow], GLOWS["amber"]
    bright, deep, hat = mix(glow, "#ffffff", 0.5), mix(glow, "#000000", 0.35), design.hat
    ear = dark if design.trim == "same" else tones(design.trim)[1]
    if hat == "arrow":  # it points up, as in the logo
        pen.box(11.5, 2, 12.5, 3, dark)
        pen.rows(9.5, 0, ("....ab....", "...aabb...", "..aaabbb..", ".aaaabbbb.", "...aabb..."), {"a": bright, "b": glow})
    elif hat == "antenna":
        pen.box(11.5, 1.5, 12.5, 3, dark)
        pen.round(11, 0, 13, 2, glow, (0.5,))
        pen.box(11.5, 0, 12, 0.5, WHITE)
    elif hat == "crown":
        pen.rows(7.5, 0, ("a.......a.......a", "aa.....aaa.....ab", "aaa...aaaaa...aab", "aaaa.aaaaaaa.aabb", "acaaaaaadaaaaacab", "bbbbbbbbbbbbbbbbb"),
                 {"a": amber, "b": "#c98a22", "c": "#7fd4ff", "d": "#ff6b5e"})
    elif hat == "ears":
        for x in (4, 15.5):
            pen.round(x, 0, x + 4.5, 5, ear, (1.5, 1, 0.5))
            pen.round(x + 1, 1, x + 3.5, 4, mix(ear, "#ffffff", 0.22), (0.5,))
    elif hat == "bunny":
        for x in (6.5, 14):
            pen.round(x, -2, x + 3.5, 5, main, (1, 0.5))
            pen.box(x, -1, x + 0.5, 4, light)
            pen.round(x + 1, -1, x + 2.5, 4, glow, (0.5,))
    elif hat == "horns":
        for x, rows in ((3.5, ("a.....", "aa....", "aab...", ".aabb.", ".aabbb", "..abbb")), (17.5, (".....a", "....aa", "...aab", ".aaabb", "aaabb.", "aaab.."))):
            pen.rows(x, 0, rows, {"a": "#fff0c8", "b": amber})
    elif hat == "sprout":
        pen.box(11.5, 0, 12.5, 3, "#2c7a45")
        pen.rows(7, -1, (".aaa............aa..", "aaaaab.......aaaaaa.", "abaaaabb...bbaaaabaa", ".bbaaab.bbb.baaabbb.", "...bbb..bb...bbb...."),
                 {"a": "#6fd488", "b": "#2f9c58"})
    elif hat == "halo":
        pen.rows(6.5, 0, ("...aaaaaaaaaaaaaaaa...", ".aab..............baa.", ".bbb..............bbb.", "...bbbbbbbbbbbbbbbb..."), {"a": "#ffe9a8", "b": amber})
    elif hat == "party":
        for n in range(8):
            y, inset = 2.5 - n / 2, n / 2
            pen.box(8 + inset, y, 16 - inset, y + 0.5, glow if n // 2 % 2 else deep)
            pen.box(8 + inset, y, 8.5 + inset, y + 0.5, bright)
        pen.round(11, -2, 13, -0.5, WHITE, (0.5,))
    elif hat == "cap":  # a graduation cap
        pen.box(7, 1.5, 17, 3, "#3a454d")
        pen.rows(3.5, 0, ("..........aaaaaaaaaaaa...........", ".....aaaaaaaaaaaaaaaaaaaaaa......", "..aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.", "....bbbbbbbbbbbbbbbbbbbbbbbbbb..."),
                 {"a": "#5a6871", "b": "#2b363c"})
        pen.box(19, 1.5, 19.5, 4, amber)
        pen.box(18.5, 4, 20, 5.5, "#e0a030")
    elif hat == "santa":
        pen.rows(6, -1, ("......aaaaaaaaaaa.....", "....aaaaaaaaaaaaaab...", "...aabaaaaaaaaaaabbb..", "..aabaaaaaaaaaaaabbbb.", ".aaaaaaaaaaaaaaabbbbbb"),
                 {"a": "#d6453a", "b": "#9c2a22"})
        pen.round(5, 1.5, 19, 3.5, WHITE, (0.5,))
        pen.box(6, 3, 18, 3.5, "#c3cdc8")
        pen.round(17, 0, 19.5, 2.5, WHITE, (0.5,))
    elif hat == "propeller":
        pen.round(7.5, 1.5, 16.5, 3.5, "#d6453a", (1, 0.5))
        pen.box(10.5, 1.5, 13.5, 3, "#3f7fc4")
        pen.box(11.5, 0.5, 12.5, 1.5, amber)
        pen.round(6, 0, 11.5, 1, glow, (0.5,))
        pen.round(12.5, 0, 18, 1, deep, (0.5,))


@_part
def _shell(pen, design):
    """The head without its face, and what it wears on it."""
    light, main, dark = tones(design.body)
    glow = GLOWS[design.glow]
    ear = mix(main, dark, 0.7) if design.trim == "same" else tones(design.trim)[1]
    for x, inner in ((2.5, 3), (19.5, 20)):
        pen.round(x, 6.5, x + 2, 10.5, ear, (0.5,))
        pen.box(inner, 7.5, inner + 1, 9.5, mix(ear, "#ffffff", 0.3))
    _hat(pen, design)
    headgear(pen, design.mask, False)
    pen.round(4, 3, 20, 14, main, (1.5, 1, 0.5))
    _pattern(pen, design)
    half, low = mix(light, main, 0.5), mix(dark, main, 0.5)
    pen.box(5.5, 3, 18.5, 3.5, light)  # light from the upper left
    pen.box(5, 3.5, 6, 4, light)
    pen.box(4, 4.5, 4.5, 12, light)
    pen.box(4.5, 4, 5, 5, light)
    pen.box(6, 3.5, 18, 4, half)
    pen.box(19.5, 4.5, 20, 12.5, dark)
    pen.box(19, 5, 19.5, 13, low)
    pen.box(5.5, 13.5, 18.5, 14, dark)
    pen.box(5, 13, 19, 13.5, low)
    headgear(pen, design.mask, True)
    if design.hat == "headphones":
        _phones(pen, glow)


SIGNS = {"sleep": ("aaaaa", "...a.", "..a..", ".a...", "aaaaa"), "hearts": (".aa.aa.", "abaaaaa", "aaaaaaa", ".aaaaa.", "..aaa..", "...a..."),
         "notes": ("..aaaa", "..a..a", "..a..a", "..a..a", "aaa.aa", "aa..aa"), "alert": ("aa", "aa", "aa", "aa", "..", "aa")}


@_part
def _signs(pen, design, fx, step):
    """What floats next to its head: up and away."""
    colour = {"hearts": "#ff7f9f", "alert": GLOWS["amber"]}.get(fx, GLOWS[design.glow])
    places = [(21, 1 - step)] if fx in ("sleep", "alert") else [(21, 3 - 2 * step), (-2, 2 - (step * 2 + 4) % 8)]
    for x, y in places:
        pen.rows(x, y, SIGNS[fx], {"a": colour, "b": WHITE})
    if fx == "sleep" and step > 1:
        pen.rows(24, -2 - step, ("aaaa", "..a.", ".a..", "aaaa"), {"a": colour})


# --- The face, in real pixels ---

QUIET = ("iron", "doom", "spider", "panther", "mercenary", "symbiote")  # no mouth to see until they use it


def _screen(box, soft, design):
    """A dark screen for a face, with a rim and a reflection."""
    soft(5.5, 4.5, 18.5, 13.5, mix(tones(design.body)[2], "#000000", 0.5), 1)
    soft(6, 5, 18, 13, DARK, 0.5)
    box(6.5, 12, 17.5, 12.5, mix(DARK, GLOWS[design.glow], 0.08))
    box(7, 5.25, 9.5, 5.6, "#33423b")
    box(10, 5.25, 10.6, 5.6, "#33423b")


def _face(image, design, figure, k):
    pen, glow, extra = ImageDraw.Draw(image), GLOWS[design.glow], design.extra
    # When the head turns, the face moves further than the head
    fx, fy = figure.head[0] * 0.7, max(-0.8, min(0.8, figure.head[1] * 0.5))
    pupil = PUPILS[design.glow]

    def box(x1, y1, x2, y2, colour):  # parts of a square are fine
        x1, y1, x2, y2 = (round(n * k) for n in (x1 + fx + LEFT, y1 + fy + TOP, x2 + fx + LEFT, y2 + fy + TOP))
        if x2 > x1 and y2 > y1:
            pen.rectangle((x1, y1, x2 - 1, y2 - 1), fill=colour)

    def soft(x1, y1, x2, y2, colour, corner=0.5):  # with small steps for corners
        if y2 - y1 <= 2 * corner or x2 - x1 <= 2 * corner:
            return box(x1, y1, x2, y2, colour)
        box(x1 + corner, y1, x2 - corner, y2, colour)
        box(x1, y1 + corner, x2, y2 - corner, colour)

    ink = MASK_INK.get(design.mask, glow)
    inside = pupil if ink == glow else mix(ink, "#000000", 0.5)
    if design.mask != "none":
        mask_face(box, soft, design.mask, figure)
    else:
        _screen(box, soft, design)

    if figure.mouth == "talk":
        wide, high = ((1, 0), (2, 1), (1.5, 1), (2, 0.5))[figure.step]
        soft(12 - wide, 11 - high / 4, 12 + wide, 11.8 + high, ink)
        if high >= 1:
            box(12 - wide / 2, 11.9, 12 + wide / 2, 11.5 + high, inside)
    elif figure.mouth == "open":
        soft(10.8, 10.4, 13.2, 12.6, ink)
        soft(11.3, 10.9, 12.7, 12.2, inside, 0.25)
    elif figure.mouth == "yawn":
        soft(10.2, 9.9, 13.8, 13.2, ink, 0.8)
        soft(10.8, 10.5, 13.2, 12.8, inside, 0.6)
    elif figure.mouth in ("smile", "sad"):
        up = 0.5 if figure.mouth == "smile" else -0.5
        for x, y in ((9, -1.5), (9.5, -0.6), (14, -0.6), (14.5, -1.5)):
            box(x, 11.3 + y * up, x + 0.6, 12 + y * up, ink)
        box(10, 11.3 + 0.1 * up, 14.05, 12 + 0.1 * up, ink)
    elif figure.mouth == "flat":
        box(10, 11.2, 14.5, 11.9, ink)
    elif figure.eyes != "shut" and design.mask not in QUIET:
        soft(11, 11, 13, 12, ink, 0.25)
    if figure.fx == "hearts":  # it blushes
        for x in (6.4, 15.4):
            soft(x, 10.2, x + 2.2, 11.2, "#c25a73", 0.3)

    one = design.eyes == "single" and design.mask == "none"
    if figure.glows and figure.lid < 0.85:  # light around the eyes
        for x in (10,) if one else (7, 13):
            soft(x - 0.7 - one, 5.2 - one * 0.5, x + 4.7 + one, 10.8 + one * 0.5, mix(glow, DARK, 0.3), 1)
    _eyes(box, soft, design, figure, ink)
    if figure.worry > 0.1:
        _worries(box, design, figure.worry, one)
    for up in [0] * (extra == "glasses") or [up for name, up in figure.worn if name == "glasses"]:
        _glasses(box, one, -up, "#e2bd62" if design.mask in (*DARK_FACES, "spider") else "#2b2018")


DARK_FACES = ("none", "panther", "symbiote", "mercenary")


def _worries(box, design, worry, one):
    """Brows that go up in the middle, and then sweat."""
    ink = "#f2f6f4" if design.mask in DARK_FACES else "#2a1c14"
    for x, inner in ((8.6, 1), (11.4, 0)) if one else ((7, 1), (13, 0)):
        for n in range(8):
            rise = (n if inner else 7 - n) / 7 * 1.6 * worry
            box(x + n / 2, 5.5 - rise, x + n / 2 + 0.5, 6.1 - rise, ink)
    for x, y, least in ((17.6, 4.4, 0.35), (5.4, 6, 0.7)):
        if worry > least:
            box(x + 0.4, y, x + 0.9, y + 0.6, "#8fd8ff")
            box(x, y + 0.6, x + 1.3, y + 1.9, "#8fd8ff")
            box(x + 0.2, y + 0.9, x + 0.6, y + 1.5, "#ffffff")


def _glasses(box, one, y, frame):
    for x in (10,) if one else (7, 13):
        a, c = (x - 1.2, x + 5.2) if one else (x - 0.7, x + 4.7)
        for left, top, right, low in ((a + 0.5, 5.1, c - 0.5, 5.7), (a + 0.5, 10.3, c - 0.5, 10.9), (a, 5.6, a + 0.6, 10.4), (c - 0.6, 5.6, c, 10.4)):
            box(left, top + y, right, low + y, frame)
    if not one:
        box(11.6, 7.2 + y, 12.4, 7.8 + y, frame)


def _eyes(box, soft, design, figure, ink):
    glow, (aside, up), lid = GLOWS[design.glow], figure.look, figure.lid
    pupil, bright, white = PUPILS[design.glow], mix(glow, "#ffffff", 0.5), mix(glow, "#ffffff", 0.7) if figure.glows else WHITE
    shut = figure.eyes == "shut" or lid > 0.85
    if design.mask != "none" and mask_eyes(box, soft, design.mask, figure, glow, shut):
        return
    if design.eyes == "visor" and not figure.eyes:
        top, bottom = 6.3 + 1.4 * lid, 9.7 - 1.4 * lid
        soft(6.7, top, 17.3, bottom, pupil)
        soft(9.7 + aside * 2.8, top, 14.3 + aside * 2.8, bottom, glow)
        if lid < 0.5:
            box(10.6 + aside * 2.8, top + 0.5, 12 + aside * 2.8, top + 1.1, bright)
        return
    one = design.eyes == "single"
    for x in (10,) if one else (7, 13):
        if figure.eyes == "happy":  # two arcs
            for a, b in ((0, 8), (0.4, 7.2), (1, 6.6), (2.2, 6.6), (2.8, 7.2), (3.2, 8)):
                box(x + a, b, x + a + 0.9, b + 1, ink)
        elif figure.eyes == "dizzy":
            for n in range(7):
                box(x + n / 2, 6 + n / 2, x + n / 2 + 0.8, 6.8 + n / 2, ink)
                box(x + 3 - n / 2, 6 + n / 2, x + 3.8 - n / 2, 6.8 + n / 2, ink)
        elif shut:
            box(x + 0.4, 8.3, x + 3.6, 9, ink)
            box(x, 7.9, x + 0.6, 8.6, ink)
            box(x + 3.4, 7.9, x + 4, 8.6, ink)
        elif design.eyes in ("glow", "dots"):  # these have no pupils, so they move as a whole
            inset = 0.4 if design.eyes == "glow" else 1
            left, right, top, bottom = x + inset + aside, x + 4 - inset + aside, 5.6 + inset + 3 * lid, 10.4 - inset - lid
            top, bottom = max(5.2, top + up * 0.7), min(11, bottom + up * 0.7)
            soft(left, top, right, bottom, glow)
            if lid < 0.4:
                box(left + 0.5, top + 0.4, left + 1.1, top + 1, WHITE)
        else:
            left, right, top, bottom = x - one, x + 4 + one, 6 - one * 0.5 + 3 * lid, 10 + one * 0.5 - lid  # the upper lid does most
            middle, far, curved = (left + right) / 2, 1 + one * 0.8, design.eyes == "round" or one
            corner = 1 if curved and lid < 0.4 else 0.25
            soft(left, top, right, bottom, white, corner)
            if corner == 1:
                soft(left + 0.4, top + 0.4, right - 0.4, bottom - 0.4, white, 0.2)
            box(left + corner, top, right - corner, top + 0.4, "#b9c7c0")  # the shadow of the lid
            a, b, c, d = middle - 1.1 + aside * far, max(top, 6.9 + up), middle + 1.1 + aside * far, min(bottom, 9.1 + up)
            soft(a, b, c, d, pupil, 0.3)
            if d - b > 1.4:
                box(a + 0.7, b + 0.7, c - 0.4, d - 0.4, mix(pupil, "#000000", 0.6))
                box(a + 0.3, b + 0.3, a + 0.95, b + 0.95, "#ffffff")  # a glint


def draw(design, battery, figure=Figure(), k=4):
    """One picture, k pixels per square, which may be 5.5. What isn't robot is see-through."""
    down, step = round(figure.down * k), figure.step
    image = Image.new("RGBA", (round(WIDE * k), round(HIGH * k)))
    put = lambda part, y=0: image.paste(part, (0, y), part)
    edge = mix(tones(design.body)[2], "#000000", 0.6)
    if design.extra == "cape" or design.mask in ("mercenary", "sorcerer"):
        put(_cape(k, edge, design), down)
    legs = _legs(k, edge, design, figure.legs, step if figure.legs in ("walk", "dangle") else 0)
    if figure.legs != "sit":
        put(legs)
    # The neck: rings that show when the head goes up
    x, y = round(figure.head[0] * 0.8 * k), down + round((figure.head[1] - figure.neck) * k)
    pen, (light, main, dark) = ImageDraw.Draw(image), tones(design.body)
    for n in range(16):
        top, high = round((TOP + 14.5 - n / 2) * k) + down, round(k / 2)
        if top >= y + (TOP + 10) * k:
            aside = round((LEFT + 10) * k) + round(x * n / 16)
            wide = round((4 if n % 2 else 3) * k)
            aside += (round(4 * k) - wide) // 2
            pen.rectangle((aside - high, top, aside + wide + high - 1, top + high), fill=edge)
            pen.rectangle((aside, top, aside + wide - 1, top + high), fill=main if n % 2 else dark)
            pen.rectangle((aside, top, aside + int(k // 2), top + high), fill=light if n % 2 else main)
    put(_torso(k, edge, design, battery, figure.full), down)
    if figure.legs == "sit":  # in front of it
        put(legs)
    worn = dict(figure.worn)
    head = _shell(k, edge, design._replace(hat="none") if worn.get("cap", 9) < 2 else design).copy()
    _face(head, design, figure, k)
    for name in ("cap", "phones"):
        if name in worn:
            layer = _wear(k, edge, design, name)
            head.paste(layer, (0, -round(worn[name] * k)), layer)
    lean, middle, low = figure.tilt, (LEFT + 12) * k, (TOP + 13) * k  # it leans around its neck
    if lean or x or y:
        head = head.transform(head.size, Image.AFFINE, (1, lean, -x - lean * (low + y), -lean, 1, -y + lean * (middle + x)), Image.NEAREST)
    put(head)
    if figure.prop:
        put(_prop(k, edge, design, figure.prop, step), round(figure.drop * k))
    else:
        put(_arms(k, edge, design, *(round(angle * 5) / 5 for angle in figure.arms), figure.item, step if figure.item in ("flag", "lamp") else 0), down)
    for name in ("plug", "low"):
        if name in worn:
            put(_wear(k, edge, design, name), round((figure.down - worn[name]) * k))
    if figure.fx:
        put(_signs(k, None, design, figure.fx, step), down)
    return image
