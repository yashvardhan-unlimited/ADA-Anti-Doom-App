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
    assert {one.name for one in (tmp_path / folder).iterdir()} == {*PAGES, "logo.svg", "account.json", "app.png", "screen.png", "theme.css"}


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


def test_the_guide_is_one_press_away_on_every_page(site):
    for page in [*site.glob("*.html"), ROOT / "web" / "try.html"]:
        bar = re.search(r"<nav aria-label=\"Pages\">.*?</nav>", page.read_text(encoding="utf-8"))[0]
        assert re.search(r'href="(https://anti-doom-app\.vercel\.app/)?guide\.html"', bar), page.name


def test_the_guide_only_names_what_is_there(site):
    guide = (site / "guide.html").read_text(encoding="utf-8")
    assert 'id="look"' in guide
    ids = re.findall(r'\sid="([^"]+)"', guide)
    assert len(ids) == len(set(ids)) and {link for link in re.findall(r'href="#([^"]+)"', guide)} <= set(ids)
    assert not set(ids) & {"phone", "lock", "try", "form", "add", "end"}   # the shared style gives these another look
    app = "".join(one.read_text(encoding="utf-8") for one in (ROOT / "backend" / "dashboard").iterdir() if one.suffix in (".html", ".js"))
    parts = re.findall(r"<b>([^<]+)</b>", guide.split("<main")[1])   # the guide's words for something to press or open
    assert len(parts) > 15 and [one for one in parts if one not in app] == []


def test_try_it_now_is_on_the_home_page_and_reaches_its_server(site):
    home, page, script = ((site / name).read_text(encoding="utf-8") for name in ("index.html", "try.html", "server.js"))
    server = re.search(r"'(https://[a-z0-9-]+\.onrender\.com)/'", script)[1]
    for one in (home, page):
        assert 'src="server.js"' in one and server in re.search(r"connect-src ([^;]+);", one)[1].split()
    assert re.search(r'class="button big" href="try\.html">Try it now<', home)
    examples = re.findall(r"<button type=\"button\" class=\"quiet\" data-example=\"\d\">([^<]+)</button>", page.split('id="examples"')[1].split("</p>")[0])
    assert re.findall(r'href="try\.html#(\d)" data-example="\d">([^<]+)<', home) == [(str(n), words) for n, words in enumerate(examples, 1)] and len(examples) == 2
    assert f"name: {server[8:].split('.')[0]}\n" in (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "use AI" not in home


def test_every_link_in_the_documents_leads_somewhere():
    lost = []
    for page in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md")]:
        words = page.read_text(encoding="utf-8")
        for link, part in re.findall(r"\]\((?!https?:|mailto:)([^)#\s]*)#?([^)\s]*)\)", words):
            there = (page.parent / link) if link else page
            titles = re.findall(r"^#+ (.+)$", there.read_text(encoding="utf-8"), re.M) if part and there.is_file() else []
            if not there.exists() or part and part not in [re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in titles]:
                lost.append((page.name, link, part))
    assert lost == []


def test_the_readme_is_short():
    assert len((ROOT / "README.md").read_text(encoding="utf-8").split()) <= 900
