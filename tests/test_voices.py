"""Whose voice ADA has, and the recorded one, with a pretend microphone and Sarvam. Nothing here makes a real voice."""
import array
import base64
import io
import json
import math
import random
import re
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
from backend.voice import Voice, line, nudge_line, reminder_line

ADA = {"X-ADA-Client": "test"}
SAID = "I agree that Ada may use my voice. Today I will finish my work first."


class No(Exception):
    def __init__(self, status, body=None):
        self.status_code, self.body = status, body


def clip(seconds, before=0.0, after=0.0, loud=8000, noise=20):
    """Someone who speaks: words of 0.3 seconds with short pauses, over a quiet hiss"""
    luck = random.Random(1)
    def sample(n):
        t = n / 16000 - before
        word = loud * math.sin(n / 9) if 0 <= t < seconds and t % 0.4 < 0.3 else 0
        return max(-32768, min(32767, int(word + luck.gauss(0, noise))))
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", None))
        out.writeframes(array.array("h", map(sample, range(int(16000 * (before + seconds + after))))).tobytes())
    return file.getvalue()


CLIP = clip(8)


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


def make(world, name="Mine"):
    """Records one more voice. Returns how the settings call it."""
    world.own.record(name)
    world.own.make(name)
    return world.own.list()[-1]["id"]


class World:
    def __init__(self, folder):
        self.store, self.sarvam, self.heard, self.clip, self.call, self.gone, self.sent, self.key = Store(folder), Sarvam(), SAID, CLIP, False, 0, [], "key"
        self.press, self.played = True, []  # Done, Cancel (False), or nothing until the time is over (None)
        self.own = voices.OwnVoice(self.store, lambda: self.call, on_gone=lambda: setattr(self, "gone", self.gone + 1), record=self.record,
                                   hear=self.hear, service=self.sarvam, key=lambda: self.key, play=self.played.append)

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
            self.own.record("Mine")
            self.own.make("Mine")
        assert not self.own.recording and self.own.lock.acquire(blocking=False)
        self.own.lock.release()


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# --- Sarvam's own voices ---

def test_women_and_men_for_each_language_and_the_first_is_the_normal_one():
    assert voices.VOICES.keys() == lines.LANGUAGES.keys()
    for language, some in voices.VOICES.items():
        them = voices.named(some)
        assert len(set(some)) == len(some) and some[0] == lines.LANGUAGES[language]["speaker"]
        assert len({voice["name"] for voice in them}) == len(them)
        assert {voice["man"] for voice in them} == ({True} if language == "pa" else {True, False}), "Sarvam has no woman for Punjabi"
        for speaker in some:
            assert speaker.split("_")[1] in ({"english": ("enhi", "en"), "hinglish": ("enhi",)}.get(language, (language,)))


NOVA = {"name": "", "robot": "Nova", "language": "hinglish"}


def test_a_man_says_raha_and_a_woman_says_rahi():
    text, _, who = line(NOVA, "")
    assert text.startswith("Nova बोल रही हूँ") and who == "simran_enhi_companion"
    text, _, who = line({**NOVA, "gender": "man"}, "")
    assert text.startswith("Nova बोल रहा हूँ") and who == "shubh_enhi_companion"
    assert line({**NOVA, "speaker": "sunny_enhi_customer"}, "")[0].startswith("Nova बोल रहा हूँ"), "the voice that speaks decides"
    mine = {**NOVA, "speaker": "own:0000000a", "own_voices": {"own:0000000a": "svc"}}
    assert "रही" in line(mine, "")[0] and "रहा हूँ" in line({**mine, "gender": "man"}, "")[0], "for a recorded one I say it"


