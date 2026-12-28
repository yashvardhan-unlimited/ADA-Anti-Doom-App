"""Draws the robot for the website's home page: python scripts/make_robot.py
Only for developers, after a change to the robot. It writes web/robot.png: one row for each reaction, one square for each tenth of a second.
"""
import base64
import io
import random
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from backend import server  # noqa: E402

MOODS = ("typing", "music", "reading", "lesson", "film_late", "scrolling", "happy", "asleep")  # in the order of the buttons in web/index.html
MOST = 40  # pictures in a row
WIDE, HIGH = 128, 136


def films():
    random.seed(1)  # the same robot each time
    robot = server.Robot().model_dump()
    return [[Image.open(io.BytesIO(base64.b64decode(one.split(",")[1]))) for one in server.film(robot, mood, k=4, way=0)[:MOST]] for mood in MOODS]


def sheet(films):
    image = Image.new("RGBA", (WIDE * MOST, HIGH * len(films)))
    for row, film in enumerate(films):
        for n, one in enumerate(film):
            image.paste(one, (n * WIDE, row * HIGH))
    return image


if __name__ == "__main__":
    image = sheet(films())
    colours = image.getcolors(256)
    small = image.quantize(len(colours)) if colours else image
    if small.convert("RGBA").tobytes() != image.tobytes():
        small = image
    small.save(ROOT / "web" / "robot.png", optimize=True)
