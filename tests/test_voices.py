"""Whose voice ADA has, and the recorded one, with a pretend microphone and Sarvam. Nothing here makes a real voice."""
import base64
import io
import json
import threading
import time
import wave
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from backend import lines, microphone, sarvam, voices
from backend.planner.planner import Refused
from backend.sarvam import clone
from backend.sarvam.meter import Meter
from backend.server import create_app
from backend.store import Store
from backend.voice import Voice, line

ADA = {"X-ADA-Client": "test"}
SAID = "I agree that Ada may use my voice. Today I will finish my work first."


class No(Exception):
    def __init__(self, status):
        self.status_code = status


def clip(seconds):
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", None))
        out.writeframes(b"\1\1" * int(16000 * seconds))
    return file.getvalue()


class Sarvam:
    """Keeps the voices like Sarvam does. `error` is what every call answers."""
    def __init__(self):
        self.kept, self.error, self.looks, self.late = {}, None, 0, False

    def _try(self):
        if self.error:
            raise self.error

    def look(self):
        self.looks += 1
        self._try()

    def create(self, audio, name):
        self._try()
        self.kept[f"svc-{name}"] = name
        if self.late:
            raise TimeoutError
        return f"svc-{name}"

    def find(self, name):
        self._try()
        return [voice for voice, its in self.kept.items() if its == name]

    def delete(self, voice):
        self._try()
        if voice not in self.kept:
            raise No(404)
        del self.kept[voice]


class World:
    def __init__(self, folder):
        self.store, self.sarvam, self.heard, self.clip, self.call, self.gone, self.sent, self.key = Store(folder), Sarvam(), SAID, clip(8), False, 0, [], "key"
        self.press = True  # Send, Cancel (False), or nothing until the time is over (None)
        self.own = voices.OwnVoice(self.store, lambda: self.call, on_gone=lambda: setattr(self, "gone", self.gone + 1), record=self.record,
                                   hear=self.hear, service=self.sarvam, key=lambda: self.key)

    def record(self, enough, seconds):
        assert self.own.recording and seconds <= 30
        if self.press is not None:
            self.own.stop(self.press)
        if isinstance(self.clip, Exception):
            raise self.clip
        return self.clip

    def hear(self, audio, kind):
        self.sent.append(audio)
        if isinstance(self.heard, Exception):
            raise self.heard
        return self.heard

    def refused(self, words):
        with pytest.raises(Refused, match=words):
            self.own.record()
        assert not self.own.recording and self.own.lock.acquire(blocking=False)
        self.own.lock.release()


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# --- Sarvam's own voices ---

def test_four_voices_for_each_language_and_the_first_is_the_normal_one():
    assert voices.VOICES.keys() == lines.LANGUAGES.keys()
    for language, some in voices.VOICES.items():
        assert len(set(some)) == len(some) == (3 if language in ("bn", "gu") else 4) and some[0] == lines.LANGUAGES[language]["speaker"]
        names = [voice["name"] for voice in voices.named(some)]
        assert len(set(names)) == len(names)
        for speaker in some:
            assert speaker.split("_")[1] in ({"english": "enhi", "hinglish": "enhi"}.get(language, language))


def test_my_choice_counts_for_its_own_language_only():
    me = {"name": "", "speaker": "arun_ta_customer"}
    assert line({**me, "language": "ta"}, "")[2] == "arun_ta_customer"
    assert line({**me, "language": "te"}, "")[2] == "sravani_te_companion"
    assert line({**me, "language": "te", "speaker": "own", "own_voice": "svc-1"}, "")[2] == "own:svc-1"
    assert line({**me, "language": "te", "speaker": "own", "own_voice": ""}, "")[2] == "sravani_te_companion"


def test_a_line_that_comes_in_english_has_an_english_voice(monkeypatch):
    monkeypatch.setitem(lines.LANGUAGES, "ta", {**lines.LANGUAGES["ta"], "lines": {}})
    me = {"name": "", "language": "ta", "speaker": "arun_ta_customer"}
    assert line(me, "")[1:] == ("en-IN", "simran_enhi_companion")
    assert line({**me, "speaker": "own", "own_voice": "svc-1"}, "")[1:] == ("en-IN", "own:svc-1")


