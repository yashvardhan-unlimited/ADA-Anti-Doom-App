"""ADA never closes a tab, a window or another app by herself. Only the button "Close this tab" may."""
import re
from pathlib import Path
from queue import Queue
from types import SimpleNamespace

import pytest

from backend import app as app_module
from backend import cards, ui
from backend.app import App, View
from backend.guard import NEAR, OVER, SPARE, STOP, Advice

ROOT = Path(__file__).parents[1]
VIEW = View(1, (0, 0, 1000, 800), True, None, "abc", "A Short", "youtube.com")


class Watcher:
    """The app with everything around it replaced by lists that say what happened."""
    def __init__(self, monkeypatch, link="", front=1):
        self.closed, self.paused, self.opened, self.buttons = [], [], [], []
        self.app = app = App.__new__(App)
        app.leaving, app.view, app.pet, app.robot = Queue(), VIEW, None, {"name": "ADA"}
        app.store = SimpleNamespace(get=lambda key, default=None: {"title": "OS", "link": link} if key == "task" else default)
        app.windows = SimpleNamespace(BROWSERS={"chrome.exe"}, front_window=lambda: (front, "chrome.exe", "A Short"),
                                      about=lambda hwnd: (hwnd, "chrome.exe", "A Short"))
        app.reader = SimpleNamespace(close_tab=lambda hwnd: self.closed.append(hwnd))
        app.media = SimpleNamespace(pause=self.paused.append)
        app.feed = SimpleNamespace(scrolls_left=lambda now: 2)
        app.judge = SimpleNamespace(correct=lambda *a: None)
        app.guard = SimpleNamespace(choose=lambda *a: None, not_today=lambda *a: None, wait=lambda: None)
        app.tracker = SimpleNamespace(session=True, start=lambda now: None)
        app.alarms = SimpleNamespace(stop=lambda *a: None)
        nothing = lambda *a: None
        task = SimpleNamespace(id="t", title="OS", kind="session", notes="", link=link)
        block = SimpleNamespace(id="b", start=0, end=3600)
        app.planner = SimpleNamespace(undo=nothing, decide=nothing, answer=nothing, snooze=nothing, tick_off=nothing,
                                      question=lambda data: (data, task, block), reminder=lambda data: (task, block),
                                      start_now=nothing, postpone=nothing, plan=SimpleNamespace(tasks={"t": task}))
        app.overlay = SimpleNamespace(show_card=lambda *a: self.buttons.extend(a[4]))
        monkeypatch.setattr(app_module.webbrowser, "open", self.opened.append)
        monkeypatch.setattr(app_module.window, "show", self.opened.append)

    def press(self, name):
        next(command for text, command in self.buttons if text == name)()
        self.app.leave_tabs()


CARDS = [(cards.LOCK, None), (cards.ENTRY, None), (cards.DISTRACTION, None), (cards.UNSURE, None), (cards.ASIDE, None), (cards.GROUP, None),
         (cards.GOALS, "Read more"), (cards.QUESTION, "finished"), (cards.QUESTION, "decide"), (cards.REMINDER, "b"),
         (cards.NUDGE, SimpleNamespace(video="abc", title="A lesson", position=60)),
         (cards.NOTICE, {"text": "Moved", "why": "", "undo": 1, "by": ""}),
         *((cards.GUARD, Advice(kind, "youtube.com", "games", 3600, 60, "t", "OS", 3600.0, (["moved", {"task": "OS", "time": "tomorrow 9 AM"}],)))
           for kind in (NEAR, OVER, STOP, SPARE))]


@pytest.mark.parametrize("kind,data", CARDS)
@pytest.mark.parametrize("link", ["", "https://example.com/os"])
def test_no_button_of_any_card_closes_something(monkeypatch, kind, data, link):
    world = Watcher(monkeypatch, link)
    for locked_until in (None, 10**13):
        world.app.show_card(kind, VIEW, data, "OS", {"locked_until": locked_until})
    assert world.buttons
    for name, _ in list(world.buttons):
        assert name != "Close this tab"
        world.press(name)
    assert world.closed == []


def test_start_task_pauses_the_video_and_opens_my_link(monkeypatch):
    world = Watcher(monkeypatch, "https://example.com/os")
    world.app.show_card(cards.LOCK, VIEW, None, "OS", {"locked_until": 10**13})
    world.press("Start task")
    assert (world.closed, world.paused, world.opened) == ([], ["A Short"], ["https://example.com/os"])


