import os
import time
from types import SimpleNamespace

import pytest

from backend import credentials, sarvam
from backend.sarvam import bulbul, planner_llm, prism, saaras
from backend.voice import Voice


@pytest.fixture(autouse=True)
def test_credential(monkeypatch):
    """Use the real Credential Manager under another name, so my own key is never read or changed."""
    monkeypatch.setattr(credentials, "NAME", f"ADA automated test {os.getpid()}")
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


# --- What the robot knows about it ---

def fake_client(answer):
    """Every product answers with answer()."""
    call = lambda **request: answer()
    return lambda: SimpleNamespace(chat=SimpleNamespace(completions_v2=call), speech_to_text=SimpleNamespace(transcribe=call),
                                   text_to_speech=SimpleNamespace(convert=call), decisions=SimpleNamespace(create=call))


BUSY = [(planner_llm, lambda: planner_llm._ask([])), (planner_llm, lambda: planner_llm._ask_kind("gym")),
        (saaras, lambda: saaras.transcribe(b"sound"))]
QUIET = [(bulbul, lambda: bulbul.speak("Hi", "en-IN")), (prism, lambda: prism.study_probability("a", "b", "c"))]


@pytest.mark.parametrize("module, call, busy", [(*c, True) for c in BUSY] + [(*c, False) for c in QUIET])
def test_working_is_on_only_during_105b_and_saaras_and_ends_after_an_error(module, call, busy, monkeypatch):
    seen = []

    def answer():
        seen.append(sarvam.working())
        raise ValueError("Sarvam fell over")
    monkeypatch.setattr(module, "client", fake_client(answer))
    with pytest.raises(ValueError):
        call()
    assert seen == [busy] and not sarvam.working()


def test_working_ends_when_ada_gives_up_waiting():
    slow = sarvam.busy()(sarvam.time_limit(0.1)(time.sleep))
    with pytest.raises(TimeoutError):
        slow(1)
    assert not sarvam.working()


def test_working_lasts_until_the_last_of_two_calls_ends():
    first, second = sarvam.busy(), sarvam.busy()
    first.__enter__(), second.__enter__()
    first.__exit__(None, None, None)
    assert sarvam.working()
    second.__exit__(None, None, None)
    assert not sarvam.working()


@pytest.mark.parametrize("task, questions, expected", [("Micrograd", {"is_study", "fits_task"}, (0.9, 0.1)), ("", {"is_study"}, (0.9, None))])
def test_prism_is_asked_about_my_task_in_the_same_call(task, questions, expected, monkeypatch):
    sent = []

    def create(**request):
        sent.append(request)
        return SimpleNamespace(answers={"is_study": SimpleNamespace(noul=0.9), "fits_task": SimpleNamespace(noul=0.1)})
    monkeypatch.setattr(prism, "client", lambda: SimpleNamespace(decisions=SimpleNamespace(create=create)))
    assert prism.study_probability("Mughal history", "A channel", task) == expected
    assert len(sent) == 1 and set(sent[0]["questions"]) == questions and sent[0]["state"]["current_task"] == task
