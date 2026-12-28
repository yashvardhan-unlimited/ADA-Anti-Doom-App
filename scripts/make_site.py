"""Puts the website together in one folder: python scripts/make_site.py FOLDER. Vercel runs it (vercel.json), with only Python's own library."""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from backend import themes

PAGES = ("index.html", "guide.html", "download.html", "my.html", "try.html", "style.css", "look.js", "server.js", "examples.js", "app.js", "lock.js", "download.js", "my.js",
         "card-locked.png", "card-finished.png", "card-moved.png")


def make(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in PAGES:
        shutil.copy(ROOT / "web" / name, folder)
    for name in ("logo.svg", "account.json"):
        shutil.copy(ROOT / "backend" / "dashboard" / name, folder)
    shutil.copy(ROOT / "docs" / "plan.png", folder / "app.png")
    shutil.copy(ROOT / "docs" / "screen.png", folder)
    (folder / "theme.css").write_text(themes.website(), encoding="utf-8")


if __name__ == "__main__":
    make(sys.argv[1])