def test_no_line_of_a_man_is_a_womans():
    for language in ("hi", "hinglish", "mr", "gu", "pa"):
        own = lines.LANGUAGES[language]
        for key, text in own["man"].items():
            assert text != own["lines"][key] and sorted(re.findall("{.*?}", text)) == sorted(re.findall("{.*?}", own["lines"][key]))
            fill = {"robot": "A", "task": "B", "count": 1, "length": "C"}
            assert lines.say(language, key, man=True, **fill) != lines.say(language, key, **fill)
    left = [text for key in lines.LANGUAGES["hi"]["lines"] if (text := lines.LANGUAGES["hi"]["man"].get(key) or lines.LANGUAGES["hi"]["lines"][key]) and "मैं" in text and re.search("रही|ऊँगी|ूँगी|पाई", text)]
    assert not left


def test_pace_and_feeling_go_to_sarvam(monkeypatch):
    asked = []
    monkeypatch.setattr(voices.bulbul, "speak", lambda *what, **how: asked.append((what[2], how)))
    monkeypatch.setattr(voices.clone, "speak", lambda *what, **how: asked.append((what[2], how)))
    me = {"language": "english"}
    fast = voices.speaker_of({**me, "pace": 1.3})
    assert voices.speaker_of({**me, "pace": 1.0, "emotion": "natural"}) == "simran_enhi_companion", "the lines that are already made still count"
    voices.speak("a", "en-IN", fast)
    voices.speak("a", "en-IN", voices.speaker_of({**me, "emotion": "expressive"}))
    voices.speak("a", "en-IN", voices.speaker_of({**me, "pace": 1.2, "speaker": "own:0000000a", "own_voices": {"own:0000000a": "svc"}}))
    voices.speak("a", "en-IN", voices.speaker_of({**me, "pace": 1.5, "speaker": "jarvis"}))
    assert asked == [("simran_enhi_companion", {"pace": 1.3, "temperature": 0.6}), ("simran_enhi_companion", {"pace": 1.0, "temperature": 0.85}),
                     ("svc", {"pace": 1.2}), ("girish_en_documentary", {"pace": 1.35, "temperature": 0.4})]


def test_a_mood_changes_how_she_sounds_unless_she_should_be_calm():
    how = lambda mood, **more: voices.parts(voices.speaker_of({"language": "english", **more}, mood))[1:3]
    assert how("gentle")[0] < 1 < how("happy")[0] < how("excited")[0] and how("excited")[1] > 0.6
    assert how("excited", emotion="calm") == how("", emotion="calm") and how("excited", emotion="expressive")[1] <= 1
    assert how("excited", pace=1.5)[0] <= 2


def test_if_a_recorded_man_fails_a_man_speaks(tmp_path):
    def make(text, code, who):
        if who.startswith("own:"):
            raise TimeoutError
        return who.encode()
    ada, played = speaker(tmp_path, make)
    me = {"language": "ta", "gender": "man", "pace": 1.2, "speaker": "own:0000000a", "own_voices": {"own:0000000a": "svc"}}
    ada.say("Hello", "ta-IN", voices.speaker_of(me))
    assert voices.parts(played[0].decode())[:2] == ("arun_ta_customer", 1.2)


def test_105b_knows_who_she_is():
    assert "as a man" in voices.manner({"language": "hi", "gender": "man"}) and "as a woman" in voices.manner({"language": "hinglish"})
    assert voices.manner({"language": "english"}) == "" and "calm" in voices.manner({"language": "english", "emotion": "calm"})
    assert "feel" in voices.manner({"language": "english", "emotion": "expressive"})


def test_wrong_settings_are_refused(page):
    for wrong in ({"pace": 3}, {"pace": 0.1}, {"gender": "x"}, {"emotion": "angry"}):
        assert page.put("/api/settings", json=wrong).status_code == 422
    assert page.put("/api/settings", json={"pace": 1.25, "gender": "man", "emotion": "calm"}).status_code == 200


def test_my_choice_counts_for_its_own_language_only():
    me = {"name": "", "speaker": "arun_ta_customer"}
    assert line({**me, "language": "ta"}, "")[2] == "arun_ta_customer"
    assert line({**me, "language": "te"}, "")[2] == "sravani_te_companion"
    assert line({**me, "language": "te", "speaker": "own:0000000a", "own_voices": {"own:0000000a": "svc-1", "own:0000000b": "svc-2"}}, "")[2] == "own:svc-1"
    assert line({**me, "language": "te", "speaker": "own:0000000c", "own_voices": {"own:0000000a": "svc-1"}}, "")[2] == "sravani_te_companion", "it is deleted"


