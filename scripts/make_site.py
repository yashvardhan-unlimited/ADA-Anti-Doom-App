"""Puts the website together in one folder: python scripts/make_site.py FOLDER. Vercel runs it (vercel.json), with only Python's own library."""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from backend import themes

PAGES = ("index.html", "guide.html", "download.html", "my.html", "try.html", "style.css", "look.js", "server.js", "examples.js", "app.js", "lock.js", "robot.js", "download.js", "my.js",
         "card-locked.png", "card-finished.png", "card-moved.png", "robot.png")


def switch():
    """Whether Try it now is on, and the address of its server. scripts/try_it_now.py changes it."""
    return json.loads((ROOT / "web" / "try.json").read_text(encoding="utf-8"))


def page(name, on=None):
    """A page or script with only the parts for the switch as it is: <!--on-->...<!--/on--> or <!--off-->...<!--/off-->"""
    now = switch()
    on = now["on"] if on is None else on
    text = (ROOT / "web" / name).read_text(encoding="utf-8")
    text = re.sub(r"<!--(on|off)-->(.*?)<!--/\1-->", lambda part: part[2] if (part[1] == "on") == on else "", text, flags=re.S)
    return text.replace(" {{SERVER}}", f" {now['server']}" if on else "").replace("{{SERVER}}", now["server"])


def make(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in PAGES:
        if name.endswith(".png"):
            shutil.copy(ROOT / "web" / name, folder)
        else:
            (folder / name).write_text(page(name), encoding="utf-8")
    for name in ("logo.svg", "account.json"):
        shutil.copy(ROOT / "backend" / "dashboard" / name, folder)
    shutil.copy(ROOT / "docs" / "plan.png", folder / "app.png")
    shutil.copy(ROOT / "docs" / "screen.png", folder)
    (folder / "theme.css").write_text(themes.website(), encoding="utf-8")


if __name__ == "__main__":
    make(sys.argv[1])
