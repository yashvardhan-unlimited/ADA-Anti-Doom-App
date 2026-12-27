"""Whose voice ADA has: one of Sarvam's, or one that a person recorded for her and agreed to."""
import array
import contextlib
import difflib
import functools
import io
import logging
import math
import re
import secrets
import threading
import time
import wave
import winsound
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

from . import lines, microphone, sarvam
from .planner.planner import Refused
from .sarvam import bulbul, clone, saaras

# The first one of each language is ADA's normal voice. Women first, then men. Sarvam has no woman for Punjabi, and few men for some
VOICES = {
    "english": ("simran_enhi_companion", "ishita_enhi_companion", "shalini_enhi_companion", "shubh_enhi_companion", "sunny_enhi_customer", "girish_en_documentary"),
    "hinglish": ("simran_enhi_companion", "ishita_enhi_companion", "shalini_enhi_companion", "sanchita_enhi_companion", "shubh_enhi_companion", "sunny_enhi_customer"),
    "hi": ("roopa_hi_companion", "suman_hi_companion", "shalini_hi_companion", "simran_hi_assistant", "kabir_hi_conversational", "rahul_hi_conversational", "ratan_hi_latenight_warm"),
    "bn": ("roopa_bn_conversational", "arnab_bn_conversation", "bimal_bn_suspense"),
    "ta": ("nila_ta_customer", "meenakshi_ta_narration", "thenmozhi_ta_customer", "arun_ta_customer", "vijay_ta_narration"),
    "te": ("sravani_te_companion", "kavitha_te_conversation", "pooja_te_conversation", "charan_te_companion", "tarun_te_narration"),
    "kn": ("chaitra_kn_conversation", "sahana_kn_customer", "spoorthi_kn_customer", "chetan_kn_conversation"),
    "ml": ("anagha_ml_companion", "nimisha_ml_companion", "midhun_ml_companion", "sreejith_ml_customer"),
    "mr": ("ishita_mr_conversational", "neha_mr_narration", "ritu_mr_narration", "mrunal_mr_narration", "nilesh_mr_conversation", "soham_mr_narration", "mukul_mr_stories"),
    "gu": ("pooja_gu_conversational", "pooja_gu_customer", "bhavik_gu_conversation"),
    "pa": ("harpreet_pa_narration", "anand_pa_conversation", "anand_pa_customer", "jaspal_pa_banking"),
    "or": ("rashmita_or_companion", "snigdha_or_customer", "subhashree_or_customer", "niranjan_or_companion")}
# By their names, and by how deep they are: Sarvam doesn't say it. Harpreet can be either, and this one is as deep as a man
MEN = {"shubh", "sunny", "girish", "kabir", "rahul", "ratan", "arnab", "bimal", "arun", "vijay", "charan", "tarun", "chetan", "midhun", "sreejith",
       "nilesh", "soham", "mukul", "bhavik", "harpreet", "anand", "jaspal", "niranjan"}
EMOTIONS = {"calm": 0.3, "natural": 0.6, "expressive": 0.85}  # Sarvam's "temperature": how lively it speaks
MOODS = {"happy": (1.05, 0.2), "excited": (1.12, 0.3), "gentle": (0.9, -0.1), "serious": (0.95, -0.2)}  # of one answer: pace, and more or less lively
NORMAL = (1.0, 0.6)     # pace and liveliness, if nothing else is asked for
# "Jarvis style": two of Sarvam's own voices, slower and calmer, with a butler's words. It copies no actor and no line from a film
JARVIS = "jarvis"
JARVIS_VOICES = {"en-IN": "girish_en_documentary", "hi-IN": "shubh_enhi_companion"}
JARVIS_LINES = {  # instead of ADA's own. Her Hindi ones are a woman's
    "english": {"say.lock": "The feed is locked. Shall we return to work?", "say.lock_task": "The feed is locked. {task} awaits you.", "say.reminder": "It is time for {task}."},
    "hinglish": {"say.lock": "Shorts अभी के लिए बंद है। अब काम पर लौटें?", "say.lock_task": "Shorts अभी के लिए बंद है। {task} आपका इंतज़ार कर रहा है।"}}
JARVIS_MANNER = (", in the manner of a calm, formal butler with dry wit: courteous, exact and brief. Never say sir or madam. "
                 "Never claim to be a character from a film")