# --- Speaking with the recorded one ---

def speaker(folder, make, in_call=False):
    played = []
    return Voice(folder, make=make, play=lambda path: played.append(path.read_bytes()), run=lambda job, *a: job(*a), in_call=lambda: in_call,
                 play_until=lambda path, hushed: played.append(path.read_bytes())), played


@pytest.mark.parametrize("how", ["say", "tell", "preview"])
def test_if_the_recorded_voice_fails_the_normal_one_speaks(tmp_path, how):
    works = [False]

    def make(text, code, who):
        if who.startswith("own:") and not works[0]:
            raise TimeoutError
        return who.encode()
    ada, played = speaker(tmp_path, make)
    getattr(ada, how)("Hello", "ta-IN", "own:svc-1")
    assert played == [b"nila_ta_customer"] and "normal one" in ada.trouble
    works[0] = True
    getattr(ada, how)("Hello", "ta-IN", "own:svc-1")
    assert played[1] == b"own:svc-1", "the failure must not stay"


def test_listening_says_why_there_was_nothing(tmp_path):
    def no_key(*what):
        raise sarvam.NoKey

    def refused(*what):
        raise No(429)
    assert "key" in speaker(tmp_path, no_key)[0].preview("a", "en-IN", "x")
    assert "credits" in speaker(tmp_path, refused)[0].preview("a", "en-IN", "x")
    assert "call" in speaker(tmp_path, lambda *what: b"RIFF", in_call=True)[0].preview("a", "en-IN", "x")
    ada, played = speaker(tmp_path, lambda *what: b"RIFF")
    assert ada.preview("a", "en-IN", "x") == "" and played == [b"RIFF"]


def test_speak_goes_to_the_right_product(monkeypatch):
    asked = []
    monkeypatch.setattr(voices.clone, "speak", lambda *what: asked.append(("clone", *what)))
    monkeypatch.setattr(voices.bulbul, "speak", lambda *what: asked.append(("bulbul", *what)))
    voices.speak("a", "hi-IN", "own:svc-1"), voices.speak("a", "hi-IN", "roopa_hi_companion")
    assert asked == [("clone", "a", "hi-IN", "svc-1"), ("bulbul", "a", "hi-IN", "roopa_hi_companion")]


# --- Consent ---

@pytest.mark.parametrize("heard, yes", [
    (SAID, True), ("Um, I agree that ADA may use my voice", True), ("i agree that aida may use my voice today i will", True),
    ("I agree that ADA may not use my voice.", False), ("I don't agree that ADA may use my voice.", False), ("I agree that she can’t use my voice", False),
    ("Today I will finish my work first.", False), ("I agree.", False), ("my voice, I agree", False), ("", False), ("मैं सहमत हूँ", False)])
def test_the_sentence_must_be_heard(heard, yes):
    assert voices.agreed(heard) is yes


def test_a_voice_is_made_only_after_the_sentence(world):
    world.heard = "Today I will finish my work first."
    world.refused("didn't hear")
    assert world.sarvam.kept == {} and world.own.state() == ""
    world.heard = SAID
    world.own.record()
    assert world.own.state() == "ready" and list(world.sarvam.kept) == [world.own.id]
    world.refused("Delete the recorded voice first")
    assert len(world.sarvam.kept) == 1


@pytest.mark.parametrize("change, words", [
    ({"press": False}, "Nothing was sent"), ({"press": None}, "Nothing was sent"), ({"clip": b""}, "heard nothing"), ({"clip": clip(3)}, "too short"),
    ({"clip": microphone.NoMicrophone(2)}, "can't use the microphone"), ({"call": True}, "after your call")])
