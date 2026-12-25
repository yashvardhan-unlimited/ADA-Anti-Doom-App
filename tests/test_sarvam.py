import time
from types import SimpleNamespace

import pytest

from backend import credentials, sarvam
from backend.sarvam import bulbul, planner_llm, prism, saaras
from backend.voice import Voice


@pytest.fixture(autouse=True)
def test_credential(monkeypatch):
    """Use the real Credential Manager under another name, so my own key is never read or changed."""
    monkeypatch.setattr(credentials, "NAME", "ADA automated test")
    credentials.delete()
    yield
    credentials.delete()


def test_key_is_kept_in_credential_manager():
    assert credentials.read() == ""
    credentials.write("first-key")
    credentials.write("second-key")
    assert credentials.read() == "second-key"
    credentials.delete()
    assert credentials.read() == ""


def test_saved_key_comes_first_then_environment_then_env_file(tmp_path, monkeypatch):
    file = tmp_path / ".env"
    file.write_text("SARVAM_API_KEY=from-file")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    assert sarvam.read_key(file) == "from-file"
    monkeypatch.setenv("SARVAM_API_KEY", "from-environment")
    assert sarvam.read_key(file) == "from-environment"
    credentials.write("from-manager")
    assert sarvam.read_key(file) == "from-manager"


def test_a_new_key_gets_a_new_client():
    credentials.write("first-key")
    first = sarvam.client()
    assert sarvam.client() is first
    credentials.write("second-key")
    assert sarvam.client() is not first


def test_key_is_read_from_env_file_without_spaces_or_quotes(tmp_path, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    file = tmp_path / ".env"
    assert sarvam.read_key(file) == ""
    file.write_text('SARVAM_API_KEY= "abc123" \n')
    assert sarvam.read_key(file) == "abc123"


def test_error_description_leaves_out_the_message():
    error = RuntimeError("secret text")
    error.status_code = 401
    assert sarvam.describe(error) == "RuntimeError 401"


# --- When Sarvam misbehaves ---

def test_a_reply_that_never_ends_is_given_up():
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        sarvam.time_limit(0.2)(time.sleep)(5)
    assert time.monotonic() - started < 2


def test_the_time_limit_passes_on_answers_and_errors():
    assert sarvam.time_limit(5)(lambda a, b: a + b)(1, b=2) == 3
    with pytest.raises(ZeroDivisionError):
        sarvam.time_limit(5)(lambda: 1 / 0)()


@pytest.mark.parametrize("audio", ["", "###", "bm90IGF1ZGlv"])  # nothing, not base64, "not audio"
def test_a_voice_reply_without_sound_is_an_error_and_is_not_kept(audio, monkeypatch):
    reply = SimpleNamespace(audios=[audio])
    monkeypatch.setattr(bulbul, "client", lambda: SimpleNamespace(
        text_to_speech=SimpleNamespace(convert=lambda **request: reply)))
    with pytest.raises(ValueError):
        bulbul.speak("Hi", "en-IN")


def test_without_a_key_nothing_is_sent(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(sarvam, "read_key", lambda: "")
    monkeypatch.setattr(sarvam, "_client_for", lambda key: pytest.fail("a client was made"))
    for call in (lambda: bulbul.speak("Yash, DSA is waiting", "en-IN"), lambda: prism.study_probability("A video", "", "DSA"),
                 lambda: saaras.transcribe(b"sound"), lambda: planner_llm.understand("DSA")):
        with pytest.raises(sarvam.NoKey):
            call()
    Voice(tmp_path, play=lambda path: None, run=lambda job, *a: job(*a), in_call=lambda: False).say("Hi", "en-IN")
    assert not caplog.records  # it isn't a problem, so the log doesn't fill up