def test_without_a_link_the_timetable_opens(monkeypatch):
    world = Watcher(monkeypatch)
    world.app.start_task(1)
    world.app.leave_tabs()
    assert (world.closed, world.paused, world.opened) == ([], ["A Short"], [app_module.DASHBOARD_URL])
    assert world.app.wanted_page() == "plan"


def cover_buttons(monkeypatch, world):
    found = []
    monkeypatch.setattr(ui, "open_window", lambda *a, **more: found.extend(a[6]) or SimpleNamespace(needs=0, geometry=lambda *a: None, deiconify=lambda: None))
    overlay = ui.Overlay(None, world.app.start_task, world.app.close_tab)
    monkeypatch.setattr(overlay, "run_cover", lambda cover: None)
    overlay.show_cover(VIEW._replace(covered=(0, 0, 500, 800)), "OS", 10**13)
    return found


def test_on_the_cover_only_close_this_tab_closes_it(monkeypatch):
    world = Watcher(monkeypatch)
    world.buttons = cover_buttons(monkeypatch, world)
    assert [name for name, _ in world.buttons] == ["Back to my task", "Close this tab"]
    world.press("Back to my task")
    assert world.closed == [] and world.paused == ["A Short"]
    world.press("Close this tab")
    assert world.closed == [1]


def test_close_this_tab_does_nothing_once_i_went_elsewhere(monkeypatch):
    world = Watcher(monkeypatch, front=2)
    world.app.close_tab(1)
    world.app.leave_tabs()
    assert world.closed == []


def test_no_other_code_can_close_a_tab_a_window_or_an_app():
    """If this fails, someone added a new way of closing things. Only these places may:
    ADA's own window and an older ADA that makes room for a newer one, and the button on the cover."""
    ways = r"close_tab|TerminateProcess|taskkill|\.terminate\(|\.kill\(|WM_CLOSE|0x0?0?10, 0|EndTask|DestroyWindow|CloseWindow|WindowPattern|tabs\.remove|window\.close\(\)"
    allowed = {"app.py": {"self.reader.close_tab(hwnd)", "def close_tab(self, hwnd):", "self.overlay = Overlay(self.root, self.start_task, self.close_tab)"},
               "ui.py": {"def __init__(self, root, on_start_task, on_close_tab):", "self.on_close_tab = on_close_tab",
                         '(say("lock.close"), lambda: self.on_close_tab(view.hwnd))], locked_until / 1000)'},
               "windows.py": {"def close_tab(self, hwnd):"},
               "window.py": {"user32.PostMessageW(hwnd, 0x10, 0, 0)  # WM_CLOSE"},
               "running.py": {"kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]", "kernel32.TerminateProcess(process, 0)"}}
    found = {}
    for file in [*ROOT.glob("backend/**/*.py"), *ROOT.glob("backend/dashboard/*.js"), *ROOT.glob("extension/*.js"), ROOT / "ada.py"]:
        for line in file.read_text(encoding="utf-8").splitlines():
            if re.search(ways, line):
                found.setdefault(file.name, set()).add(line.strip())
    assert found == allowed


# --- "Reply" on the cards ---

@pytest.mark.parametrize("kind,data", CARDS)
def test_every_card_that_i_can_answer_in_words_has_a_reply(monkeypatch, kind, data):
    world, said = Watcher(monkeypatch), []
    world.app.talk, world.app.deck = SimpleNamespace(start=said.append), cards.Deck()
    monkeypatch.setattr(app_module.sarvam, "read_key", lambda: "key")
    world.app.overlay.words = "Title\nA video that I watch"
    found = world.app.reply_to(cards.Card(kind, VIEW, data))
    if kind in (cards.GROUP, cards.UNSURE):
        assert found is None
        return
    assert found[0] == "Reply"
    found[1]()
    private = kind not in (cards.QUESTION, cards.REMINDER, cards.NOTICE, cards.GUARD)
    assert said == ["Title" if private else "Title\nA video that I watch"]
    assert [card.kind for card in world.app.deck.waiting] == [kind] * (kind == cards.QUESTION)  # a question comes back
    monkeypatch.setattr(app_module.sarvam, "read_key", lambda: "")
    assert world.app.reply_to(cards.Card(kind, VIEW, data)) is None


def test_starting_a_task_by_voice_pauses_only_fun(monkeypatch):
    world = Watcher(monkeypatch)
    for kind, paused in (("games", ["A Short"]), ("study", [])):
        world.paused.clear()
        monkeypatch.setattr(App, "fun_in_front", lambda self, kind=kind: ("x", kind))
        world.app.begin_now("t")
        world.app.leave_tabs()
        assert world.paused == paused