def test_nothing_leaves_the_laptop(world, change, words):
    vars(world).update(change)
    world.refused(words)
    assert world.sent == [] and world.sarvam.kept == {} and world.own.state() == ""


def test_the_clip_is_never_a_file(world, tmp_path):
    world.own.record()
    kept = b"".join(path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
    assert b"RIFF" not in kept and b"finish my work" not in kept
    assert set(world.store.get("own_voice")) == {"id", "name", "at"} and world.store.get("own_voice")["name"].startswith("ADA voice ")


# --- When Sarvam doesn't answer, or says no ---

@pytest.mark.parametrize("error, words", [(No(422), "quiet room"), (No(403), "another voice"), (No(402), "credits"), (sarvam.LimitReached(), "limit")])
def test_sarvam_says_no(world, error, words):
    world.sarvam.error = error
    world.refused(words)
    assert world.own.state() == ""


def test_a_voice_that_came_too_late_can_still_be_deleted(world):
    world.sarvam.late = True
    world.refused("normal voice")
    assert world.own.state() == "unfinished" and world.own.id == "" and len(world.sarvam.kept) == 1
    world.own.delete()
    assert world.own.state() == "" and world.sarvam.kept == {}


def test_a_voice_that_may_still_come_is_not_called_deleted(world):
    world.store.set("own_voice", {"id": "", "name": "ADA voice 1", "at": time.time()})
    with pytest.raises(Refused, match="two minutes"):
        world.own.delete()
    world.store.set("own_voice", {"id": "", "name": "ADA voice 1", "at": time.time() - 300})
    world.own.delete()
    assert world.own.state() == ""


def test_deleting(world):
    world.own.record()
    world.sarvam.error = TimeoutError()
    with pytest.raises(Refused, match="may still be there"):
        world.own.delete()
    assert world.own.state() == "ready" and world.gone == 0, "ADA must still know what to delete"
    world.sarvam.error = None
    world.own.delete()
    assert world.own.state() == "" and world.sarvam.kept == {} and world.gone == 1
    world.own.delete()  # twice does no harm


def test_deleting_one_that_sarvam_no_longer_has(world):
    world.own.record()
    world.sarvam.kept.clear()
    world.own.delete()
    assert world.own.state() == ""


# --- May my key do this? ---

def test_access_is_asked_once_for_each_key(world):
    assert world.own.allowed() and world.own.allowed() and world.sarvam.looks == 1
    world.key, world.sarvam.error = "other", No(403)
    assert not world.own.allowed() and not world.own.allowed() and world.sarvam.looks == 2
    world.key, world.sarvam.error = "third", TimeoutError()
    assert not world.own.allowed()
    world.sarvam.error = None
    assert world.own.allowed(), "no internet is no answer"
    world.key, world.sarvam.error = "", sarvam.NoKey()
    assert not world.own.allowed()


# --- The page ---

@pytest.fixture
def page(world):
    return TestClient(create_app(world.store, own=world.own, preview=lambda language, speaker: f"{language} {speaker}"), base_url="http://127.0.0.1:8765", headers=ADA)


def test_the_page_can_record_and_delete(page, world):
    assert page.get("/api/voices").json()["own"] == "" and page.get("/api/voice/access").json() is True
    for wrong in ({}, {"consent": False}):
        assert page.post("/api/voice/record", json=wrong).status_code == 422
    assert world.sent == []
    assert page.post("/api/voice/record", json={"consent": True}).status_code == 200
    assert page.get("/api/voices").json()["own"] == "ready"
    assert page.put("/api/settings", json={"speaker": "own"}).status_code == 200
    assert page.put("/api/settings", json={"speaker": "somebody"}).status_code == 422
    assert page.post("/api/voice/preview", json={"language": "ta", "speaker": "own"}).json() == {"trouble": "ta own"}
    world.sarvam.error = TimeoutError()
    assert page.delete("/api/voice").status_code == 409
    world.sarvam.error = None
    assert page.delete("/api/voice").status_code == 200 and world.sarvam.kept == {}


def test_a_backup_never_holds_the_voice(page, world):
    world.own.record()
    saved = page.get("/api/backup").json()
    assert world.own.id not in json.dumps(saved)
    assert page.post("/api/backup", json=saved).status_code == 200 and world.own.state() == "ready"


@pytest.fixture
def harmless(monkeypatch):
    """Delete my data, without touching my real key or start entry"""
    from backend import credentials, startup
    order = []
    monkeypatch.setattr(credentials, "delete", lambda: order.append("key"))
    monkeypatch.setattr(startup, "turn", lambda on: None)
    return order


def test_delete_my_data_deletes_it_at_sarvam_while_there_is_still_a_key(page, world, harmless):
    world.own.record()
    delete, world.sarvam.delete = world.sarvam.delete, lambda voice: (harmless.append("voice"), delete(voice))
    assert page.post("/api/forget").json() == {"left": ""}
    assert harmless == ["voice", "key"] and world.sarvam.kept == {} and world.own.state() == ""


def test_delete_my_data_says_if_sarvam_may_still_have_it(page, world, harmless):
    world.own.record()
    world.sarvam.error = TimeoutError()
    assert "may still be there" in page.post("/api/forget").json()["left"]
    assert world.own.state() == "" and harmless == ["key"]


# --- What is sent ---

@pytest.fixture
def client(monkeypatch):
    asked = []

    class Cloning:
        def __getattr__(self, name):
            def call(*args, **more):
                asked.append((name, args, more))
                return {"create_voice": NS(data=NS(voice_id="svc-1")), "convert": NS(audio_b64=base64.b64encode(b"RIFFx").decode()),
                        "list_voices": NS(data=NS(voices=[NS(id="svc-1", name="ADA voice 1"), NS(id="svc-2", name="ADA voice 12")]))}.get(name)
            return call
    monkeypatch.setattr(clone, "client", lambda: NS(voice_cloning=Cloning()))
    monkeypatch.setattr(sarvam, "meter", Meter())
    return asked


def test_what_sarvam_gets(client):
    assert clone.create(b"clip", "ADA voice 1") == "svc-1" and clone.speak("Hi", "od-IN", "svc-1") == b"RIFFx"
    assert clone.find("ADA voice 1") == ["svc-1"]
    clone.delete("svc-1")
    assert client[0][2]["file"] == ("voice.wav", b"clip", "audio/wav") and client[1][2]["voice_id"] == "svc-1" and client[3][1] == ("svc-1",)
    assert all(more["request_options"]["max_retries"] == 0 for _, _, more in client)
    assert sarvam.meter.count() == {"Voice cloning": 2, "Voice deletion": 2}


def test_at_the_limit_a_voice_can_still_be_deleted(client, monkeypatch):
    monkeypatch.setattr(sarvam, "meter", Meter(limit=lambda: 0))
    with pytest.raises(sarvam.LimitReached):
        clone.create(b"clip", "x")
    clone.delete("svc-1")
    assert [name for name, *_ in client] == ["delete_voice"]


def test_a_key_that_cant_clone_is_still_a_good_key(monkeypatch):
    monkeypatch.setattr(sarvam, "meter", Meter())
    monkeypatch.setattr(sarvam, "last", {"trouble": "", "worked": 5.0})

    def no():
        raise No(403)
    monkeypatch.setattr(clone, "client", no)
    with pytest.raises(No):
        clone.look()
    assert sarvam.last == {"trouble": "", "worked": 5.0}


def test_the_app_uses_one_recorded_voice_at_a_time(world):
    """Two presses at once make one voice."""
    wait, inside = threading.Event(), threading.Event()
    world.own._record = lambda enough, seconds: (inside.set(), wait.wait(5), world.own.stop(True), clip(8))[-1]
    first = threading.Thread(target=world.own.record)
    first.start()
    inside.wait(5)
    with pytest.raises(Refused, match="busy"):
        world.own.record()
    wait.set()
    first.join(5)
    assert len(world.sarvam.kept) == 1
