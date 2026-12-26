"""The robot's pictures, drawn in code. No Tk and no files, so the Bot page can show the same robot.

Each part is drawn on a grid and made bigger with hard edges. Then the parts are put together in real pixels, so the
head and the eyes glide and don't jump from square to square.
"""
from functools import lru_cache
from math import cos, sin
from typing import NamedTuple

from PIL import Image, ImageDraw

from .logo import DARK, MAIN

GRID = 24                  # the robot's own squares each way, 4 pixels each at 100% scaling: 96 in all
LEFT, TOP = 4, 10          # empty squares around it, for ears, raised arms and the long neck
WIDE, HIGH = GRID + 2 * LEFT, GRID + TOP
HEAD_ROWS = TOP + 16       # what shows when it only peeks over the edge
SIT = 2                    # so many squares lower than when it stands
STEPS = 4                  # pictures in each movement of hands, legs and mouth
WHITE = "#eff4f1"

# (light, middle, shade). The others are worked out from one colour, as is a colour of my own.
BODIES = {"steel": ("#dfe7e3", "#a9b8b0", "#5b6b64"), "emerald": ("#8fe3b4", "#2f9c65", "#0f5535"),
          "midnight": ("#93a8c4", "#4b607e", "#26354b"), "gold": ("#fbe6a2", "#d3a53a", "#7d5b17"),
          "crimson": ("#f3aaa0", "#b8483c", "#662019"), "violet": ("#d3c0f5", "#8468bd", "#45326e"),
          "arctic": ("#ffffff", "#dfe8ec", "#93a5ae"), "coal": ("#6b7680", "#343b42", "#191d21"),
          "ocean": "#2f86b8", "rose": "#e58aa8", "lime": "#8cc63f", "copper": "#c8743a", "banana": "#f2cf3b", "mint": "#8fd8c0"}
GLOWS = {"emerald": MAIN, "ice": "#7fd4ff", "amber": "#ffc14d", "pink": "#ff8fc0", "red": "#ff6b5e", "white": "#f2f6f4"}
PUPILS = {"emerald": "#168350", "ice": "#1c6fa8", "amber": "#a35f00", "pink": "#b93877", "red": "#a32a1f", "white": "#3c4a52"}
PATTERNS = {"plain": lambda x, y: False, "stripes": lambda x, y: y % 4 < 2, "zebra": lambda x, y: (x + y) % 5 < 2,
            "checks": lambda x, y: (x // 2 + y // 2) % 2 == 0, "spots": lambda x, y: (x * 7 + y * 5) % 11 < 2,
            "halves": lambda x, y: x >= 12, "camo": lambda x, y: (x // 3 * 5 + y // 2 * 3) % 7 < 3,
            "circuit": lambda x, y: y in (4, 16, 19) and x % 5 != 2 or x in (5, 16) and y % 3 != 1}
EYES = ("square", "round", "glow", "dots", "single", "visor")
# Rows above the head, so that my task stands above them
HATS = {"arrow": 3, "antenna": 3, "crown": 3, "headphones": 1, "ears": 3, "bunny": 5, "horns": 3, "sprout": 4, "halo": 3,
        "party": 5, "cap": 3, "santa": 4, "propeller": 3, "none": 0}
EXTRAS = ("none", "glasses", "scarf", "bowtie", "cape")
SIZES = {"small": 0.75, "normal": 1, "large": 1.5}


class Design(NamedTuple):
    body: str = "steel"
    trim: str = "same"      # arms, legs and the pattern
    pattern: str = "plain"
    glow: str = "emerald"
    eyes: str = "square"
    hat: str = "arrow"
    extra: str = "none"


SKINS = {
    "Classic": Design(),
    "Scholar": Design("steel", "ocean", "plain", "ice", "round", "cap", "glasses"),
    "Bee": Design("banana", "coal", "stripes", "amber", "round", "antenna"),
    "Panda": Design("arctic", "coal", "plain", "white", "round", "ears"),
    "Ninja": Design("coal", "crimson", "plain", "red", "glow", "none", "scarf"),
    "Royal": Design("gold", "crimson", "plain", "amber", "square", "crown", "cape"),
    "Space": Design("arctic", "ocean", "circuit", "ice", "visor", "antenna"),
    "Frog": Design("lime", "emerald", "spots", "emerald", "round", "none", "bowtie"),
    "Bunny": Design("rose", "arctic", "plain", "pink", "round", "bunny", "bowtie"),
    "Dragon": Design("emerald", "gold", "camo", "amber", "square", "horns", "cape"),
    "Winter": Design("crimson", "arctic", "plain", "white", "square", "santa", "scarf"),
    "Circuit": Design("coal", "emerald", "circuit", "emerald", "visor", "none"),
    "Garden": Design("mint", "copper", "plain", "pink", "dots", "sprout"),
    "Party": Design("violet", "banana", "spots", "pink", "round", "party", "bowtie"),
    "Cyclops": Design("copper", "midnight", "halves", "ice", "single", "propeller"),
    "Angel": Design("arctic", "gold", "plain", "amber", "dots", "halo", "cape"),
}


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
    mouth: str = "dot"        # dot, flat, smile, sad, talk, open
    prop: str = ""            # laptop or book
    fx: str = ""              # sleep, hearts, notes or alert
    step: int = 0


def mix(colour, other, part):
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * part) for a, b in zip(bytes.fromhex(colour[1:]), bytes.fromhex(other[1:])))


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

