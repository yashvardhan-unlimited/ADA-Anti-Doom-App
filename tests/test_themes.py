"""The looks: every text has to be readable in every theme, and the page and the windows wear the same one."""
import re
from pathlib import Path

import pytest

from backend import themes, ui

LOOKS = [f"{theme}-{accent}" for theme in ("classic", "dark", "light") for accent in themes.ACCENTS]
PAGES = Path(themes.__file__).parent / "dashboard"


def brightness(colour):
    parts = [n / 255 for n in bytes.fromhex(colour[1:7])]
    return sum(share * (n / 12.92 if n <= 0.04045 else ((n + 0.055) / 1.055) ** 2.4) for share, n in zip((0.2126, 0.7152, 0.0722), parts))


def contrast(one, other):
    low, high = sorted((brightness(one), brightness(other)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("name", LOOKS)
def test_every_text_can_be_read(name):
    c = {**themes.look(name), "white": "#ffffff"}
    pairs = [(words, on) for words in ("text", "soft") for on in ("bg", "box", "rail", "side", "raised", "grey", "lit", "event", "faded", "chosen", "redbox") if (words, on) != ("soft", "chosen")]
    pairs += [("main", "bg"), ("main", "box"), ("main", "lit"), ("main", "chosen"), ("green", "box"), ("green", "bg"), ("red", "bg"), ("red", "box"), ("red", "redbox"),
              ("blue", "box"), ("blue", "bg"), ("ink", "main"), ("ink", "green"), ("title", "bg"), ("white", "plate"), ("white", "plate-end"), ("white", "danger")]
    bad = {pair: round(contrast(c[pair[0]], c[pair[1]]), 2) for pair in pairs if contrast(c[pair[0]], c[pair[1]]) < 4.5}
    edges = [("field", "box"), ("field", "rail"), ("main", "rail"), ("studying", "rail"), ("practising", "rail"), ("distracted", "rail"), ("break", "rail")]
    bad |= {pair: round(contrast(c[pair[0]], c[pair[1]]), 2) for pair in edges if contrast(c[pair[0]], c[pair[1]]) < 3}
    assert not bad


def test_every_look_is_different_and_whole():
    looks = [themes.look(name) for name in LOOKS]
    assert len({str(sorted(look.items())) for look in looks}) == 15 and len({frozenset(look) for look in looks}) == 1


def test_the_page_uses_only_colours_that_a_theme_has():
    page = "".join((PAGES / name).read_text("utf-8") for name in ("style.css", "simple.css", "app.js", "screen.js", "plan.js"))
    own = {"dot", "count", "part", "unsorted", "corner", "head", "armour", "steel"}
    assert set(re.findall(r"var\(--([a-z-]+)\)", page)) <= own | set(themes.look("light-blue"))


def test_the_same_as_windows(monkeypatch):
    monkeypatch.setattr(themes, "windows_is_light", lambda: True)
    assert themes.name_of({"theme": "auto", "accent": "blue"}) == "light-blue"
    monkeypatch.setattr(themes, "windows_is_light", lambda: False)
    assert themes.name_of({"theme": "auto", "accent": "blue"}) == "dark-blue"
    assert themes.name_of({"theme": "classic", "accent": "rose"}) == "classic-rose"


@pytest.mark.parametrize("name", LOOKS)
def test_the_windows_wear_it_too(name):
    try:
        ui.wear(name)
        colours = themes.look(name)
        assert (ui.look.box, ui.look.text, ui.look.main) == (colours["box"], colours["text"], colours["main"])
        for fill, _ in ui.look.other:
            assert all(contrast(ui.look.text, colour) >= 4.5 for colour in fill)
        card = ui.panel((120, 60), 16, (ui.look.box, ui.look.box), ui.look.edge, ui.CLEAR)
        assert card.size == (120, 60) and card.getpixel((0, 0)) == (1, 3, 2) and card.getpixel((60, 30)) == tuple(bytes.fromhex(ui.look.box[1:]))
    finally:
        ui.wear("classic-green")
