"""The website on Vercel: the folder that scripts/make_site.py makes."""
import json
import re
import shutil
import subprocess
import sys

import pytest

from backend import sync, themes
from scripts.make_site import PAGES, ROOT, make


@pytest.fixture
def site(tmp_path):
    make(tmp_path)
    return tmp_path


def test_nothing_that_a_page_needs_is_missing(site):
    for page in site.glob("*.html"):
        for link in re.findall(r'(?:src|href)="([^"#]+)"', page.read_text(encoding="utf-8")):
            assert link.startswith("https://") or link == "./" or (site / link).is_file(), (page.name, link)


def test_vercel_can_build_it_with_nothing_installed(tmp_path):
    vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    python, script, folder = vercel["buildCommand"].split()
    assert python == "python3" and folder == vercel["outputDirectory"] and vercel["framework"] is None and vercel["installCommand"] == ""
    for name in ("web", "backend/dashboard", "scripts", "docs"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("backend/__init__.py", "backend/themes.py"):
        shutil.copy(ROOT / name, tmp_path / name)
    subprocess.run([sys.executable, "-I", "-S", script, folder], cwd=tmp_path, check=True, timeout=30)
    assert {one.name for one in (tmp_path / folder).iterdir()} == {*PAGES, "logo.svg", "account.json", "app.png", "theme.css"}


def test_it_wears_the_dark_theme_of_the_app_and_keeps_classic(site):
    colours = (site / "theme.css").read_text(encoding="utf-8")
    assert colours == themes.css("dark-green") + themes.css("classic-green").replace(":root", ":root.classic")
    own = set(re.findall(r"(--[a-z-]+):", (site / "style.css").read_text(encoding="utf-8")))
    assert set(re.findall(r"var\((--[a-z-]+)\)", (site / "style.css").read_text(encoding="utf-8"))) <= own | set(re.findall(r"(--[a-z-]+):", colours))


def test_no_script_or_style_stands_in_a_page(site):
    """The pages forbid it, so it wouldn't work. It keeps out a script that somebody hides in a task."""
    for page in site.glob("*.html"):
        words = page.read_text(encoding="utf-8")
        assert "default-src 'none'; script-src 'self'" in words and not re.search(r"<script>|<style|\son\w+=|\sstyle=", words), page.name
    assert not re.search(r"innerHTML|insertAdjacentHTML|document\.write|eval\(", "".join((site / name).read_text(encoding="utf-8") for name in PAGES if name.endswith(".js")))


def test_each_button_that_the_scripts_use_is_there():
    for page, script in (("my.html", "my.js"), ("download.html", "download.js"), ("index.html", "lock.js"), ("try.html", "app.js")):
        assert "id=\"look\"" in (ROOT / "web" / page).read_text(encoding="utf-8")
        ids = set(re.findall(r'id="([^"]+)"', (ROOT / "web" / page).read_text(encoding="utf-8")))
        used = set(re.findall(r"\$\('([^']+)'\)", (ROOT / "web" / script).read_text(encoding="utf-8")))
        assert used <= ids, (page, used - ids)


def test_only_a_key_that_may_be_public_is_in_the_code():
    project = json.loads((ROOT / "backend" / "dashboard" / "account.json").read_text(encoding="utf-8"))
    assert set(project) == {"url", "key"} and bool(project["url"]) == bool(project["key"])
    if project["url"]:
        assert re.fullmatch(r"https://[a-z0-9]{10,40}\.supabase\.co", project["url"]) and not sync._is_secret(project["key"])
