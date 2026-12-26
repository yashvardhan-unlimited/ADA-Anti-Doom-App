from PIL import Image

from backend import logo
from backend.ui import countdown


def test_the_files_show_the_same_logo_as_the_code():
    assert (logo.ROOT / "backend/dashboard/logo.svg").read_text("utf-8") == logo.svg()
    icon = Image.open(logo.ROOT / "assets/ada.ico")
    assert {(16, 16), (32, 32), (256, 256)} <= icon.info["sizes"]
    assert icon.convert("RGBA").tobytes() == logo.draw(256).tobytes()


def test_a_silver_arrow_on_a_green_plate():
    image = logo.draw(100)
    assert image.getpixel((2, 2))[3] == 0  # the corner is cut off
    red, green, blue, _ = image.getpixel((50, 95))
    assert green > 2 * red and green > blue
    assert min(image.getpixel((45, 25))) > 200


def test_countdown():
    assert [countdown(s) for s in (3600, 3599.2, 754, 9, 0, -5)] == ["1:00:00", "1:00:00", "12:34", "0:09", "0:00", "0:00"]