def test_a_line_that_comes_in_english_has_an_english_voice(monkeypatch):
    monkeypatch.setitem(lines.LANGUAGES, "ta", {**lines.LANGUAGES["ta"], "lines": {}})
    me = {"name": "", "language": "ta", "speaker": "arun_ta_customer"}
    assert line(me, "")[1:] == ("en-IN", "simran_enhi_companion")
    assert line({**me, "speaker": "own:0000000a", "own_voices": {"own:0000000a": "svc-1"}}, "")[1:] == ("en-IN", "own:svc-1")


# --- The Jarvis style: Sarvam's own voices, slower, with a butler's words ---

BUTLER = {"name": "Yash", "language": "english", "speaker": "jarvis"}


def test_the_butler_is_polite():
    assert line(BUTLER, "DSA") == ("Pardon me, Yash. The feed is locked. DSA awaits you.", "en-IN", "jarvis")
    assert line({**BUTLER, "name": ""}, "")[0] == "Pardon me. The feed is locked. Shall we return to work?"
    assert reminder_line(BUTLER, "DSA {x}")[0] == "Pardon me, Yash. It is time for DSA {x}."
    assert nudge_line(BUTLER, "DSA", "12:40")[0] == "Pardon me, Yash. You paused DSA at 12:40. Continue?"
    text, code, who = line({**BUTLER, "language": "hinglish"}, "DSA")
    assert "रही" not in text and "DSA" in text and (code, who) == ("hi-IN", "jarvis"), "a man's voice"


def test_the_butler_speaks_english_and_hinglish_only():
    assert line({**BUTLER, "language": "ta"}, "")[2] == "nila_ta_customer"
    assert "butler" in voices.manner(BUTLER) and "butler" not in voices.manner({**BUTLER, "language": "ta"})


def test_the_butler_is_one_of_sarvams_own_voices(monkeypatch):
    asked = []
    monkeypatch.setattr(voices.bulbul, "speak", lambda *what, **how: asked.append((what[2], how["pace"])))
    voices.speak("a", "en-IN", "jarvis"), voices.speak("a", "hi-IN", "jarvis")
    assert asked == [("girish_en_documentary", 0.9), ("shubh_enhi_companion", 0.9)]


def test_the_page_offers_the_butler(page):
    some = page.get("/api/voices").json()["voices"]
    assert {language for language, them in some.items() if {"id": "jarvis", "name": "Jarvis style", "man": True} in them} == {"english", "hinglish"}
    assert page.put("/api/settings", json={"speaker": "jarvis"}).status_code == 200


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
    (SAID, True), ("I agreed that ADM will use my voice. Today", True), ("I agree that ADMA use my voices", True), ("I agree 80 may use my wise", False),
    ("I disagree that ADA may use my voice", False), ("No, I will never agree that ADA may use my voice", False), ("I agree. Today I will finish my work first, and then I use my voice", False),
    ("Um, I agree that ADA may use my voice", True), ("i agree that aida may use my voice today i will", True),
    ("I agree that ADA may not use my voice.", False), ("I don't agree that ADA may use my voice.", False), ("I agree that she can’t use my voice", False),
    ("Today I will finish my work first.", False), ("I agree.", False), ("my voice, I agree", False), ("", False), ("मैं सहमत हूँ", False)])
def test_the_sentence_must_be_heard(heard, yes):
    assert voices.agreed(heard) is yes


def test_a_voice_is_made_only_after_the_sentence(world):
    world.heard = "Today I will finish my work first."
    world.refused("didn't hear")
    assert world.sarvam.kept == {} and world.own.list() == []
    world.heard = SAID
    voice = make(world)
    assert world.own.list() == [{"id": voice, "name": "Mine", "ready": True}] and list(world.sarvam.kept) == [world.own.ids()[voice]]


# --- Several voices ---

