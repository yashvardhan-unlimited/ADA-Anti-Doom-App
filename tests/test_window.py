"""ADA's window. The window itself is tested by hand and on a hidden desktop."""
from backend import window

URL = "http://127.0.0.1:8765/"


def fake(monkeypatch, found=None, iconic=False):
    done = []
    monkeypatch.setattr(window, "find", lambda url: found)
    monkeypatch.setattr(window.user32, "IsIconic", lambda hwnd: iconic)
    monkeypatch.setattr(window.user32, "ShowWindow", lambda hwnd, how: done.append(("restored", hwnd)))
    monkeypatch.setattr(window.user32, "SetForegroundWindow", lambda hwnd: done.append(("front", hwnd)))
    monkeypatch.setattr(window.user32, "PostMessageW", lambda hwnd, *what: done.append(("closed", hwnd)))
    monkeypatch.setattr(window.subprocess, "Popen", lambda args: done.append(("started", args[-2:])))
    monkeypatch.setattr(window.webbrowser, "open", lambda url: done.append(("browser", url)))
    return done


def test_the_window_opens_as_a_process_of_its_own(monkeypatch):
    done = fake(monkeypatch)
    window.show(URL)
    assert done == [("started", ["--window", URL])]


def test_a_second_time_brings_the_same_window_back(monkeypatch):
    done = fake(monkeypatch, found=42, iconic=True)
    window.show(URL)
    assert done == [("restored", 42), ("front", 42)]


def test_a_browser_shows_the_page_if_the_window_cant_open(monkeypatch):
    done = fake(monkeypatch)

    def broken(*args):
        raise RuntimeError("WebView2 is missing")
    monkeypatch.setattr(window, "_run", broken)
    monkeypatch.setattr(window.kernel32, "CreateMutexW", lambda *args: 1)
    monkeypatch.setattr(window.ctypes, "get_last_error", lambda: 0)
    window.run(URL)
    assert done == [("browser", URL)]


def test_quitting_ada_closes_its_window(monkeypatch):
    done = fake(monkeypatch, found=42)
    window.close(URL)
    assert done == [("closed", 42)]


def test_opens_even_while_the_last_window_is_still_closing(monkeypatch):
    url = "http://127.0.0.1:8899/"
    last = window.kernel32.CreateMutexW(None, False, "ADA window 8899")
    shown = []
    monkeypatch.setattr(window, "find", lambda url: None)
    monkeypatch.setattr(window, "_run", shown.append)
    monkeypatch.setattr(window.time, "sleep", lambda _: window.kernel32.CloseHandle(last))
    window.run(url)
    assert shown == [url]


def test_two_clicks_open_one_window(monkeypatch):
    held = window.kernel32.CreateMutexW(None, False, "ADA window 8898")
    front, shown = [], []
    monkeypatch.setattr(window, "find", lambda url: 7)
    monkeypatch.setattr(window, "bring_up", front.append)
    monkeypatch.setattr(window, "_run", shown.append)
    window.run("http://127.0.0.1:8898/")
    window.kernel32.CloseHandle(held)
    assert (front, shown) == ([7], [])
