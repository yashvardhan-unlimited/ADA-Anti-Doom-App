"""The website on Vercel: the folder that scripts/make_site.py makes."""
import json
import re
import shutil
import subprocess
import sys

import pytest
from PIL import Image

from backend import sync, themes
from scripts import make_robot, make_site, try_it_now
from scripts.make_site import PAGES, ROOT, make


@pytest.fixture(params=["off", "on"])
def site(tmp_path, request, monkeypatch):
    """The whole website, with the switch of Try it now off and on."""
    monkeypatch.setattr(make_site, "switch", lambda: {"on": request.param == "on", "server": "https://my-try.onrender.com"})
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
        assert "{{" not in words and "<!--" not in words, page.name
        assert "default-src 'none'; script-src 'self'" in words and not re.search(r"<script>|<style|\son\w+=|\sstyle=", words), page.name
    assert not re.search(r"innerHTML|insertAdjacentHTML|document\.write|eval\(", "".join((site / name).read_text(encoding="utf-8") for name in PAGES if name.endswith(".js")))


def test_each_button_that_the_scripts_use_is_there():
    for page, script in (("my.html", "my.js"), ("download.html", "download.js"), ("index.html", "lock.js"), ("index.html", "robot.js"), ("try.html", "app.js")):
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


def test_the_robot_on_the_home_page_has_a_film_for_each_button(site):
    home = (site / "index.html").read_text(encoding="utf-8").split('id="bot"')[1].split("</section>")[0]
    buttons = re.findall(r'<button type="button" class="quiet" aria-pressed="(true|false)" data-frames="(\d+)" data-says="([^"]+)">([^<]+)</button>', home)
    assert [pressed for pressed, *_ in buttons] == ["true"] + ["false"] * (len(make_robot.MOODS) - 1)
    films = make_robot.films()
    assert [int(frames) for _, frames, *_ in buttons] == [len(one) for one in films]
    assert buttons[0][2] in home.split("role=\"status\"")[1]   # the first one is there before a script runs
    with Image.open(site / "robot.png") as made, make_robot.sheet(films) as fresh:   # it is the robot that the app draws today
        assert made.size == fresh.size and made.convert("RGBA").tobytes() == fresh.convert("RGBA").tobytes()
    style, wide, high = (site / "style.css").read_text(encoding="utf-8"), make_robot.WIDE, make_robot.HIGH
    script = (site / "robot.js").read_text(encoding="utf-8")   # its timer only moves the picture: a new text each time stopped the scrolling of the simulation above
    assert re.search(r"const draw = \(\) => \{ picture\.style\.backgroundPosition = [^;]+; \};", script) and "textContent" not in script.split("setInterval(")[1]
    assert "url(robot.png)" in style and f"{fresh.width * 2}px {fresh.height * 2}px" in style and f"const WIDE = {wide * 2}, HIGH = {high * 2};" in script


def test_while_the_switch_is_off_nobody_is_sent_to_a_page_that_cannot_work(tmp_path, monkeypatch):
    monkeypatch.setattr(make_site, "switch", lambda: {"on": False, "server": "https://my-try.onrender.com"})
    make(tmp_path)
    pages = {one.name: one.read_text(encoding="utf-8") for one in tmp_path.glob("*.html")}
    assert not [name for name, words in pages.items() if "try.html" in words or "onrender" in words or "server.js" in words]
    assert re.search(r'class="button big" href="download\.html">Download for Windows<', pages["index.html"]) and "Try it now" not in pages["index.html"]
    page = pages["try.html"]   # somebody may still have its address
    assert "isn't online yet" in page and "<form" not in page and "app.js" not in page
    assert "/guide.html" in page.split("<main")[1] and "/download.html" in page.split("<main")[1]


