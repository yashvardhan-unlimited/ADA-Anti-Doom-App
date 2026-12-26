"""Uninstalling: ADA stops, and my data goes only if I say so, and nothing else with it."""
import subprocess
import sys

import pytest

from backend import credentials, removal, startup
from backend.store import Store


@pytest.fixture
def forgotten(monkeypatch):
    done = []
    monkeypatch.setattr(credentials, "delete", lambda: done.append("key"))
    monkeypatch.setattr(startup, "turn", lambda on: done.append(on))
    return done


def test_deletes_everything_ada_made_and_nothing_else(tmp_path, forgotten):
    store = Store(tmp_path)
    store.back_up()
    store.db.close()
    for name in ("ada.log", "ada.log.1", "errors.json", "window.place", "audio/a.wav", "window/EBWebView/x", "update/ADA-Setup-1.exe"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x")
    (tmp_path / "my essay.docx").write_text("mine")
    assert removal.delete_data(tmp_path)
    assert [path.name for path in tmp_path.iterdir()] == ["my essay.docx"] and forgotten == ["key", False]


def test_an_empty_folder_goes_too(tmp_path, forgotten):
    folder = tmp_path / "ADA"
    Store(folder).db.close()
    assert removal.delete_data(folder) and not folder.exists()


def test_a_file_in_use_is_tried_again_and_then_reported(tmp_path, forgotten):
    with open(tmp_path / "ada.log", "w"):
        assert not removal.delete_data(tmp_path, seconds=0.5)
    assert removal.delete_data(tmp_path)


def test_finds_only_the_processes_of_this_program(tmp_path):
    assert removal.processes_of(tmp_path / "ADA.exe") == []
    other = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
    try:
        from backend.running import program_path
        assert other.pid in removal.processes_of(program_path(other.pid))
    finally:
        other.communicate(b"\n")


def test_from_source_nothing_is_stopped(monkeypatch):
    monkeypatch.setattr(removal.running, "stop", lambda pid: pytest.fail("stopped something"))
    removal.stop()


def test_the_uninstaller_uses_the_same_words():
    from pathlib import Path
    script = (Path(removal.__file__).parents[1] / "scripts" / "ada.iss").read_text("utf-8")
    assert f"AskAda('{removal.STOP}')" in script and f"AskAda('{removal.DELETE}')" in script and f'RunName "{startup.NAME.partition(" (")[0]}"' in script


def test_a_test_copy_has_its_own_key_and_start_entry():
    """So that testing can never reach my real ones."""
    names = subprocess.run([sys.executable, "-c", "from backend import credentials, startup; print(credentials.NAME, startup.NAME, sep='|')"],
                           env={**__import__("os").environ, "ADA_DATA_DIR": "x"}, capture_output=True, text=True, check=True).stdout
    assert names.strip() == "ADA Sarvam API key of a test copy|ADA Anti Doom App (test copy)"
