"""The Speak button: Dictate writes down what I meant to say, and Saaras takes over if it can't."""
from types import SimpleNamespace as Fake

import pytest

from backend import sarvam, server
from backend.sarvam import dictate, saaras

SOUND = (b"sound", "audio/webm;codecs=opus")


@pytest.fixture
def world(monkeypatch):
    """dictate(answer): what the pretend Dictate says or raises. The pretend Saaras always hears "umm Kal DSA"."""
    seen = Fake(sent=[], saaras=0)

    def heard(**request):
        seen.saaras += 1
        return Fake(transcript="umm Kal DSA")

    def use(answer):
        def write(**request):
            seen.sent.append(request)
            if isinstance(answer, Exception):
                raise answer
            return answer
        monkeypatch.setattr(dictate, "client", lambda: Fake(dictate=Fake(transcribe=write)))
    monkeypatch.setattr(saaras, "client", lambda: Fake(speech_to_text=Fake(transcribe=heard)))
    seen.use = use
    return seen


def test_dictate_gets_the_recording_and_gives_the_finished_words(world):
    world.use(Fake(text=" Kal DSA, 2 ghante. ", transcript="umm kal DSA do ghante", degraded=None))
    assert dictate.write(*SOUND) == "Kal DSA, 2 ghante." and world.saaras == 0
    [sent] = world.sent
    assert sent["file"] == ("plan.webm", b"sound", "audio/webm") and sent["mode"] == "codemix" and sent["style"]["preset"] == "clean"
    assert sent["request_options"]["timeout_in_seconds"] <= 12 and sent["request_options"]["max_retries"] == 0


def test_silence_stays_silence_and_costs_no_second_call(world):
    world.use(Fake(text="", transcript="", degraded=None))
    assert dictate.write(*SOUND) == "" and world.saaras == 0


def test_the_words_as_they_were_heard_are_good_enough(world):
    """Dictate's finishing step failed, and its text is the plain transcript."""
    world.use(Fake(text="umm kal DSA", transcript="umm kal DSA", degraded="llm_timeout"))
    assert dictate.write(*SOUND) == "umm kal DSA" and world.saaras == 0


@pytest.mark.parametrize("answer", [ValueError("down"), TimeoutError(), Fake(text="", transcript="", degraded="asr_error"), Fake(text=None, transcript=None, degraded=None)])
def test_saaras_takes_over(world, answer):
    world.use(answer)
    assert dictate.write(*SOUND) == "umm Kal DSA" and world.saaras == 1 and not sarvam.working()


@pytest.mark.parametrize("why", [sarvam.NoKey(), sarvam.LimitReached()])
def test_without_a_key_or_at_my_limit_saaras_isnt_asked_either(world, why):
    world.use(why)
    with pytest.raises(type(why)):
        dictate.write(*SOUND)
    assert world.saaras == 0


def test_the_speak_button_uses_it():
    import inspect
    assert inspect.signature(server.create_app).parameters["transcribe"].default is dictate.write