def test_i_can_keep_several_voices(world):
    mine, friend = make(world, "  My   voice "), make(world, "Rohan")
    assert [voice["name"] for voice in world.own.list()] == ["My voice", "Rohan"] and mine != friend
    assert set(world.own.ids().values()) == set(world.sarvam.kept)
    settings = {"language": "ta", "own_voices": world.own.ids()}
    assert voices.speaker_of({**settings, "speaker": friend}) == "own:" + world.own.ids()[friend]
    world.own.delete(friend)
    assert [voice["name"] for voice in world.own.list()] == ["My voice"] and set(world.own.ids()) == {mine}
    assert voices.speaker_of({"language": "ta", "own_voices": world.own.ids(), "speaker": friend}) == "nila_ta_customer"


def test_two_voices_never_have_the_same_name(world):
    first, second = make(world, "Me"), make(world, "Rohan")
    world.sent.clear()
    for name, words in (("me", "already"), ("  ", "name")):
        with pytest.raises(Refused, match=words):
            world.own.record(name)
        with pytest.raises(Refused, match=words):
            world.own.rename(second, name)
    assert world.sent == [], "nothing is recorded or sent for a name that can't be used"
    world.own.rename(first, "ME"), world.own.rename(second, "Papa")
    assert [voice["name"] for voice in world.own.list()] == ["ME", "Papa"]
    with pytest.raises(Refused, match="gone"):
        world.own.rename("own:0000000f", "Nobody")


def test_there_is_a_limit(world):
    for n in range(voices.MOST):
        make(world, f"Voice {n}")
    with pytest.raises(Refused, match="Delete one"):
        world.own.record("One more")
    assert len(world.sarvam.kept) == voices.MOST


def test_the_one_voice_from_before_moves_into_the_list(world):
    world.store.set("own_voice", {"id": "svc-7", "name": "ADA voice 0a1b2c3d", "at": 5.0})
    world.store.set("settings", {"speaker": "own", "name": "Yash"})
    for _ in range(2):  # and only once
        own = voices.OwnVoice(world.store, service=world.sarvam)
        assert own.list() == [{"id": "own:0a1b2c3d", "name": "My voice", "ready": True}] and own.ids() == {"own:0a1b2c3d": "svc-7"}
    assert world.store.get("settings") == {"speaker": "own:0a1b2c3d", "name": "Yash"} and world.store.get("own_voice") is None


@pytest.mark.parametrize("change, words", [
    ({"press": False}, "Nothing was sent"), ({"clip": b""}, "heard nothing"), ({"clip": clip(3)}, "too short"), ({"clip": clip(9, loud=0, noise=900)}, "only noise"),
    ({"clip": microphone.NoMicrophone(2)}, "can't use the microphone"), ({"call": True}, "after your call")])
def test_nothing_leaves_the_laptop(world, change, words):
    vars(world).update(change)
    world.refused(words)
    assert world.sent == [] and world.sarvam.kept == {} and world.own.list() == []


def test_nothing_is_sent_until_i_heard_it_and_press_send(world):
    world.press = None  # the time ran out
    found = world.own.record("Mine")
    assert world.sent == [] and world.sarvam.kept == {} and 5 < found["seconds"] < 9 and found["advice"] == ""
    world.own.listen()
    world.own.make("Mine")
    assert world.sent == world.played and world.own.list()[0]["ready"], "I hear what Sarvam gets"
    for job in (world.own.listen, lambda: world.own.make("Other")):
        with pytest.raises(Refused, match="Record it first"):
            job()


def test_after_cancel_the_recording_is_gone(world):
    world.own.record("Mine")
    world.own.stop(False)
    with pytest.raises(Refused, match="Record it first"):
        world.own.make("Mine")
    assert world.sent == []


def test_a_forgotten_recording_goes_by_itself(world, monkeypatch):
    monkeypatch.setattr(voices, "KEEP_SECONDS", 0.05)
    world.own.record("Mine")
    time.sleep(0.3)
    with pytest.raises(Refused, match="Record it first"):
        world.own.listen()