MARK = "own:"           # before a recorded voice. In my settings its own key follows, and where ADA speaks its id at Sarvam
SPEAKERS = ("", "own", JARVIS, *dict.fromkeys(speaker for some in VOICES.values() for speaker in some))  # "own": in backups of the first version
Speaker = Literal[SPEAKERS] | Annotated[str, Field(pattern=r"^own:[0-9a-f]{8}$")]
MOST = 20               # recorded voices

SENTENCE = "I agree that ADA may use my voice."
PASSAGE = "Today I will finish my work first. Then I can rest, watch something good, and sleep on time. One task, then the next, and the day is mine."
SECONDS = 28            # Saaras takes at most 30
SHORTEST = 5            # Sarvam needs this much
SPOKEN = 4              # and this much of it spoken, without the pauses
RATE = 24000            # samples per second. More doesn't make the voice better, says Sarvam
NOISY = 14              # decibels between words and pauses. Below this, Sarvam misunderstands words
KEEP_SECONDS = 600      # a recording that I neither send nor cancel
# What Sarvam finds wrong with a recording -> what to do about it
FAILED = {"single_speaker": "Sarvam hears more than one person. Only one may speak.", "clipping": "It is too loud. Move away from the microphone a little.",
          "volume": "It is too quiet. Move closer to the microphone.", "snr": "There is too much noise. Try a quiet room.",
          "duration": "There is too little speech in it. Read all of the text.", "speech_ratio": "There is too little speech in it. Read without long pauses."}
STILL_MAKING = 120      # seconds in which a voice can still appear at Sarvam after ADA gave up


def named(speakers):
    """[{"id", "name"}], with "Pooja 2" for a second Pooja"""
    names = [speaker.partition("_")[0].title() for speaker in speakers]
    return [{"id": speaker, "name": name + (f" {names[:n + 1].count(name)}" if name in names[:n] else ""), "man": _man(speaker)}
            for n, (speaker, name) in enumerate(zip(speakers, names))]


def _man(speaker):
    return speaker == JARVIS or speaker.partition("_")[0] in MEN


def _first(language, man):
    """ADA's own voice for this language: a man or a woman, if Sarvam has one"""
    return next((speaker for speaker in VOICES[language] if _man(speaker) == man), VOICES[language][0])


def who(settings):
    """Whose voice it is, for these settings. My choice counts only for its own language, and a recorded voice for all of them."""
    language, chosen = settings["language"], settings.get("speaker", "")
    recorded = settings.get("own_voices", {}).get(chosen)
    if recorded:
        return MARK + recorded
    if chosen in VOICES[language] or chosen == JARVIS and language in JARVIS_LINES:
        return chosen
    return _first(language, settings.get("gender") == "man")


def is_man(settings):
    """Does ADA say "bol raha hoon"? The voice that speaks decides. For a recorded one, I do."""
    chosen = settings.get("speaker", "")
    return settings.get("gender") == "man" if chosen.startswith(MARK) and chosen in settings.get("own_voices", {chosen: ""}) else _man(who(settings))


def speaker_of(settings, mood=""):
    """Who speaks and how, in one text: who@pace@liveliness@man. Only who, if the rest is normal, so that lines which are already made still count."""
    faster, livelier = MOODS.get(mood, (1, 0)) if settings.get("emotion") != "calm" else (1, 0)
    pace = round(min(2, settings.get("pace", 1) * faster), 2)
    lively = round(min(1, EMOTIONS[settings.get("emotion", "natural")] + livelier), 2)
    speaker, man = who(settings), is_man(settings)
    return speaker if (pace, lively) == NORMAL and not (man and speaker.startswith(MARK)) else f"{speaker}@{pace}@{lively}@{'man' if man else ''}"


def parts(speaker):
    """(who, pace, liveliness, is it a man?) of what speaker_of() made"""
    who, *how = speaker.split("@")
    return (who, float(how[0]), float(how[1]), how[2] == "man") if how else (who, *NORMAL, _man(who))


def manner(settings):
    """How 105B should talk, to fit the voice. It goes after the name of the language."""
    return ((f", speaking of yourself as a {'man' if is_man(settings) else 'woman'}" if settings["language"] != lines.ENGLISH else "")
            + (JARVIS_MANNER if who(settings) == JARVIS else "")
            + {"calm": ". Stay calm and even", "expressive": ". Let what you feel show in your words: joy, surprise, sympathy"}.get(settings.get("emotion"), ""))


def normal(language_code, speaker=""):
    """ADA's own voice for this language, when a recorded one fails: a man for a man, and as fast as that one"""
    _, *how, man = parts(speaker)
    own = _first(next(name for name, language in lines.LANGUAGES.items() if language["code"] == language_code), man)
    return own if tuple(how) == NORMAL else f"{own}@{how[0]}@{how[1]}@"


