"""The robot's pictures, drawn in code. No Tk and no files, so the Bot page can show the same robot.

The body is drawn on a grid and made bigger with hard edges. The eyes are drawn afterwards in real pixels, so they glide.
"""
from functools import lru_cache
from typing import NamedTuple

from PIL import Image, ImageDraw

from .pet import HAPPY, IDLE, LOCKED, PEEK, SLEEPING, SUSPICIOUS, TALKING, WORKING
from .logo import CLEAR, DARK, MAIN

GRID = 24        # squares, 4 pixels each at 100% scaling: 96 in all
HEAD_ROWS = 16   # what shows when it only peeks over the edge
STEPS = 4        # pictures in each movement

# (light, middle, shade)
BODIES = {"steel": ("#dfe7e3", "#a9b8b0", "#5b6b64"), "emerald": ("#8fe3b4", "#2f9c65", "#0f5535"),
          "midnight": ("#93a8c4", "#4b607e", "#26354b"), "gold": ("#fbe6a2", "#d3a53a", "#7d5b17"),
          "crimson": ("#f3aaa0", "#b8483c", "#662019"), "violet": ("#d3c0f5", "#8468bd", "#45326e")}
GLOWS = {"emerald": MAIN, "ice": "#7fd4ff", "amber": "#ffc14d", "pink": "#ff8fc0"}
EYES = ("square", "round", "glow")
HATS = ("arrow", "antenna", "crown", "headphones", "none")
SIZES = {"small": 0.75, "normal": 1, "large": 1.5}
WHITE = "#eff4f1"


class Design(NamedTuple):
    body: str = "steel"
    glow: str = "emerald"
    eyes: str = "square"
    hat: str = "arrow"


@lru_cache(maxsize=256)
def _body(design, battery, pose, step, k):
    """Everything but the eyes."""
    light, steel, shade = BODIES[design.body]
    glow = GLOWS[design.glow]
    image = Image.new("RGB", (GRID, GRID), CLEAR)
    pen = ImageDraw.Draw(image)
    stands = pose in (LOCKED, HAPPY)
    down = 0 if stands else 2
    if pose == WORKING:
        down += step % 2  # it nods while it types

    def box(x1, y1, x2, y2, colour):
        pen.rectangle((x1, y1 + down, x2, y2 + down), fill=colour)

    if design.hat == "arrow":  # it points up, as in the logo
        box(11, 0, 12, 0, glow)
        box(10, 1, 13, 1, glow)
        box(11, 2, 12, 2, shade)
    elif design.hat == "antenna":
        box(11, 0, 12, 1, glow)
        box(11, 2, 11, 2, shade)
    elif design.hat == "crown":
        for x in (8, 11, 14):
            box(x, 1, x + 1, 1, GLOWS["amber"])
        box(8, 2, 15, 2, GLOWS["amber"])
    # The head: a square without its corners, and a dark screen for a face
    box(4, 4, 19, 12, steel)
    box(5, 3, 18, 3, light)
    box(4, 4, 4, 12, light)
    box(5, 13, 18, 13, shade)
    box(19, 4, 19, 12, shade)
    box(3, 7, 3, 9, shade)
    box(20, 7, 20, 9, shade)
    if design.hat == "headphones":
        box(5, 2, 18, 2, DARK)
        box(3, 3, 4, 5, DARK)
        box(19, 3, 20, 5, DARK)
        box(2, 6, 4, 10, glow)
        box(19, 6, 21, 10, glow)
    box(6, 5, 17, 12, DARK)
    # The mouth
    if pose == TALKING:
        wide, high = ((1, 0), (2, 1), (1, 1), (2, 0))[step]
        box(12 - wide, 11, 11 + wide, 11 + high, glow)
    elif pose == HAPPY:
        box(9, 10, 9, 10, glow)
        box(14, 10, 14, 10, glow)
        box(10, 11, 13, 11, glow)
    elif pose == LOCKED:
        box(10, 11, 13, 11, glow)
        box(9, 12, 9, 12, glow)
        box(14, 12, 14, 12, glow)
    elif pose == SUSPICIOUS:
        box(10, 11, 14, 11, glow)
    elif pose != SLEEPING:
        box(11, 11, 12, 11, glow)

    # The body, with a battery on its chest that drains from the right
    box(6, 14, 17, 20, steel)
    box(6, 14, 17, 14, shade)
    box(17, 15, 17, 20, shade)
    box(8, 15, 14, 20, DARK)
    box(15, 17, 15, 18, DARK)
    for cell in range(battery):
        x, y = 9 + cell // 4, 19 - cell % 4
        box(x, y, x, y, glow)
    # Legs
    if stands:
        lift = (step in (0, 1), step in (2, 3)) if pose == LOCKED else (False, False)
        for x, up in zip((7, 13), lift):
            box(x, 21, x + 3, 22 - up, shade)
            box(x, 23 - up, x + 3, 23 - up, steel)
    else:  # it sits, so they point forward
        for x in (5, 14):
            pen.rectangle((x, 22, x + 4, 23), fill=shade)
            pen.rectangle((x + 1, 22, x + 3, 22), fill=steel)
    # Arms, and what it holds
    if pose == HAPPY:
        box(3, 11, 4, 15, shade)
        box(19, 11, 20, 15, shade)
    elif pose == WORKING:
        pen.rectangle((6, 18, 17, 22), fill=shade)  # the back of a tiny laptop
        pen.rectangle((7, 18, 16, 21), fill=DARK)
        pen.rectangle((11, 19, 12, 19), fill=glow)
        pen.rectangle((10, 20, 13, 20), fill=glow)
        pen.rectangle((4, 23, 19, 23), fill=light)
        for x, up in ((3, step in (0, 1)), (18, step in (2, 3))):  # one hand after the other
            pen.rectangle((x + (x < 12), 17, x + (x < 12), 21 - up), fill=shade)
            pen.rectangle((x, 21 - up, x + 2, 22 - up), fill=light)
    else:
        box(4, 15, 5, 18, shade)
        box(18, 15, 19, 18, shade)
    if pose == SLEEPING:
        x, y = ((20, 3), (20, 2), (21, 1), (21, 0))[step]
        for dx, dy in ((0, 0), (1, 0), (2, 0), (1, 1), (0, 2), (1, 2), (2, 2)):
            if x + dx < GRID:
                image.putpixel((x + dx, y + dy), tuple(bytes.fromhex(glow[1:])))
    return image.resize((GRID * k, GRID * k), Image.NEAREST), down


