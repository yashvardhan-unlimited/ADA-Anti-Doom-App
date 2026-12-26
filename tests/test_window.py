from backend import window


def fake(monkeypatch, tmp_path, mine, edge=True):
    paths = {name: tmp_path / name for name in ("chrome.exe", "msedge.exe", "firefox.exe")}
    for path in paths.values():
        path.touch()
    monkeypatch.setattr(window, "_registry", lambda root, path, name="": (
        "Mine" if name else f'"{paths[mine]}" --single-argument %1' if "command" in path
        else str(paths["msedge.exe"]) if edge else ""))
    monkeypatch.setattr(window.user32, "FindWindowW", lambda *a: None)
    started, tabs = [], []
    monkeypatch.setattr(window.subprocess, "Popen", started.append)
    monkeypatch.setattr(window.webbrowser, "open", tabs.append)
    return started, tabs


def test_ada_opens_in_a_window_of_its_own_in_my_browser(monkeypatch, tmp_path):
    started, tabs = fake(monkeypatch, tmp_path, "chrome.exe")
    window.show("http://127.0.0.1:8765/")
    assert started[0][0].endswith("chrome.exe") and started[0][1] == "--app=http://127.0.0.1:8765/" and not tabs


def test_edge_takes_over_if_my_browser_has_no_app_windows(monkeypatch, tmp_path):
    started, tabs = fake(monkeypatch, tmp_path, "firefox.exe")
    window.show("x")
    assert started[0][0].endswith("msedge.exe") and not tabs


def test_a_normal_tab_opens_if_there_is_no_such_browser_or_it_wont_start(monkeypatch, tmp_path):
    started, tabs = fake(monkeypatch, tmp_path, "firefox.exe", edge=False)
    window.show("x")
    assert (started, tabs) == ([], ["x"])

    def broken(*args):
        raise OSError("not allowed")
    fake(monkeypatch, tmp_path, "chrome.exe")
    monkeypatch.setattr(window.subprocess, "Popen", broken)
    monkeypatch.setattr(window.webbrowser, "open", tabs.append)
    window.show("y")
    assert tabs == ["x", "y"]


def test_a_second_time_shows_the_same_window(monkeypatch, tmp_path):
    started, tabs = fake(monkeypatch, tmp_path, "chrome.exe")
    front = []
    monkeypatch.setattr(window.user32, "FindWindowW", lambda *a: 42)
    monkeypatch.setattr(window.user32, "IsIconic", lambda hwnd: False)
    monkeypatch.setattr(window.user32, "SetForegroundWindow", front.append)
    window.show("x")
    assert (front, started, tabs) == ([42], [], [])