def _part(paint):
    """paint(box, *choices) draws on the grid. The part is kept, because most pictures use the same ones again."""
    @lru_cache(maxsize=96)
    def made(k, *choices):
        small = Image.new("RGBA", (WIDE, HIGH))
        pen = ImageDraw.Draw(small)

        def box(x1, y1, x2, y2, colour):
            pen.rectangle((x1 + LEFT, y1 + TOP, x2 + LEFT, y2 + TOP), fill=colour)
        paint(box, small, *choices)
        return small.resize((WIDE * k, HIGH * k), Image.NEAREST)
    return made


def _decorate(small, design):
    """The pattern goes on every square of the main colour."""
    pattern, plain = PATTERNS[design.pattern], (*bytes.fromhex(tones(design.body)[1][1:]), 255)
    second = tones(design.body)[2] if design.trim == "same" else tones(design.trim)[1]
    second = (*bytes.fromhex(second[1:]), 255)
    for x in range(WIDE):
        for y in range(HIGH):
            if small.getpixel((x, y)) == plain and pattern(x - LEFT, y - TOP):
                small.putpixel((x, y), second)


@_part
def _cape(box, _, design):
    glow = GLOWS[design.glow]
    box(4, 14, 19, 17, mix(glow, "#000000", 0.35))
    box(3, 18, 20, 21, mix(glow, "#000000", 0.5))


@_part
def _torso(box, small, design, battery):
    light, steel, shade = tones(design.body)
    glow = GLOWS[design.glow]
    box(6, 14, 17, 20, steel)
    _decorate(small, design)
    box(6, 14, 17, 14, shade)
    box(17, 15, 17, 20, shade)
    box(8, 15, 14, 20, DARK)  # a battery that drains from the right
    box(15, 17, 15, 18, DARK)
    for cell in range(battery):
        x, y = 9 + cell // 4, 19 - cell % 4
        box(x, y, x, y, glow)
    if design.extra in ("scarf", "cape"):
        dark = mix(glow, "#000000", 0.4)
        box(6, 14, 17, 14, glow)
        if design.extra == "scarf":
            box(5, 14, 18, 14, glow)
            box(16, 15, 17, 18, dark)
            box(16, 19, 16, 19, dark)
    elif design.extra == "bowtie":
        for x in (8, 13):
            box(x, 14, x + 2, 15, glow)
        box(11, 14, 12, 14, WHITE)