def draw(design, battery, pose=IDLE, step=0, k=4, look=(0.0, 0.0), lid=0.0):
    """One picture, k pixels per square. look: where the eyes point, -1 to 1 each way. lid: 0 is open and 1 is shut."""
    body, down = _body(design, battery, pose, step, k)
    image, glow = body.copy(), GLOWS[design.glow]
    pen = ImageDraw.Draw(image)

    def box(x1, y1, x2, y2, colour):  # in squares, but parts of one are fine
        x1, y1, x2, y2 = (round(n * k) for n in (x1, y1 + down, x2, y2 + down))
        if x2 > x1 and y2 > y1:
            pen.rectangle((x1, y1, x2 - 1, y2 - 1), fill=colour)

    for x in (7, 13):
        if pose == HAPPY:  # ^ ^
            box(x, 7, x + 1, 9, glow)
            box(x + 1, 6, x + 3, 7, glow)
            box(x + 3, 7, x + 4, 9, glow)
            continue
        if pose == SLEEPING or lid > 0.85:
            box(x, 8, x + 4, 9, glow)
            continue
        top, bottom = 6 + 3 * lid, 10 - lid  # the upper lid does most of the work
        aside, up = look
        if design.eyes == "glow":  # these have no pupils, so they move as a whole
            box(x + 0.5 + aside, max(5, top + up * 0.7), x + 3.5 + aside, min(11, bottom + up * 0.7), glow)
            continue
        box(x, top, x + 4, bottom, WHITE)
        box(x + 1 + aside, max(top, 7 + up), x + 3 + aside, min(bottom, 9 + up), PUPILS[design.glow])
        if design.eyes == "round":
            for a, b in ((x, top), (x + 3, top), (x, bottom - 1), (x + 3, bottom - 1)):
                if lid < 0.4:
                    box(a, b, a + 1, b + 1, DARK)
    return image


PUPILS = {"emerald": "#168350", "ice": "#1c6fa8", "amber": "#a35f00", "pink": "#b93877"}


def see_through(image):
    """The same picture for a web page, where no colour stands for "nothing"."""
    pixels, nothing = image.tobytes(), bytes.fromhex(CLEAR[1:])
    solid = bytes(255 * (pixels[n:n + 3] != nothing) for n in range(0, len(pixels), 3))
    image = image.copy()
    image.putalpha(Image.frombytes("L", image.size, solid))
    return image
