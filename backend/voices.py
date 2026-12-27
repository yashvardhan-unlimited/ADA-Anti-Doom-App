"""Whose voice ADA has: one of Sarvam's, or one that a person recorded for her and agreed to."""
import io
import logging
import re
import secrets
import threading
import time
import wave
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

from . import lines, microphone, sarvam
from .planner.planner import Refused
from .sarvam import bulbul, clone, saaras

# The first one of each language is ADA's normal voice. Sarvam has only 3 for Bengali and Gujarati.
VOICES = {
    "english": ("simran_enhi_companion", "ishita_enhi_companion", "shalini_enhi_companion", "shubh_enhi_companion"),
    "hinglish": ("simran_enhi_companion", "ishita_enhi_companion", "shalini_enhi_companion", "sanchita_enhi_companion"),
    "hi": ("roopa_hi_companion", "suman_hi_companion", "shalini_hi_companion", "simran_hi_assistant"),
    "bn": ("roopa_bn_conversational", "arnab_bn_conversation", "bimal_bn_suspense"),
    "ta": ("nila_ta_customer", "meenakshi_ta_narration", "thenmozhi_ta_customer", "arun_ta_customer"),
    "te": ("sravani_te_companion", "kavitha_te_conversation", "pooja_te_conversation", "charan_te_companion"),
    "kn": ("chaitra_kn_conversation", "sahana_kn_customer", "spoorthi_kn_customer", "chetan_kn_conversation"),
    "ml": ("anagha_ml_companion", "nimisha_ml_companion", "midhun_ml_companion", "sreejith_ml_customer"),
    "mr": ("ishita_mr_conversational", "neha_mr_narration", "ritu_mr_narration", "mrunal_mr_narration"),
    "gu": ("pooja_gu_conversational", "bhavik_gu_conversation", "pooja_gu_customer"),
    "pa": ("harpreet_pa_narration", "anand_pa_conversation", "anand_pa_customer", "jaspal_pa_banking"),
    "or": ("rashmita_or_companion", "snigdha_or_customer", "subhashree_or_customer", "niranjan_or_companion")}
MARK = "own:"           # before a recorded voice. In my settings its own key follows, and where ADA speaks its id at Sarvam
SPEAKERS = ("", "own", *dict.fromkeys(speaker for some in VOICES.values() for speaker in some))  # "own": in backups of the first version
Speaker = Literal[SPEAKERS] | Annotated[str, Field(pattern=r"^own:[0-9a-f]{8}$")]
MOST = 20               # recorded voices

SENTENCE = "I agree that ADA may use my voice."
PASSAGE = "Today I will finish my work first. Then I can rest, watch something good, and sleep on time. One task, then the next, and the day is mine."
SECONDS = 28            # Saaras takes at most 30
SHORTEST = 5            # Sarvam needs this much
STILL_MAKING = 120      # seconds in which a voice can still appear at Sarvam after ADA gave up


def named(speakers):
    """[{"id", "name"}], with "Pooja 2" for a second Pooja"""
    names = [speaker.partition("_")[0].title() for speaker in speakers]
    return [{"id": speaker, "name": name + (f" {names[:n + 1].count(name)}" if name in names[:n] else "")}
            for n, (speaker, name) in enumerate(zip(speakers, names))]


def speaker_of(settings):
    """Who speaks, for these settings. My choice counts only for its own language, and a recorded voice for all of them."""
    language, chosen = settings["language"], settings.get("speaker", "")
    recorded = settings.get("own_voices", {}).get(chosen)
    if recorded:
        return MARK + recorded
    return chosen if chosen in VOICES.get(language, ()) else lines.LANGUAGES[language]["speaker"]


def normal(language_code):
    """ADA's own voice for this language"""
    return next(language["speaker"] for language in lines.LANGUAGES.values() if language["code"] == language_code)


def speak(text, language_code, speaker):
    if speaker.startswith(MARK):
        return clone.speak(text, language_code, speaker.removeprefix(MARK))
    return bulbul.speak(text, language_code, speaker)


def agreed(heard):
    """Did the person say the sentence?"""
    words = " ".join(re.findall(r"[a-z']+", heard.lower().replace("’", "'")))
    found = re.search(r"\bi agree\b(.{0,40}?)\bmy voice\b", words)
    return bool(found) and not re.search(r"\b(not|never|cannot|no)\b|n't\b", found[1])