@_part
def _legs(box, _, design, legs, step):
    hand, limb = limbs(design)
    if legs == "sit":  # they point forward
        for x in (5, 14):
            box(x, 22, x + 4, 23, limb)
            box(x + 1, 22, x + 3, 22, hand)
        return
    lift = (step in (0, 1), step in (2, 3)) if legs in ("walk", "dangle") else (False, False)
    for x, up in zip((7, 13), lift):
        box(x, 20, x + 3, 22 - up, limb)
        box(x, 23 - up, x + 3, 23 - up, hand)


@_part
def _arms(box, _, design, left, right):
    hand, limb = limbs(design)
    for shoulder, way, angle in ((4, -1, left), (18, 1, right)):
        last = 3 + (angle > 1)
        for n in range(last + 1):
            x, y = round(shoulder + way * n * sin(angle)), round(15 + n * cos(angle))
            box(x, y, x + 1, y + (n < 3), limb if n < last else hand)


@_part
def _prop(box, _, design, prop, step):
    (hand, limb), glow, light = limbs(design), GLOWS[design.glow], tones(design.body)[0]
    if prop == "laptop":
        box(6, 18, 17, 22, tones(design.body)[2])  # its back
        box(7, 18, 16, 21, DARK)
        box(11, 19, 12, 19, glow)
        box(10, 20, 13, 20, glow)
        box(4, 23, 19, 23, light)
        for x, up in ((3, step in (0, 1)), (18, step in (2, 3))):  # one hand after the other
            box(x + (x < 12), 17, x + (x < 12), 21 - up, limb)
            box(x, 21 - up, x + 2, 22 - up, hand)
    else:
        for x in (5, 12):
            box(x, 17, x + 6, 22, mix(glow, "#000000", 0.35))
            box(x, 17, x + 6, 17, WHITE)
        box(11, 17, 12, 22, mix(glow, "#000000", 0.6))
        box(14, 19, 16, 20, glow)
        for x in (3, 18):
            box(x + (x < 12), 17, x + (x < 12), 19, limb)
            box(x, 19, x + 2, 20, hand)


@_part
def _shell(box, small, design):
    """The head without its face, and what it wears on it."""
    light, steel, shade = tones(design.body)
    hand, limb = limbs(design)
    glow, hat = GLOWS[design.glow], design.hat
    ear = shade if design.trim == "same" else tones(design.trim)[1]
    if hat == "arrow":  # it points up, as in the logo
        box(11, 0, 12, 0, glow)
        box(10, 1, 13, 1, glow)
        box(11, 2, 12, 2, shade)
    elif hat == "antenna":
        box(11, 0, 12, 1, glow)
        box(11, 2, 11, 2, shade)
    elif hat == "crown":
        for x in (8, 11, 14):
            box(x, 0, x + 1, 1, GLOWS["amber"])
        box(8, 2, 15, 2, "#d9962b")
    elif hat == "ears":
        for x in (4, 16):
            box(x, 1, x + 3, 4, ear)
            box(x + 1, 0, x + 2, 0, ear)
    elif hat == "bunny":
        for x in (7, 14):
            box(x, -2, x + 2, 3, steel)
            box(x + 1, -1, x + 1, 2, glow)
    elif hat == "horns":
        for x, tip in ((5, 4), (17, 19)):
            box(x, 1, x + 1, 3, GLOWS["amber"])
            box(tip, 0, tip, 1, "#fff0c8")
    elif hat == "sprout":
        box(11, 0, 12, 2, "#2c7a45")
        box(8, -1, 10, 0, "#5fc77a")
        box(13, -1, 15, 0, "#5fc77a")
    elif hat == "halo":
        box(8, 0, 15, 0, GLOWS["amber"])
        box(7, 1, 7, 1, GLOWS["amber"])
        box(16, 1, 16, 1, GLOWS["amber"])
    elif hat == "party":
        for n, y in enumerate((2, 1, 0, -1)):
            box(8 + n, y, 15 - n, y, glow if n % 2 else PUPILS[design.glow])
        box(11, -2, 12, -2, WHITE)
    elif hat == "cap":  # a graduation cap
        box(7, 2, 16, 2, "#3a454d")
        box(3, 1, 20, 1, "#5a6871")
        box(8, 0, 15, 0, "#5a6871")
        box(20, 2, 20, 4, GLOWS["amber"])
    elif hat == "santa":
        for n, y in enumerate((1, 0, -1)):
            box(7 + n, y, 16 - n + (n > 0), y, "#c8372d")
        box(5, 2, 18, 2, WHITE)
        box(17, 0, 18, 1, WHITE)
    elif hat == "propeller":
        box(8, 2, 15, 2, "#c8372d")
        box(11, 1, 12, 1, shade)
        box(6, 0, 17, 0, glow)
    box(4, 4, 19, 12, steel)  # a square without its corners
    _decorate(small, design)
    box(5, 3, 18, 3, light)
    box(4, 4, 4, 12, light)
    box(5, 13, 18, 13, shade)
    box(19, 4, 19, 12, shade)
    box(3, 7, 3, 9, ear)
    box(20, 7, 20, 9, ear)
    if hat == "headphones":
        box(5, 2, 18, 2, "#3a454d")
        box(3, 3, 4, 5, "#3a454d")
        box(19, 3, 20, 5, "#3a454d")
        box(2, 6, 4, 10, glow)
        box(19, 6, 21, 10, glow)


