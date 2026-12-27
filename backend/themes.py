"""ADA's looks: every colour of the page, the cards and the robot's panel, for each theme and accent colour.

The page gets them as theme.css, and ui.py wears the same ones, so nothing is ever half light and half dark.
"""
import colorsys
from functools import lru_cache

THEMES = ("auto", "classic", "dark", "light")
# (on dark, on light and behind white words)
ACCENTS = {"green": ("#3bd982", "#147a47"), "blue": ("#74b9ff", "#1d64c0"), "violet": ("#bda2ff", "#6a46c6"),
           "orange": ("#ffb35c", "#a5520a"), "rose": ("#ff94b3", "#b52f5d")}

# Dark steel, silver edges and emerald, with corners cut like armour plates. Another accent turns its hue.
CLASSIC = {
    "side": "#0d2e1d", "rail": "#070c0a", "bg": "#0b120f", "box": "#141d19", "raised": "#1c2823", "grey": "#27342e", "line": "#1f2b26",
    "edge": "#4a5b53", "field": "#74877e", "silver": "#8b9b93", "shine": "#55675e", "soft": "#abb9b2", "title": "#a9b8b0",
    "main": "#3bd982", "lit": "#0f3b24", "ink": "#03190d", "green": "#82e0ab", "event": "#1b4d36", "faded": "#16291f", "bar": "#23794c",
    "chosen": "#17573a", "aura": "#14693f", "plate": "#168350", "plate-end": "#0a5933", "plate-lit": "#1b9a5f", "plate-lit-end": "#0d6b3e",
    "plate-shine": "#6fe0a5", "plate-rim": "#2c9c66"}
DARK = {
    "side": "#111214", "rail": "#111214", "bg": "#18191b", "box": "#212327", "raised": "#212327", "grey": "#2f3238", "line": "#2b2e33",
    "edge": "#41454d", "field": "#7f858e", "silver": "#41454d", "shine": "#2f3238", "soft": "#b3b8c0", "title": "#f1f2f4", "text": "#f1f2f4"}
LIGHT = {
    "side": "#eceff1", "rail": "#ffffff", "bg": "#f5f6f8", "box": "#ffffff", "raised": "#ffffff", "grey": "#e7eaed", "line": "#e2e5e9",
    "edge": "#c7ccd2", "field": "#7a828b", "silver": "#c7ccd2", "shine": "#e7eaed", "soft": "#55606b", "title": "#1b1f23", "text": "#1b1f23"}
# The same for every accent
ON_DARK = {"scheme": "dark", "hover": "brightness(1.2)", "text": "#eff4f1", "red": "#ff9d8a", "redbox": "#45211d", "blue": "#a9cde2", "danger": "#a33a2a", "danger-shine": "#e58a7a",
           "veil": "#030705d0", "shadow": "#0009", "studying": "#338ced", "practising": "#00a888", "distracted": "#e76624", "break": "#8a96a0", "away": "#56626d"}
ON_LIGHT = {"scheme": "light", "hover": "brightness(0.94)", "red": "#b3261e", "redbox": "#fbe4e1", "blue": "#1a5fa8", "danger": "#b3261e", "danger-shine": "#b3261e",
            "veil": "#1b1f2380", "shadow": "#1b1f2333", "studying": "#1f6fd1", "practising": "#00836a", "distracted": "#cf4a0c", "break": "#6d7882", "away": "#98a2ab"}


def mix(colour, other, part):
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * part) for a, b in zip(bytes.fromhex(colour[1:]), bytes.fromhex(other[1:])))


def _turned(colour, accent):
    """This green, with the hue of another colour."""
    rgb = lambda c: (n / 255 for n in bytes.fromhex(c[1:]))
    _, light, strong = colorsys.rgb_to_hls(*rgb(colour))
    return "#%02x%02x%02x" % tuple(round(n * 255) for n in colorsys.hls_to_rgb(colorsys.rgb_to_hls(*rgb(accent))[0], light, strong))


@lru_cache
def look(name):
    """All colours of "light-blue"."""
    theme, accent = name.split("-")
    bright, deep = ACCENTS[accent]
    if theme == "classic":
        if accent == "green":
            return {**ON_DARK, **CLASSIC}
        turned = {part: _turned(colour, bright) for part, colour in CLASSIC.items()}
        return {**ON_DARK, **turned, "main": bright, "green": bright, "plate": deep, "plate-end": mix(deep, "#000000", 0.35),
                "plate-lit": mix(deep, "#ffffff", 0.12), "plate-lit-end": mix(deep, "#000000", 0.2)}
    light = theme == "light"
    base, main = (LIGHT, deep) if light else (DARK, bright)
    lit = mix(base["box"], deep, 0.12 if light else 0.24)
    return {**(ON_LIGHT if light else ON_DARK), **base, "main": main, "green": main, "ink": "#ffffff" if light else mix(deep, "#000000", 0.8),
            "lit": lit, "chosen": lit, "event": mix(base["box"], deep, 0.2 if light else 0.5), "faded": mix(base["box"], deep, 0.06 if light else 0.15),
            "bar": mix(base["rail"], main, 0.45), "aura": base["bg"], "plate": deep, "plate-end": deep, "plate-shine": deep, "plate-rim": deep,
            "plate-lit": mix(deep, "#ffffff", 0.12), "plate-lit-end": mix(deep, "#ffffff", 0.12)}


def windows_is_light():
    import winreg  # not on Linux, where the website borrows these colours
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
            return bool(winreg.QueryValueEx(key, "AppsUseLightTheme")[0])
    except OSError:
        return False


def name_of(settings):
    """My choice as "light-blue". "auto" follows Windows."""
    theme = settings["theme"]
    if theme == "auto":
        theme = "light" if windows_is_light() else "dark"
    return f"{theme}-{settings['accent']}"


def website():
    """Dark is the standard look of the website. look.js puts "classic" on the page for the other one."""
    return css("dark-green") + css("classic-green", ":root.classic")


def css(name, where=":root"):
    return where + " { " + " ".join(f"--{part}: {colour};" for part, colour in look(name).items()) + " }\n"