def seconds_of(clip):
    with wave.open(io.BytesIO(clip)) as file:
        return file.getnframes() / file.getframerate()


class OwnVoice:
    """The recorded voices. A clip is only in memory. Kept for each: its id at Sarvam (or "" if ADA doesn't know how it ended), and my name for it."""
    def __init__(self, store, in_call=lambda: False, quiet=lambda: None, on_gone=lambda: None, record=microphone.record,
                 hear=saaras.transcribe, service=clone, key=sarvam.read_key):
        """quiet() stops ADA's own voice. on_gone() deletes the files that were spoken with a recorded one."""
        self.store, self.in_call, self.quiet, self.on_gone = store, in_call, quiet, on_gone
        self._record, self.hear, self.service, self.key = record, hear, service, key
        self.lock = threading.Lock()      # one recording or deletion at a time
        self.writing = threading.Lock()   # the list
        self.enough, self.send, self.recording = threading.Event(), False, False
        self.asked = ("", False)  # (the key, may it clone voices?)
        self._move_old()

    def _move_old(self):
        """The first version kept only one voice."""
        old = self.store.get("own_voice")
        if old:
            key = old["name"].split()[-1]
            self._write([*self._kept(), {**old, "key": key, "label": "My voice"}])
            settings = self.store.get("settings", {})
            if settings.get("speaker") == "own":
                self.store.set("settings", {**settings, "speaker": MARK + key})
            self.store.set("own_voice", None)

    def _kept(self):
        return self.store.get("own_voices") or []

    def _write(self, some):
        self.store.set("own_voices", some)

    def _put(self, voice):
        """Add this voice, or change it."""
        with self.writing:
            some = self._kept()
            place = next((n for n, one in enumerate(some) if one["key"] == voice["key"]), len(some))
            self._write([*some[:place], {**(some[place] if some[place:] else {}), **voice}, *some[place + 1:]])

    def _drop(self, key):
        with self.writing:
            self._write([one for one in self._kept() if one["key"] != key])

    def list(self):
        """For the page. ready: ADA can speak with it."""
        return [{"id": MARK + voice["key"], "name": voice["label"], "ready": bool(voice["id"])} for voice in self._kept()]

    def ids(self):
        """{how my settings call it: its id at Sarvam}"""
        return {MARK + voice["key"]: voice["id"] for voice in self._kept() if voice["id"]}

    def _label(self, name, key=""):
        """The name as it will be kept. Raises Refused if it can't be used."""
        name = " ".join(name.split())
        if not name:
            raise Refused("Give the voice a name first.")
        if any(voice["label"].casefold() == name.casefold() and voice["key"] != key for voice in self._kept()):
            raise Refused(f"You already have a voice called “{name}”.")
        return name

    def rename(self, voice, name):
        key = voice.removeprefix(MARK)
        if not any(one["key"] == key for one in self._kept()):
            raise Refused("This voice is gone.")
        self._put({"key": key, "label": self._label(name, key)})

    def allowed(self):
        """Can my key use this? Sarvam is asked once, and again after I change the key."""
        key = self.key()
        if self.asked[0] != key:
            try:
                self.service.look()
                self.asked = (key, True)
            except Exception as error:
                if getattr(error, "status_code", None) not in (401, 403):
                    return False  # no key, no internet or no credits: ask again later
                self.asked = (key, False)
        return bool(key) and self.asked[1]

    def record(self, name):
        """Listens until I press Send, and makes one more voice. Raises Refused with the reason if there is none."""
        if not self.lock.acquire(blocking=False):
            raise Refused("ADA is still busy with the last recording.")
        try:
            label = self._label(name)
            if len(self._kept()) >= MOST:
                raise Refused(f"You have {MOST} voices. Delete one first.")
            if self.in_call():
                raise Refused("Another app uses the microphone. Try again after your call.")
            self.quiet()
            self.enough, self.send, self.recording = threading.Event(), False, True
            try:
                clip = self._record(self.enough, SECONDS)
            except microphone.NoMicrophone:
                raise Refused("ADA can't use the microphone. Check it in Windows Settings, under Privacy and security.")
            finally:
                self.recording = False
            if not self.send:
                raise Refused("Nothing was sent. The recording is gone.")
            if not clip:
                raise Refused("ADA heard nothing. Nothing was sent.")
            if seconds_of(clip) < SHORTEST:
                raise Refused("That was too short. Read all of the text. Nothing was sent.")
            self._make(clip, label)
        finally:
            self.lock.release()

    def _make(self, clip, label):
        try:
            heard = self.hear(clip, "audio/wav")
        except Exception as error:
            raise Refused(self._why(error))
        if not agreed(heard):
            raise Refused(f"ADA didn't hear “{SENTENCE}”, so she made no voice. Read that sentence first.")
        key = secrets.token_hex(4)
        name = f"ADA voice {key}"  # Sarvam doesn't get the name that I gave it
        self._put({"key": key, "id": "", "name": name, "label": label, "at": time.time()})  # so that it can be deleted, whatever happens now
        try:
            voice = self.service.create(clip, name)
        except Exception as error:
            if isinstance(error, sarvam.NoKey) or 400 <= (getattr(error, "status_code", None) or 0) < 500:
                self._drop(key)  # Sarvam said no, so there is none
            raise Refused(self._why(error))
        self._put({"key": key, "id": voice})

    @staticmethod
    def _why(error):
        logging.warning("Voice cloning: %s", sarvam.describe(error))
        status = getattr(error, "status_code", None)
        if status == 422:
            return "Sarvam couldn't use this recording. Try again in a quiet room, and closer to the microphone."
        if status == 403:
            return "Sarvam doesn't let your key make another voice. ADA keeps her normal voice."
        return f"{sarvam.refusal(error)} ADA keeps her normal voice."

    def stop(self, send):
        self.send = send
        self.enough.set()

    def delete_all(self):
        """Raises Refused if one of them is still there, but tries all of them."""
        trouble = None
        for voice in self.list():
            try:
                self.delete(voice["id"])
            except Refused as why:
                trouble = why
        if trouble:
            raise trouble

    def delete(self, voice):
        """At Sarvam first, and then here. Raises Refused if Sarvam may still have it, and then ADA still knows it."""
        self.stop(False)
        if not self.lock.acquire(timeout=3):
            raise Refused("ADA is still making the voice. Try again in a minute.")
        try:
            kept = next((one for one in self._kept() if MARK + one["key"] == voice), None)
            if not kept:
                return
            try:
                found = [kept["id"]] if kept["id"] else self.service.find(kept["name"])
                if not found and time.time() - kept["at"] < STILL_MAKING:
                    raise Refused("Sarvam may still be making the voice. Try again in two minutes.")
                for one in found:
                    self.service.delete(one)
            except Refused:
                raise
            except Exception as error:
                if getattr(error, "status_code", None) != 404:  # 404: Sarvam doesn't have it any more
                    logging.warning("Voice deletion: %s", sarvam.describe(error))
                    raise Refused("Sarvam couldn't delete the voice just now, so it may still be there. Try again later.")
            self._drop(kept["key"])
            self.on_gone()
        finally:
            self.lock.release()