def speak(text, language_code, speaker):
    who, pace, lively, _ = parts(speaker)
    if who.startswith(MARK):
        return clone.speak(text, language_code, who.removeprefix(MARK), **({"pace": pace} if pace != 1 else {}))
    if who == JARVIS:
        return bulbul.speak(text, language_code, JARVIS_VOICES[language_code], pace=round(max(0.5, pace * 0.9), 2), temperature=round(max(0.1, lively - 0.2), 2))
    return bulbul.speak(text, language_code, who, **({"pace": pace, "temperature": lively} if (pace, lively) != NORMAL else {}))


def agreed(heard):
    """Did the person say the sentence?"""
    words = " ".join(re.findall(r"[a-z']+", heard.lower().replace("’", "'")))
    words = words.split()
    close = lambda word, meant: difflib.SequenceMatcher(None, word, meant).ratio() >= 0.8  # "agreed", "voices"
    for n, word in enumerate(words):
        if close(word, "agree") and not word.startswith("dis"):
            for end in range(n + 2, min(n + 10, len(words))):
                if words[end - 1] == "my" and close(words[end], "voice"):
                    said = words[max(0, n - 4):end]
                    return not any(other in ("not", "never", "cannot", "no") or other.endswith("n't") for other in said)
    return False


def seconds_of(clip):
    with wave.open(io.BytesIO(clip)) as file:
        return file.getnframes() / file.getframerate()