SIGNS = {"sleep": ("###", ".#.", "###"), "hearts": ("#.#", "###", ".#."), "notes": (".##", ".#.", "##."), "alert": (".#.", ".#.", "...", ".#.")}


@_part
def _signs(box, _, design, fx, step):
    """What floats next to its head: up and away."""
    colour = {"hearts": "#ff7f9f", "alert": GLOWS["amber"]}.get(fx, GLOWS[design.glow])
    places = [(21, 1 - step)] if fx in ("sleep", "alert") else [(21, 3 - 2 * step), (-1, 2 - (step * 2 + 4) % 8)]
    for x, y in places:
        for dy, row in enumerate(SIGNS[fx]):
            for dx, mark in enumerate(row):
                if mark == "#":
                    box(x + dx, y + dy, x + dx, y + dy, colour)


# --- The face, in real pixels ---

def _face(image, design, figure, k):
    pen, glow, extra = ImageDraw.Draw(image), GLOWS[design.glow], design.extra
    # When the head turns, the face moves further than the head
    fx, fy = figure.head[0] * 0.7, max(-0.8, min(0.8, figure.head[1] * 0.5))

    def box(x1, y1, x2, y2, colour):  # parts of a square are fine
        x1, y1, x2, y2 = (round(n * k) for n in (x1 + fx + LEFT, y1 + fy + TOP, x2 + fx + LEFT, y2 + fy + TOP))
        if x2 > x1 and y2 > y1:
            pen.rectangle((x1, y1, x2 - 1, y2 - 1), fill=colour)

    box(6, 5, 18, 13, DARK)
    if figure.mouth == "talk":
        wide, high = ((1, 0), (2, 1), (1, 1), (2, 0))[figure.step]
        box(12 - wide, 11, 12 + wide, 12 + high, glow)
    elif figure.mouth == "open":
        box(11, 10.5, 13, 12.5, glow)
    elif figure.mouth in ("smile", "sad"):
        ends = 10 if figure.mouth == "smile" else 12
        box(9, ends, 10, ends + 1, glow)
        box(14, ends, 15, ends + 1, glow)
        box(10, 11, 14, 12, glow)
    elif figure.mouth == "flat":
        box(10, 11, 15, 12, glow)
    elif figure.eyes != "shut":
        box(11, 11, 13, 12, glow)
    if figure.fx == "hearts":  # it blushes
        box(6.5, 10, 8.5, 11, "#c25a73")
        box(15.5, 10, 17.5, 11, "#c25a73")

    (aside, up), lid = figure.look, figure.lid
    shut = figure.eyes == "shut" or lid > 0.85
    if design.eyes == "visor" and not figure.eyes:
        top, bottom = 6.5 + 1.2 * lid, 9.5 - 1.2 * lid
        box(7, top, 17, bottom, PUPILS[design.glow])
        box(10 + aside * 2.8, top, 14 + aside * 2.8, bottom, glow)
        return
    one = design.eyes == "single"
    for x in (10,) if one else (7, 13):
        if figure.eyes == "happy":  # ^ ^
            box(x, 7, x + 1, 9, glow)
            box(x + 1, 6, x + 3, 7, glow)
            box(x + 3, 7, x + 4, 9, glow)
        elif figure.eyes == "dizzy":  # x x
            for n in range(4):
                box(x + n, 6 + n, x + n + 1, 7 + n, glow)
                box(x + 3 - n, 6 + n, x + 4 - n, 7 + n, glow)
        elif shut:
            box(x, 8, x + 4, 9, glow)
        elif design.eyes in ("glow", "dots"):  # these have no pupils, so they move as a whole
            inset = 0.5 if design.eyes == "glow" else 1
            top, bottom = 5.5 + inset + 3 * lid, 10.5 - inset - lid
            box(x + inset + aside, max(5, top + up * 0.7), x + 4 - inset + aside, min(11, bottom + up * 0.7), glow)
        else:
            left, right, top, bottom = x - one, x + 4 + one, 6 - one * 0.5 + 3 * lid, 10 + one * 0.5 - lid  # the upper lid does most
            middle, far = (left + right) / 2, 1 + one * 0.8
            box(left, top, right, bottom, WHITE)
            box(middle - 1 + aside * far, max(top, 7 + up), middle + 1 + aside * far, min(bottom, 9 + up), PUPILS[design.glow])
            if design.eyes == "round" or one:
                for a, b in ((left, top), (right - 1, top), (left, bottom - 1), (right - 1, bottom - 1)):
                    if lid < 0.4:
                        box(a, b, a + 1, b + 1, DARK)
        if extra == "glasses":
            for a, b, c, d in ((x - 0.7, 5.3, x + 4.7, 6), (x - 0.7, 10, x + 4.7, 10.7), (x - 0.7, 5.3, x, 10.7), (x + 4, 5.3, x + 4.7, 10.7)):
                box(a, b, c, d, "#d9b45a")
    if extra == "glasses" and not one:
        box(11.5, 7.5, 12.5, 8.2, "#d9b45a")


