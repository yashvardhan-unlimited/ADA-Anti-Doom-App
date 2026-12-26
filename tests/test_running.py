"""Starting ADA while another one runs: an older one has to make room, or its old page stays on screen."""
from backend import running


def fake(monkeypatch, answers, name="pythonw.exe"):
    stopped, answers = [], iter(answers)
    monkeypatch.setattr(running, "ask", lambda port: next(answers))
    monkeypatch.setattr(running, "listener", lambda port: 1234)
    monkeypatch.setattr(running, "program_name", lambda pid: name)
    monkeypatch.setattr(running, "stop", lambda pid: stopped.append(pid) or True)
    monkeypatch.setattr(running.time, "sleep", lambda seconds: None)
    return stopped


def test_the_same_version_stays(monkeypatch):
    stopped = fake(monkeypatch, [{"scrolls_left": 3, "version": running.VERSION}])
    assert running.make_room(8765) is False and stopped == []


def test_an_older_version_is_stopped(monkeypatch):
    for answer in ({"scrolls_left": 3}, {"scrolls_left": 3, "version": "older"}):
        stopped = fake(monkeypatch, [answer])
        assert running.make_room(8765) is True and stopped == [1234]


def test_one_that_is_still_starting_is_waited_for(monkeypatch):
    stopped = fake(monkeypatch, [None, None, {"scrolls_left": 3, "version": running.VERSION}])
    assert running.make_room(8765) is False and stopped == []


def test_another_program_is_never_stopped(monkeypatch):
    stopped = fake(monkeypatch, [{"hello": 1}] * 99)
    assert running.make_room(8765) is False and stopped == []
    stopped = fake(monkeypatch, [{"scrolls_left": 3}], name="chrome.exe")
    assert running.make_room(8765) is False and stopped == []


def test_the_version_follows_the_program(tmp_path):
    (tmp_path / "a.py").write_text("1")
    first = running.version_of(tmp_path)
    assert first == running.version_of(tmp_path)
    (tmp_path / "a.py").write_text("2")
    assert first != running.version_of(tmp_path)
