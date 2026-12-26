"""ADA's logo: an arrow that points up and is also an A, in silver on a green plate.

The same corners are in dashboard/logo.svg. `python -m backend.logo` draws both that and assets/ada.ico again.
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parents[1]
DARK, MAIN = "#0b120f", "#3bd982"  # as in style.css
CLEAR = "#010302"  # what is painted in this colour is see-through in a window
# On a square of 100 by 100. The arrow is cut in two along its middle, and light falls on the left half.
PLATE = [(18, 0), (100, 0), (100, 82), (82, 100), (0, 100), (0, 18)]
LEFT = [(50, 8), (50, 36), (42, 59), (50, 59), (50, 71), (38, 71), (32, 90), (14, 90), (29, 48), (9, 58)]
RIGHT = [(100 - x, y) for x, y in LEFT]
GREENS, GREYS, LIGHT, SHADE = ("#1c9c5a", "#07472a"), ("#46554e", "#1c2622"), ("#ffffff", "#c3cec9"), ("#c9d3ce", "#84938c")


def fade(size, top, bottom):
    """An area that goes from one colour to another, downwards."""
    return Image.composite(Image.new("RGB", size, bottom), Image.new("RGB", size, top), Image.linear_gradient("L").resize(size))


def draw(size, arrow=True, plate=GREENS):
    """The logo as an image with see-through corners. arrow=False: only the plate, for the number in the tray."""
    big = size * 4  # drawn larger and made small, for smooth edges
    image = Image.new("RGBA", (big, big))
    for corners, colours in [(PLATE, plate)] + ([(LEFT, LIGHT), (RIGHT, SHADE)] if arrow else []):
        mask = Image.new("L", (big, big))
        ImageDraw.Draw(mask).polygon([(x * big / 100, y * big / 100) for x, y in corners], fill=255)
        image.paste(fade((big, big), *colours), mask=mask)
    return image.resize((size, size), Image.LANCZOS)


def svg():
    path = lambda corners: "M" + "L".join(f"{x} {y}" for x, y in corners) + "z"
    part = lambda name, colours, corners: (
        f'<linearGradient id="{name}" x2="0" y2="1"><stop stop-color="{colours[0]}"/><stop offset="1" stop-color="{colours[1]}"/>'
        f'</linearGradient><path fill="url(#{name})" d="{path(corners)}"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">' + part("p", GREENS, PLATE)
            + part("l", LIGHT, LEFT) + part("r", SHADE, RIGHT) + "</svg>\n")


if __name__ == "__main__":
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    draw(256).save(ROOT / "assets" / "ada.ico", sizes=[(n, n) for n in sizes], append_images=[draw(n) for n in sizes[:-1]])
    (ROOT / "backend" / "dashboard" / "logo.svg").write_text(svg(), encoding="utf-8")
