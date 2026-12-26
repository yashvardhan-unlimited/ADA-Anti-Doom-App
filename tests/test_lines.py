"""ADA's lines in every language."""
import json
import re

import pytest

from backend import lines
from backend.sarvam import bulbul
from backend.ui import font_for
from backend.voice import change_line, line, nudge_line, reminder_line
from scripts import translate_lines

ENGLISH = lines.LANGUAGES["english"]["lines"]
NATIVE = [code for code in lines.LANGUAGES if code not in ("english", "hinglish")]
blanks = lambda text: sorted(re.findall(r"\{[^}]*\}", text))
SCRIPTS = {"hi": "\u0900-\u097f", "bn": "\u0980-\u09ff", "ta": "\u0b80-\u0bff", "te": "\u0c00-\u0c7f", "kn": "\u0c80-\u0cff",
           "ml": "\u0d00-\u0d7f", "mr": "\u0900-\u097f", "gu": "\u0a80-\u0aff", "pa": "\u0a00-\u0a7f", "or": "\u0b00-\u0b7f"}


def test_all_ten_languages_are_there():
    assert set(NATIVE) == set(translate_lines.LANGUAGES) == set(SCRIPTS)
    assert lines.LANGUAGES["or"]["code"] == "od-IN"


@pytest.mark.parametrize("code", NATIVE)
def test_no_line_is_missing_and_every_blank_is_kept(code):
    own = lines.LANGUAGES[code]["lines"]
    assert set(own) == set(ENGLISH)
    for key, text in own.items():
        assert text.strip() == text and text and blanks(text) == blanks(ENGLISH[key]), key
    in_script = [key for key, text in own.items() if re.search(f"[{SCRIPTS[code]}]", text)]
    assert len(in_script) > 90  # only words such as Undo, Break and Snooze stay English
    others = "".join(part for other, part in SCRIPTS.items() if part != SCRIPTS[code])
    assert not re.search(f"[{others}]", "".join(own.values()).replace("।", ""))


def test_hinglish_has_the_blanks_of_english():
    assert all(blanks(text) == blanks(ENGLISH[key]) for key, text in lines.LANGUAGES["hinglish"]["lines"].items())


def test_a_missing_or_broken_line_comes_in_english(monkeypatch):
    monkeypatch.setitem(lines.LANGUAGES, "xx", {"code": "xx-IN", "speaker": "x", "lines": {"next": "{taskk}: x", "yes": ""}})
    assert lines.say("xx", "next", task="DSA") == "Next: DSA"
    assert lines.say("xx", "yes") == "Yes" and lines.say("xx", "undo") == "Undo" and lines.say("nowhere", "undo") == "Undo"
    # and an English voice says it, not one that can't
    assert reminder_line({"name": "", "language": "xx"}, "DSA")[1:] == ("en-IN", bulbul.SPEAKER)


@pytest.mark.parametrize("code", lines.LANGUAGES)
def test_names_and_titles_go_in_as_they_are(code):
    title, me = "Lab {file} & రసాయన", {"name": "Yash", "language": code, "robot": "Chitti"}
    for text, language, speaker in (line(me, title), nudge_line(me, title, "12:40"), nudge_line(me, title, ""), reminder_line(me, title),
                                    *(change_line(me, (kind, title, "tomorrow 8 PM")) for kind in ("moved", "shortened", "dropped"))):
        assert title in text and text.startswith("Yash, ") and language == lines.LANGUAGES[code]["code"] and speaker == lines.LANGUAGES[code]["speaker"]
    assert "Chitti" in line(me, "")[0] and "12:40" in nudge_line(me, "", "12:40")[0]


def test_days_and_changes_in_tamil():
    assert lines.moment("ta", "tomorrow 8 PM") == "நாளை 8 PM" and lines.moment("ta", "Sat 9 AM") == "சனி 9 AM"
    assert lines.moment("ta", "8 PM") == "8 PM" and lines.moment("ta", "28 Dec 8 PM") == "28 Dec 8 PM"
    found = [["moved", {"task": "DSA", "time": "tomorrow 8 PM"}], ["dropped", {"task": "Reading"}]]
    assert lines.changes("ta", found) == "DSA இப்போ நாளை 8 PM-க்கு. Reading drop ஆயிடுச்சு."
    assert lines.changes("english", found) == "DSA moved to tomorrow 8 PM. Reading dropped."
    assert lines.changes("hi", found).count("।") == 2


def test_adas_own_reasons_are_translated_and_others_stay():
    assert lines.why("hi", "OS notes is due first") == "OS notes की deadline पहले है"
    assert lines.why("hi", "the next free time") == "अगला खाली समय" and lines.why("hi", "") == ""
    assert lines.why("hi", "Gym के बाद का समय") == "Gym के बाद का समय"


def test_the_numbers_bring_the_lines_back():
    assert translate_lines.split("1. एक {x} 2. दो 2 घंटे 3) तीन", 3) == ["एक {x}", "दो 2 घंटे", "तीन"]
    assert translate_lines.split("1. एक 3. तीन", 3)[1:] == [None, None]
    pieces = list(translate_lines.parts(["word " * 30] * 20))
    assert sum(map(len, pieces)) == 20 and all(len(translate_lines.numbered(p)) <= 1000 for p in pieces)


def test_the_page_offers_every_language_with_its_own_name():
    page = (lines.Path(lines.__file__).parent / "dashboard" / "index.html").read_text(encoding="utf-8")
    for part in ("welcome-language", "language"):
        offered = dict(re.findall(r'<option value="(\w+)">([^<]+)', re.search(rf'<select id="{part}">(.*?)</select>', page)[1]))
        assert set(offered) == set(lines.LANGUAGES)
        assert all(offered[code].startswith(lines.LANGUAGES[code]["name"]) for code in offered)


def test_the_page_for_native_speakers_is_up_to_date():
    page = translate_lines.FOLDER.parents[1] / "docs" / "language-check.md"
    assert page.read_text(encoding="utf-8") == translate_lines.check_page()


@pytest.mark.parametrize("code", NATIVE)
def test_indian_scripts_get_the_font_that_has_their_signs(code):
    name = lines.LANGUAGES[code]["name"]
    assert font_for(name, 15) == ("Nirmala UI", -15, "normal")
    assert font_for(f"DSA {name}", 24, "Bahnschrift SemiBold") == ("Nirmala UI", -24, "bold")
    assert font_for("DSA", 15) == ("Segoe UI", -15, "normal")
