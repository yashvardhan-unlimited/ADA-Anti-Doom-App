"""ADA's spoken lines. Each different line is made once and kept as a file, so repeats are instant and free."""
import ctypes
import hashlib
import logging
import shutil
import threading
import time
import wave
import winreg
import winsound
from pathlib import Path

from . import background, lines, sarvam, voices
from .guard import SPARE, STOP
from .planner.rearrange import clock as when
from .sarvam import bulbul

TOO_LATE_SECONDS = 15
MIC_USE = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
SCREEN_USE = MIC_USE.replace("microphone", "graphicsCaptureWithoutBorder")  # who takes pictures of the screen, such as Chrome while I share it
RECORDERS = ("obs64.exe", "obs32.exe", "screensketch", "clipchamp", "gamingoverlay", "gamebar")  # recording is no call


kernel32 = ctypes.WinDLL("kernel32")
kernel32.GetTickCount64.restype = ctypes.c_ulonglong


def _since_boot(filetime):
    """Was this after Windows started? Windows counts in 100 ns since 1601."""
    return filetime / 10**7 - 11644473600 > time.time() - kernel32.GetTickCount64() / 1000 - 60


def _own_name():
    """This program as Windows writes it in that list."""
    path = ctypes.create_unicode_buffer(1024)
    kernel32.GetModuleFileNameW(None, path, 1024)
    return path.value.replace("\\", "#").lower()


OWN = _own_name()  # while I talk to ADA, she isn't in a call


def mic_in_use(root=MIC_USE):
    """Is any other app using the microphone now, as in a call? With SCREEN_USE: does any app share my screen?

    Windows' own list isn't kept up to date everywhere: on build 26300 it was months old. So ADA asks the sound system too."""
    if root == MIC_USE:
        try:
            if any(not any(app in name for app in RECORDERS) for name in _sound_system()):
                return True
        except Exception as error:
            logging.debug("the sound system: %s", type(error).__name__)
    return _in_list(root)


def _sound_system():
    """The other programs that hear the microphone at this moment."""
    from . import windows  # here, because importing it already starts COM in this thread
    windows.start_com()
    return windows.listeners()


def _in_list(root):
    """Windows notes for each app when it stopped: 0 = not yet.

    After a power cut the 0 stays, so an older start doesn't count.
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, root) as key:
            count = winreg.QueryInfoKey(key)[0]
            names = [name for name in (winreg.EnumKey(key, n) for n in range(count)) if name.lower() != OWN and not any(app in name.lower() for app in RECORDERS)]
            try:
                stopped, started = (winreg.QueryValueEx(key, f"LastUsedTime{what}")[0] for what in ("Stop", "Start"))
                if stopped == 0 and _since_boot(started):
                    return True
            except OSError:
                pass  # a folder of apps, or an app that never used it
    except OSError:
        return False
    return any(_in_list(rf"{root}\{name}") for name in names)


def _spoken(settings, key, **blanks):
    """(what ADA says, its language code, whose voice)"""
    language = settings["language"]
    if not lines.LANGUAGES[language]["lines"].get(key):  # it comes in English, so an English voice says it
        settings = {**settings, "language": lines.ENGLISH}
    hello, said = f"{settings['name']}, " if settings["name"] else "", None
    if voices.who(settings) == voices.JARVIS:
        hello, said = _pardon(settings), voices.JARVIS_LINES[settings["language"]].get(key)
    said = said.format(**blanks) if said else lines.ended(language, lines.say(language, key, voices.is_man(settings), **blanks))
    return hello + said, lines.LANGUAGES[settings["language"]]["code"], voices.speaker_of(settings)


def _pardon(settings):
    return f"Pardon me, {settings['name']}. " if settings["name"] else "Pardon me. "


def line(settings, task):
    """What ADA says when the feed locks."""
    me = settings.get("robot") or "ADA"
    return _spoken(settings, "say.lock_task", robot=me, task=short(task)) if task else _spoken(settings, "say.lock", robot=me)


def paused_line(language, task, position):
    """You paused this. position = "12:40", or "" if it isn't known."""
    key = ("paused.task" if task else "paused.video") + ("_at" if position else "")
    return lines.say(language, key, task=short(task), position=position)


def nudge_line(settings, task, position):
    """What ADA says when I paused a study video and drifted."""
    language = settings["language"]
    _, code, speaker = _spoken(settings, "paused.video")
    text = f"{paused_line(language, task, position)} {lines.say(language, 'say.continue')}"
    if voices.who(settings) == voices.JARVIS:
        text = _pardon(settings) + text
    elif settings["name"]:
        text = f"{settings['name']}, {'y' + text[1:] if text.startswith('You ') else text}"
    return text, code, speaker


def reminder_line(settings, title):
    """What ADA says when an important task starts."""
    return _spoken(settings, "say.reminder", task=short(title))


def change_line(settings, change):
    """What ADA says after rearranging. change = ("moved", "shortened" or "dropped", title, "8 PM")"""
    kind, title, at = change
    key = "change.moved" if kind == "moved" else f"say.{kind}"
    return _spoken(settings, key, task=short(title), time=lines.moment(settings["language"], at))


def guard_line(settings, advice):
    """What the Guard says. advice: from guard.py"""
    language, task = settings["language"], short(advice.title)
    if advice.kind == SPARE:
        return _spoken(settings, "spare.title", task=task)
    if advice.kind == STOP:
        return _spoken(settings, "stop.title", task=task, time=lines.moment(language, when(advice.at)))
    text, code, speaker = _spoken(settings, "limit.title", length=lines.length(language, advice.seconds), what=lines.kind(language, advice.what))
    if task:
        text = f"{text} {lines.say(language, 'say.left', task=task)}"
    return text, code, speaker