def test_the_switch_changes_the_website_and_the_readme_together(tmp_path, monkeypatch):
    (tmp_path / "web").mkdir()
    shutil.copy(ROOT / "web" / "try.json", tmp_path / "web")
    shutil.copy(ROOT / "README.md", tmp_path)
    monkeypatch.setattr(make_site, "ROOT", tmp_path)
    readme = lambda: (tmp_path / "README.md").read_text(encoding="utf-8")
    asked = []
    monkeypatch.setattr(try_it_now, "healthy", lambda server: asked.append(server) or True)
    assert try_it_now.main(["off"]) == 0 and not make_site.switch()["on"] and "/try.html" not in readme() and asked == []
    off = readme()
    assert try_it_now.main(["on", "https://my-try.onrender.com/"]) == 0
    assert make_site.switch() == {"on": True, "server": "https://my-try.onrender.com"} and "/try.html" in readme() and len(readme().split()) <= 900
    assert try_it_now.main(["off"]) == 0 and readme() == off and make_site.switch()["server"] == "https://my-try.onrender.com"
    monkeypatch.setattr(try_it_now, "healthy", lambda server: False)   # a server that doesn't answer can't be switched on
    assert try_it_now.main(["on"]) == 1 and not make_site.switch()["on"] and readme() == off
    assert try_it_now.main(["on", "http://somewhere.example/x"]) == 2 and try_it_now.main([]) == 2


def test_the_readme_says_what_the_switch_says():
    assert ("/try.html" in (ROOT / "README.md").read_text(encoding="utf-8")) == make_site.switch()["on"]


def test_the_server_shows_its_page_before_the_switch_is_on():
    """So I can look at it there first."""
    page = make_site.page("try.html", on=True)
    assert "<form" in page and "isn't online yet" not in page and "{{" not in page


def test_try_it_now_is_on_the_home_page_and_reaches_its_server(tmp_path, monkeypatch):
    monkeypatch.setattr(make_site, "switch", lambda: {"on": True, "server": "https://my-try.onrender.com"})
    make(tmp_path)
    home, page, script = ((tmp_path / name).read_text(encoding="utf-8") for name in ("index.html", "try.html", "server.js"))
    server = re.search(r"'(https://[a-z0-9-]+\.onrender\.com)/'", script)[1]
    assert server == "https://my-try.onrender.com" and "isn't online yet" not in page
    for one in (home, page):
        assert 'src="server.js"' in one and server in re.search(r"connect-src ([^;]+);", one)[1].split()
    assert re.search(r'class="button big" href="try\.html">Try it now<', home)
    examples = re.findall(r"<button type=\"button\" class=\"quiet\" data-example=\"\d\">([^<]+)</button>", page.split('id="examples"')[1].split("</p>")[0])
    assert re.findall(r'href="try\.html#(\d)" data-example="\d">([^<]+)<', home) == [(str(n), words) for n, words in enumerate(examples, 1)] and len(examples) == 2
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


def test_nobody_calls_ada_she():
    """ADA is "ADA" or "it", in every text that people read. (docs/DECISIONS.md and docs/PROGRESS.md are my old notes.)"""
    pages = [*(ROOT / "web").glob("*.html"), ROOT / "backend" / "dashboard" / "index.html", ROOT / "README.md", ROOT / "PRIVACY.md", ROOT / "CHANGELOG.md", ROOT / "FLAWS.md",
             *(ROOT / "docs" / f"{name}.md" for name in ("release-notes", "submission", "how-it-works", "demo-script", "developers", "website", "android-plan"))]
    texts = {page.name: re.sub(r'\w+="[^"]*hers-title"', "", page.read_text(encoding="utf-8")) for page in pages}
    for code in [*(ROOT / "backend" / "dashboard").glob("*.js"), *(ROOT / "web").glob("*.js"), *(ROOT / "backend").rglob("*.py")]:   # there only what stands in quotes
        lines = (line for line in code.read_text(encoding="utf-8").splitlines() if '"""' not in line)
        texts[code.name] = "\n".join(re.split(r"\s(?://|#) ", line)[0] for line in lines).replace("hers", "") if code.suffix == ".js" else "\n".join(re.split(r"\s+# ", line)[0] for line in lines)
    assert not [(name, found) for name, text in texts.items() for found in re.findall(r".{0,40}\b(?:[Ss]he|[Hh]ers?|[Hh]erself)\b.{0,30}", text)]