def test_ada_shows_what_she_heard_and_i_can_send_it_again(world, caplog):
    world.heard = "Today the energy I have, I want to share"
    world.own.record("Mine")
    with pytest.raises(Refused, match="Today the energy I have, I want to share"):
        world.own.make("Mine")
    assert "energy" not in caplog.text and "sentence" in caplog.text, "the log says that it happened, but not my words"
    world.heard = SAID
    world.own.make("Mine")
    assert world.own.list()[0]["ready"]


@pytest.mark.parametrize("recording, words", [
    (clip(8), ""), (clip(8, noise=1500), "noise"), (clip(8, loud=60000), "too loud"), (clip(8, loud=250, noise=3), "")])
def test_advice_about_the_recording(world, recording, words):
    world.clip = recording
    advice = world.own.record("Mine")["advice"]
    assert words in advice and bool(words) == bool(advice), advice


def test_silence_before_and_after_is_cut_off(world):
    world.clip = clip(8, before=4, after=6)
    world.own.record("Mine")
    world.own.make("Mine")
    assert 8 < voices.seconds_of(world.sent[0]) < 9.2


def test_the_clip_is_never_a_file(world, tmp_path):
    make(world)
    kept = b"".join(path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
    assert b"RIFF" not in kept and b"finish my work" not in kept
    [voice] = world.store.get("own_voices")
    assert set(voice) == {"key", "id", "name", "label", "at"} and voice["name"] == f"ADA voice {voice['key']}", "Sarvam doesn't get the name that I gave it"


# --- When Sarvam doesn't answer, or says no ---

@pytest.mark.parametrize("error, words", [(No(422), "quiet room"), (No(403), "another voice"), (No(402), "credits"), (sarvam.LimitReached(), "limit"),
    (No(422, {"error": {"failed_checks": ["single_speaker"]}}), "one person"), (No(422, {"error": {"failed_checks": ["volume"]}}), "closer")])
def test_sarvam_says_no(world, error, words):
    world.sarvam.error = error
    world.refused(words)
    assert world.own.list() == []


def test_a_voice_that_came_too_late_can_still_be_deleted(world):
    world.sarvam.late = True
    world.refused("normal voice")
    [voice] = world.own.list()
    assert not voice["ready"] and world.own.ids() == {} and len(world.sarvam.kept) == 1
    world.sarvam.late = False
    other = make(world, "Another")
    world.own.delete(voice["id"])
    assert list(world.own.ids()) == [other] and len(world.sarvam.kept) == 1


def test_a_voice_that_may_still_come_is_not_called_deleted(world):
    late = {"key": "0000000a", "id": "", "name": "ADA voice 0000000a", "label": "Mine"}
    world.store.set("own_voices", [{**late, "at": time.time()}])
    with pytest.raises(Refused, match="two minutes"):
        world.own.delete("own:0000000a")
    world.store.set("own_voices", [{**late, "at": time.time() - 300}])
    world.own.delete("own:0000000a")
    assert world.own.list() == []


def test_deleting(world):
    voice = make(world)
    world.sarvam.error = TimeoutError()
    with pytest.raises(Refused, match="may still be there"):
        world.own.delete(voice)
    assert list(world.own.ids()) == [voice] and world.gone == 0, "ADA must still know what to delete"
    world.sarvam.error = None
    world.own.delete(voice)
    assert world.own.list() == [] and world.sarvam.kept == {} and world.gone == 1
    world.own.delete(voice)  # twice does no harm


def test_deleting_one_that_sarvam_no_longer_has(world):
    voice = make(world)
    world.sarvam.kept.clear()
    world.own.delete(voice)
    assert world.own.list() == []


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


def test_the_page_can_record_rename_and_delete(page, world):
    own = lambda: page.get("/api/voices").json()["own"]
    assert own() == [] and page.get("/api/voice/access").json() is True
    for wrong in ({}, {"consent": True}, {"consent": False, "name": "Me"}, {"name": "Me"}, {"consent": True, "name": "x" * 31}):
        assert page.post("/api/voice/record", json=wrong).status_code == 422
    assert world.sent == []
    assert page.post("/api/voice/play").status_code == 409 and page.post("/api/voice/make", json={"consent": True, "name": "Me"}).status_code == 409
    assert page.post("/api/voice/record", json={"consent": True, "name": "Me"}).json()["advice"] == "" and own() == []
    assert page.post("/api/voice/play").status_code == 200 and len(world.played) == 1
    assert page.post("/api/voice/make", json={"name": "Me"}).status_code == 422 and world.sent == [], "not without consent"
    assert page.post("/api/voice/make", json={"consent": True, "name": "Me"}).status_code == 200
    [voice] = own()
    assert voice["name"] == "Me" and voice["ready"]
    assert page.put("/api/settings", json={"speaker": voice["id"]}).status_code == 200
    for wrong in ("somebody", "own:", "own:svc-1", "own:0000000g", "own:0000000a0"):
        assert page.put("/api/settings", json={"speaker": wrong}).status_code == 422
    assert page.post("/api/voice/preview", json={"language": "ta", "speaker": voice["id"]}).json() == {"trouble": "ta " + voice["id"]}
    assert page.put("/api/voice/" + voice["id"], json={"name": "Yash"}).status_code == 200 and own()[0]["name"] == "Yash"
    assert page.put("/api/voice/" + voice["id"], json={"name": ""}).status_code == 409
    world.sarvam.error = TimeoutError()
    assert page.delete("/api/voice/" + voice["id"]).status_code == 409
    world.sarvam.error = None
    assert page.delete("/api/voice/" + voice["id"]).status_code == 200 and world.sarvam.kept == {} and own() == []


def test_a_backup_never_holds_the_voices(page, world):
    voice = make(world, "Rohan")
    saved = page.get("/api/backup").json()
    assert world.own.ids()[voice] not in json.dumps(saved) and "Rohan" not in json.dumps(saved)
    assert page.post("/api/backup", json=saved).status_code == 200 and list(world.own.ids()) == [voice]


@pytest.fixture
def harmless(monkeypatch):
    """Delete my data, without touching my real key or start entry"""
    from backend import credentials, startup
    order = []
    monkeypatch.setattr(credentials, "delete", lambda: order.append("key"))
    monkeypatch.setattr(startup, "turn", lambda on: None)
    return order


def test_delete_my_data_deletes_them_at_sarvam_while_there_is_still_a_key(page, world, harmless):
    make(world, "One"), make(world, "Two")
    delete, world.sarvam.delete = world.sarvam.delete, lambda voice: (harmless.append("voice"), delete(voice))
    assert page.post("/api/forget").json() == {"left": ""}
    assert harmless == ["voice", "voice", "key"] and world.sarvam.kept == {} and world.own.list() == []


def test_delete_my_data_says_if_sarvam_may_still_have_it(page, world, harmless):
    make(world)
    world.sarvam.error = TimeoutError()
    assert "may still be there" in page.post("/api/forget").json()["left"]
    assert world.own.list() == [] and harmless == ["key"]


def test_one_that_cant_be_deleted_doesnt_stop_the_others(world):
    first, second = make(world, "One"), make(world, "Two")
    stuck, delete = world.own.ids()[first], world.sarvam.delete
    def some(voice):
        if voice == stuck:
            raise TimeoutError
        delete(voice)
    world.sarvam.delete = some
    with pytest.raises(Refused):
        world.own.delete_all()
    assert list(world.own.ids()) == [first] and list(world.sarvam.kept) == [stuck]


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


def test_ada_records_one_voice_at_a_time(world):
    """Two presses at once make one voice."""
    wait, inside = threading.Event(), threading.Event()
    world.own._record = lambda enough, seconds: (inside.set(), wait.wait(5), world.own.stop(True), CLIP)[-1]
    first = threading.Thread(target=world.own.record, args=("One",))
    first.start()
    inside.wait(5)
    with pytest.raises(Refused, match="busy"):
        world.own.record("Two")
    wait.set()
    first.join(5)
    world.own.make("One")
    assert len(world.sarvam.kept) == 1