def examine(clip):
    """(the recording without the silence around it, seconds of speech, advice). Raises Refused if nobody speaks."""
    with wave.open(io.BytesIO(clip)) as file:
        rate, samples = file.getframerate(), array.array("h", file.readframes(file.getnframes()))
    size = rate // 33  # 30 ms
    parts = [samples[n:n + size] for n in range(0, len(samples) - size + 1, size)]
    loud = [20 * math.log10(max(1, math.sqrt(sum(x * x for x in part) / size))) for part in parts]
    ranked = sorted(loud)
    quiet, words = (ranked[len(ranked) // 10], ranked[len(ranked) * 9 // 10]) if ranked else (0, 0)
    if words - quiet < 5:
        raise Refused("ADA heard only noise. Check that this is the right microphone, and move closer. Nothing was sent.")
    spoken = [n for n, level in enumerate(loud) if level > (quiet + words) / 2]
    around = 10  # parts to leave on both sides
    kept = samples[max(0, spoken[0] - around) * size:(spoken[-1] + 1 + around) * size]
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", None))
        out.writeframes(kept.tobytes())
    advice = ""
    if sum(abs(x) > 32000 for x in kept) > len(kept) / 100:
        advice = "It is too loud, so it crackles. Move away from the microphone a little and record it again."
    elif words - quiet < NOISY:
        advice = "There is a lot of noise in it. A fan or a big room does that. Move closer to the microphone and record it again."
    return file.getvalue(), len(spoken) * size / rate, advice


class OwnVoice:
    """The recorded voices. A clip is only in memory. Kept for each: its id at Sarvam (or "" if ADA doesn't know how it ended), and my name for it."""
    def __init__(self, store, in_call=lambda: False, quiet=lambda: None, on_gone=lambda: None, record=functools.partial(microphone.record, rate=RATE),
                 hear=functools.partial(saaras.transcribe, language_code=clone.LANGUAGE, keyterms=["ADA"]), service=clone, key=sarvam.read_key,
                 play=lambda clip: winsound.PlaySound(clip, winsound.SND_MEMORY)):
        """quiet() stops ADA's own voice. on_gone() deletes the files that were spoken with a recorded one."""
        self.store, self.in_call, self.quiet, self.on_gone = store, in_call, quiet, on_gone
        self._record, self.hear, self.service, self.key, self.play = record, hear, service, key, play
        self.lock = threading.Lock()      # one recording or deletion at a time
        self.writing = threading.Lock()   # the list
        self.enough, self.dropped, self.recording = threading.Event(), False, False
        self.clip = None  # recorded, and not sent yet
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
        """Listens until I press Done. Nothing is sent yet. Returns {"seconds", "advice"}, or raises Refused with the reason."""
        with self._alone():
            self._label(name)
            if len(self._kept()) >= MOST:
                raise Refused(f"You have {MOST} voices. Delete one first.")
            if self.in_call():
                raise Refused("Another app uses the microphone. Try again after your call.")
            self.quiet()
            self.clip = None
            self.enough, self.dropped, self.recording = threading.Event(), False, True
            try:
                clip = self._record(self.enough, SECONDS)
            except microphone.NoMicrophone:
                raise Refused("ADA can't use the microphone. Check it in Windows Settings, under Privacy and security.")
            finally:
                self.recording = False
            if self.dropped:
                raise Refused("Nothing was sent. The recording is gone.")
            if not clip:
                raise Refused("ADA heard nothing. Nothing was sent.")
            clip, spoken, advice = examine(clip)
            if seconds_of(clip) < SHORTEST or spoken < SPOKEN:
                raise Refused("That was too short. Read all of the text. Nothing was sent.")
            self.clip = clip
            timer = threading.Timer(KEEP_SECONDS, lambda: self._forget(clip))
            timer.daemon = True
            timer.start()
            return {"seconds": round(seconds_of(clip), 1), "advice": advice}

    @contextlib.contextmanager
    def _alone(self):
        if not self.lock.acquire(blocking=False):
            raise Refused("ADA is still busy with the last recording.")
        try:
            yield
        finally:
            self.lock.release()

    def _forget(self, clip):
        if self.clip is clip:
            self.clip = None

    def _recorded(self):
        if not self.clip:
            raise Refused("Record it first.")
        return self.clip

    def listen(self):
        """Plays the recording, as Sarvam would get it."""
        clip = self._recorded()
        self.quiet()
        try:
            self.play(clip)
        except RuntimeError:
            raise Refused("Windows couldn't play it. Check your speakers.")

    def make(self, name):
        """Sends the recording and makes the voice. If that fails, the recording stays, so that I can listen to it or try again."""
        with self._alone():
            clip, label = self._recorded(), self._label(name)
            self._make(clip, label)
            self.clip = None

    def _make(self, clip, label):
        try:
            heard = self.hear(clip, "audio/wav")
        except Exception as error:
            raise Refused(self._why(error))
        if not agreed(heard):
            logging.warning("Voice cloning: the sentence wasn't in the %d words of the recording", len(heard.split()))
            raise Refused(f"ADA made no voice, because she didn't hear “{SENTENCE}” in it. " + (f"She understood: “{heard[:160]}”. " if heard else "She understood nothing. ") +
                          "Press ▶ to check the recording, or record it again closer to the microphone.")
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
        status, body = getattr(error, "status_code", None), str(getattr(error, "body", ""))
        failed = [name for name in FAILED if name in body] if status == 422 else []
        logging.warning("Voice cloning: %s %s", sarvam.describe(error), " ".join(failed))
        if failed:
            return f"Sarvam couldn't use this recording. {FAILED[failed[0]]}"
        if status == 422:
            return "Sarvam couldn't use this recording. Try again in a quiet room, and closer to the microphone."
        if status == 403:
            return "Sarvam doesn't let your key make another voice. ADA keeps her normal voice."
        return f"{sarvam.refusal(error)} ADA keeps her normal voice."

    def stop(self, keep):
        """I have read it (keep), or I don't want it any more."""
        if not keep:
            self.dropped, self.clip = True, None
        self.enough.set()

    def delete_all(self):
        """Raises Refused if one of them is still there, but tries all of them."""
        self.stop(False)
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
    keep: bool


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
        return {"voices": {language: named(some) + [{"id": JARVIS, "name": "Jarvis style", "man": True}] * (language in JARVIS_LINES)
                           for language, some in VOICES.items()}, "own": own.list(),
                "sentence": SENTENCE, "passage": PASSAGE, "seconds": SECONDS}

    @app.get("/api/voice/access")
    def access():
        return own.allowed()

    @app.post("/api/voice/preview")
    def listen(what: Preview):
        return {"trouble": preview(what.language, what.speaker)}

    @app.post("/api/voice/record")
    def record(consent: Consent):
        """Answers when the recording is over. No file can be sent here: ADA only takes what she records herself."""
        return tried(own.record, consent.name)

    @app.post("/api/voice/play")
    def play():
        tried(own.listen)

    @app.post("/api/voice/make")
    def make(consent: Consent):
        """Sends the recording to Sarvam, and answers when the voice is made."""
        tried(own.make, consent.name)

    @app.post("/api/voice/stop")
    def stop(how: Stop):
        own.stop(how.keep)

    @app.put("/api/voice/{voice}")
    def rename(voice: str, named: Named):
        tried(own.rename, voice, named.name)

    @app.delete("/api/voice/{voice}")
    def delete(voice: str):
        tried(own.delete, voice)