class Named(BaseModel):
    name: str = Field(max_length=30)


class Consent(Named):
    consent: Literal[True]


class Stop(BaseModel):
    send: bool


class Preview(BaseModel):
    language: Literal[tuple(lines.LANGUAGES)]
    speaker: Speaker


def add_routes(app, own, preview):
    """preview(language, speaker) speaks one line, and returns why I heard nothing, or \"\"."""
    def tried(job, *args):
        try:
            return job(*args)
        except Refused as why:
            raise HTTPException(409, str(why))

    @app.get("/api/voices")
    def all_voices():
        return {"voices": {language: named(some) for language, some in VOICES.items()}, "own": own.list(),
                "sentence": SENTENCE, "passage": PASSAGE, "seconds": SECONDS}

    @app.get("/api/voice/access")
    def access():
        return own.allowed()

    @app.post("/api/voice/preview")
    def listen(what: Preview):
        return {"trouble": preview(what.language, what.speaker)}

    @app.post("/api/voice/record")
    def record(consent: Consent):
        """Answers when the voice is made. No file can be sent here: ADA only takes what she records herself."""
        tried(own.record, consent.name)

    @app.post("/api/voice/stop")
    def stop(how: Stop):
        own.stop(how.send)

    @app.put("/api/voice/{voice}")
    def rename(voice: str, named: Named):
        tried(own.rename, voice, named.name)

    @app.delete("/api/voice/{voice}")
    def delete(voice: str):
        tried(own.delete, voice)