def short(title, most=60):
    """A long title without its end, so that ADA doesn't talk for ages."""
    return title if len(title) <= most else title[:most].rsplit(" ", 1)[0]


def play_file(path):
    """Returns when the line has been spoken."""
    winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_NODEFAULT)


def play_until(path, hushed):
    """Returns when the line has been spoken, or at once when I interrupt it."""
    with wave.open(str(path)) as file:
        seconds = file.getnframes() / file.getframerate()
    winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_NODEFAULT | winsound.SND_ASYNC)
    if hushed.wait(seconds + 0.2):  # an alarm that began meanwhile goes on, because then nobody hushes her
        winsound.PlaySound(None, 0)


class Voice:
    def __init__(self, folder, make=voices.speak, play=play_file, run=background.run, in_call=mic_in_use, play_until=play_until):
        self.folder, self.make, self.play, self.run, self.in_call = Path(folder), make, play, run, in_call
        self.play_until, self.hushed = play_until, threading.Event()
        self.lock = threading.Lock()      # so the same line is never made twice at once
        self.speaking = threading.Lock()  # one line after the other
        self.playing = ""                 # the words that are being spoken right now, for the robot
        self.trouble = ""                 # why the last line couldn't be made or played, for the Health section

    def prepare(self, text, language_code, speaker=bulbul.SPEAKER):
        """Make the audio now, so that it can start at once later."""
        self.run(self._file, text, language_code, speaker)

    def say(self, text, language_code, speaker=bulbul.SPEAKER):
        self.run(self._say, text, language_code, speaker)

    def tell(self, text, language_code, speaker=bulbul.SPEAKER):
        """Say an answer. Returns when it is spoken or hushed. It isn't kept: nobody says the same thing twice."""
        hushed = self.hushed = threading.Event()
        path = self.folder / "answer.wav"
        audio = self._audio(text, language_code, speaker)
        if not audio and speaker.startswith(voices.MARK):
            audio = self._audio(text, language_code, voices.normal(language_code, speaker))
        if not audio:
            return
        with self.speaking:
            if hushed.is_set() or self.in_call():
                return
            try:
                self.folder.mkdir(parents=True, exist_ok=True)
                path.write_bytes(audio)
                self.playing = text
                self.play_until(path, hushed)
            except (RuntimeError, wave.Error):
                self.trouble = "Windows couldn't play ADA's voice. Check your speakers."
            finally:
                self.playing = ""
                path.unlink(missing_ok=True)

    def hush(self):
        """I interrupt her."""
        self.hushed.set()

    def preview(self, text, language_code, speaker):
        """Say it now, because I pressed Listen. Returns why I didn't hear this voice, or \"\"."""
        self.trouble = ""
        if self.in_call():
            return "ADA stays quiet while you are in a call or an alarm rings."
        try:
            said = self._say(text, language_code, speaker)
        except RuntimeError:
            return self.trouble
        return self.trouble or ("" if said else "ADA has no Sarvam key, or today's limit for Sarvam calls is reached.")

    def forget(self):
        """Delete every spoken line."""
        with self.lock:
            shutil.rmtree(self.folder, ignore_errors=True)

    def _say(self, text, language_code, speaker):
        asked = time.monotonic()
        path = self._file(text, language_code, speaker)
        if path:
            with self.speaking:
                # A line that had to wait too long is about something old, and nobody wants ADA in a call.
                if time.monotonic() - asked < TOO_LATE_SECONDS and not self.in_call():
                    self.playing = text
                    try:
                        self.play(path)
                        return True
                    except RuntimeError:  # Windows has nothing to play it on
                        self.trouble = "Windows couldn't play ADA's voice. Check your speakers."
                        raise
                    finally:
                        self.playing = ""

    def _audio(self, text, language_code, speaker):
        """The WAV, or None. Then `trouble` says why, unless ADA has no key or may not make more calls."""
        try:
            return self.make(text, language_code, speaker)
        except sarvam.NoKey:
            return None
        except Exception as error:
            own = speaker.startswith(voices.MARK)
            logging.warning("%s: %s", "Recorded voice" if own else "Bulbul", sarvam.describe(error))
            self.trouble = "Your recorded voice didn't work just now, so ADA uses her normal one." if own else sarvam.refusal(error)
            return None

    def _file(self, text, language_code, speaker):
        """Where the spoken line is, or None. If a recorded voice fails, ADA's normal one says it."""
        path = self._made(text, language_code, speaker)
        if not path and speaker.startswith(voices.MARK):
            trouble = self.trouble
            path = self._made(text, language_code, voices.normal(language_code, speaker))
            self.trouble = trouble or self.trouble
        return path

    def _made(self, text, language_code, speaker):
        name = hashlib.sha256(f"{speaker}|{language_code}|{text}".encode()).hexdigest()[:24]
        path = self.folder / f"{name}.wav"
        with self.lock:
            if not path.exists():
                trouble, self.trouble = self.trouble, ""
                audio = self._audio(text, language_code, speaker)
                if not audio:
                    self.trouble = self.trouble or trouble
                    return None
                self.folder.mkdir(parents=True, exist_ok=True)
                path.with_suffix(".part").write_bytes(audio)
                path.with_suffix(".part").replace(path)
        return path
