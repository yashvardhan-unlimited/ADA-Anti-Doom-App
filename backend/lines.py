"""Every line that ADA speaks or shows on a card, in the language I chose. They are in languages/<code>.json.

A line that a language doesn't have comes in English. Pure functions, apart from reading those files once.
"""
import json
import re
from pathlib import Path

ENGLISH = "english"
_first = (ENGLISH, "hinglish", "hi", "bn", "ta", "te", "kn", "ml", "mr", "gu", "pa", "or")
_files = {path.stem: path for path in (Path(__file__).parent / "languages").glob("*.json")}
LANGUAGES = {code: json.loads(_files[code].read_text(encoding="utf-8")) for code in _first if code in _files}
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def say(language, key, man=False, **values):
    """The line with its blanks filled in. Names and titles go in as they are. man: ADA is one, so "bol raha hoon"."""
    for code in (language, ENGLISH):
        found = LANGUAGES.get(code, {})
        text = man and found.get("man", {}).get(key) or found.get("lines", {}).get(key)
        try:
            if text:
                return text.format(**values)
        except (KeyError, IndexError, ValueError):  # a blank that doesn't exist
            continue
    raise KeyError(key)


def of_cards(language):
    """The language of the cards. In Hinglish ADA speaks Hindi, and her cards are in English."""
    return LANGUAGES.get(language, {}).get("cards", language)


def length(language, seconds):
    """10 minutes"""
    minutes = round(seconds / 60)
    return say(language, "minutes_one" if minutes == 1 else "minutes_many", count=minutes)


def long_length(language, minutes):
    """2 hours 5 minutes"""
    hours, rest = divmod(minutes, 60)
    parts = [say(language, "hours_one" if hours == 1 else "hours_many", count=hours)] if hours else []
    return " ".join([*parts, *([length(language, rest * 60)] if rest or not hours else [])])


def kind(language, what):
    """The name of a type, such as Games, or of an app"""
    return say(language, f"type.{what}") if f"type.{what}" in LANGUAGES[ENGLISH]["lines"] else what.removesuffix(".exe")


def moment(language, text):
    """"tomorrow 8 PM" or "Sat 8 PM" in this language."""
    word, _, rest = text.partition(" ")
    key = word.lower()
    return f"{say(language, key)} {rest}" if rest and key in ("tomorrow", "yesterday", *DAYS) else text


def stop(language):
    return "।" if language in ("hi", "bn", "pa", "or") else "."


def ended(language, text):
    """With a full stop, if it has no end yet."""
    return text if text.endswith((".", "।", "?", "!")) else text + stop(language)


def changes(language, found):
    """What ADA changed, as one text. found = [(kind, blanks)] from planner/rearrange.py."""
    texts = [say(language, f"change.{kind}", **{**blanks, **({"time": moment(language, blanks["time"])} if "time" in blanks else {})})
             for kind, blanks in found]
    return ended(language, (stop(language) + " ").join(text.rstrip(".।") for text in texts)) if texts else ""


_whys = [(key, re.compile(re.escape(text).replace(re.escape("{task}"), "(?P<task>.+)")))
         for key, text in LANGUAGES[ENGLISH]["lines"].items() if key.startswith("why.")]


def why(language, text):
    """A reason from ADA's own rules in this language. One that Sarvam wrote stays as it is."""
    for key, pattern in _whys:
        found = pattern.fullmatch(text)
        if found:
            return say(language, key, **found.groupdict())
    return text
