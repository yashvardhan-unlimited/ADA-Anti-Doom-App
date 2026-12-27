"""Translates ADA's lines with Sarvam Mayura: python scripts/translate_lines.py hi bn
Without a language it only writes docs/language-check.md again.

Only for developers. It fills in what backend/languages/<code>.json doesn't have yet, so lines corrected by hand stay.
A line that lost a blank such as {task} is left out, and ADA says it in English until someone writes it.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from backend.sarvam import client, options  # noqa: E402

FOLDER = Path(__file__).parents[1] / "backend" / "languages"
# code: (own name, English name, language code, voice)
LANGUAGES = {
    "hi": ("हिन्दी", "Hindi", "hi-IN", "roopa_hi_companion"), "bn": ("বাংলা", "Bengali", "bn-IN", "roopa_bn_conversational"),
    "ta": ("தமிழ்", "Tamil", "ta-IN", "nila_ta_customer"), "te": ("తెలుగు", "Telugu", "te-IN", "sravani_te_companion"),
    "kn": ("ಕನ್ನಡ", "Kannada", "kn-IN", "chaitra_kn_conversation"), "ml": ("മലയാളം", "Malayalam", "ml-IN", "anagha_ml_companion"),
    "mr": ("मराठी", "Marathi", "mr-IN", "ishita_mr_conversational"), "gu": ("ગુજરાતી", "Gujarati", "gu-IN", "pooja_gu_conversational"),
    "pa": ("ਪੰਜਾਬੀ", "Punjabi", "pa-IN", "harpreet_pa_narration"), "or": ("ଓଡ଼ିଆ", "Odia", "od-IN", "rashmita_or_companion")}
MOST = 1000  # characters that Mayura takes at once
blanks = lambda text: sorted(re.findall(r"\{\w+\}", text))


def numbered(piece):
    """With a number before each line, because Mayura writes several lines as one."""
    return "\n".join(f"{n}. {text}" for n, text in enumerate(piece, 1))


def split(answer, count):
    """The lines behind the numbers 1 to count, or None for one that isn't there."""
    found, at = [], 0
    for n in range(1, count + 2):
        mark = re.compile(rf"(?<!\S){n}[.)]\s").search(answer, at) if n <= count else None
        if found:
            found[-1] = answer[at:mark.start() if mark else None].strip()
        if n > count or not mark:
            break
        found.append("")
        at = mark.end()
    return found + [None] * (count - len(found))


def parts(texts):
    """The lines in pieces that Mayura accepts."""
    piece = []
    for text in texts:
        if piece and len(numbered([*piece, text])) > MOST:
            yield piece
            piece = []
        piece.append(text)
    if piece:
        yield piece


def translate(code):
    english = json.loads((FOLDER / "english.json").read_text(encoding="utf-8"))["lines"]
    path, (name, in_english, language, speaker) = FOLDER / f"{code}.json", LANGUAGES[code]
    before = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    have = before.get("lines", {})
    wanted = {key: text for key, text in english.items() if key not in have}
    calls = 0
    for piece in parts(list(dict.fromkeys(wanted.values()))):
        answer = client().text.translate(
            input=numbered(piece), source_language_code="en-IN", target_language_code=language, model="mayura:v1",
            mode="modern-colloquial", request_options=options(60)).translated_text
        calls += 1
        for english_text, text in zip(piece, split(answer, len(piece))):
            text = re.sub(r"\{\w+\}", lambda blank: blank[0].lower(), text or "")  # it writes {Task} at the start of a line
            if blanks(english_text) != blanks(text) or not text:
                print(f"{code}: lost something: {english_text} -> {text}")
                continue
            have.update({key: text for key, wanted_text in wanted.items() if wanted_text == english_text})
    lines = {key: have[key] for key in english if key in have}
    path.write_text(json.dumps({"name": name, "english": in_english, "code": language, "speaker": speaker, "lines": lines,
                                **({"man": before["man"]} if "man" in before else {})},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{code}: {len(lines)} of {len(english)} lines, {calls} calls")


INTRO = """# Please check ADA's languages

**No native speaker has checked these lines yet.** Sarvam Mayura translated them, and Claude, the AI that helped to build ADA, then rewrote most of them, because some meant something else. It wrote the lines of the Guard itself. Both can be wrong.

If you speak one of these languages, read its table and look for:
1. a wrong meaning,
2. words that sound stiff, rude or odd to a student,
3. words that should stay English, or English words that shouldn't be there.

Words in braces are blanks. `{task}` becomes the name of a task, so please keep them as they are. To correct a line, change it in `backend/languages/<code>.json` under the name in the last column, or open an issue on GitHub with that name and your line.
"""


def check_page():
    """Every line in every language with its English meaning, for people who speak it."""
    english = json.loads((FOLDER / "english.json").read_text(encoding="utf-8"))["lines"]
    page = [INTRO, "Languages: " + ", ".join(f"[{own} ({name})](#{name.lower()})" for own, name, *_ in LANGUAGES.values()) + "\n"]
    for code, (own, name, _, speaker) in LANGUAGES.items():
        own_file = json.loads((FOLDER / f"{code}.json").read_text(encoding="utf-8"))
        lines, man = own_file["lines"], own_file.get("man")
        page.append(f"## {name}\n\n{own}, in `{code}.json`. ADA's voice is `{speaker}`.\n\n| {own} | English | Name |\n|---|---|---|")
        page.append("\n".join(f"| {lines.get(key, '(missing, ADA says it in English)')} | {text} | `{key}` |" for key, text in english.items()) + "\n")
        if man:
            page.append("**When ADA has a man's voice,** these are different:\n\n" + f"| {own} | English | Name |\n|---|---|---|\n"
                        + "\n".join(f"| {text} | {english[key]} | `{key}` |" for key, text in man.items()) + "\n")
    return "\n".join(page)


if __name__ == "__main__":
    for wanted_code in sys.argv[1:]:
        translate(wanted_code)
    (FOLDER.parents[1] / "docs" / "language-check.md").write_text(check_page(), encoding="utf-8", newline="\n")