def draw(design, battery, figure=Figure(), k=4):
    """One picture, k pixels per square. What isn't robot is see-through."""
    down, step = round(figure.down * k), figure.step
    image = Image.new("RGBA", (WIDE * k, HIGH * k))
    put = lambda part, y=0: image.paste(part, (0, y), part)
    if design.extra == "cape":
        put(_cape(k, design), down)
    put(_legs(k, design, figure.legs, step if figure.legs in ("walk", "dangle") else 0))
    # The neck: rings that show when the head goes up
    x, y = round(figure.head[0] * 0.8 * k), down + round((figure.head[1] - figure.neck) * k)
    pen, rings = ImageDraw.Draw(image), tones(design.body)
    for n in range(8):
        top = (TOP + 14 - n) * k + down
        if top >= y + (TOP + 10) * k:
            aside = (LEFT + 10) * k + round(x * n / 8)
            pen.rectangle((aside, top, aside + 4 * k - 1, top + k - 1), fill=rings[1 + n % 2])
    put(_torso(k, design, battery), down)
    head = _shell(k, design).copy()
    _face(head, design, figure, k)
    lean, middle, low = figure.tilt, (LEFT + 12) * k, (TOP + 13) * k  # it leans around its neck
    if lean or x or y:
        head = head.transform(head.size, Image.AFFINE, (1, lean, -x - lean * (low + y), -lean, 1, -y + lean * (middle + x)), Image.NEAREST)
    put(head)
    if figure.prop:
        put(_prop(k, design, figure.prop, step))
    else:
        put(_arms(k, design, *(round(angle * 5) / 5 for angle in figure.arms)), down)
    if figure.fx:
        put(_signs(k, design, figure.fx, step), down)
    return image
