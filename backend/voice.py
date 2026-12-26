"""ADA's spoken lines. Each different line is made once and kept as a file, so repeats are instant and free."""
import ctypes
import hashlib
import logging
import shutil
import threading
import time
import winreg
import winsound
from pathlib import Path

from . import background, sarvam
from .sarvam import bulbul

TOO_LATE_SECONDS = 15
MIC_USE = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"


kernel32 = ctypes.WinDLL("kernel32")
kernel32.GetTickCount64.restype = ctypes.c_ulonglong


def _since_boot(filetime):
    """Was this after Windows started? Windows counts in 100 ns since 1601."""
    return filetime / 10**7 - 11644473600 > time.time() - kernel32.GetTickCount64() / 1000 - 60


def mic_in_use(root=MIC_USE):
    """Is any app using the microphone now, as in a call? Windows notes for each app when it stopped: 0 = not yet.

    After a power cut the 0 stays, so an older start doesn't count.
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, root) as key:
            count = winreg.QueryInfoKey(key)[0]
            names = [winreg.EnumKey(key, n) for n in range(count)]
            try:
                stopped, started = (winreg.QueryValueEx(key, f"LastUsedTime{what}")[0] for what in ("Stop", "Start"))
                if stopped == 0 and _since_boot(started):
                    return True
            except OSError:
                pass  # a folder of apps, or an app that never used it
    except OSError:
        return False
    return any(mic_in_use(rf"{root}\{name}") for name in names)


def line(settings, task):
    """(what ADA says when the feed locks, its language code)"""
    name, task, me = settings["name"], short(task), settings.get("robot") or "ADA"
    hello = f"{name}, " if name else ""
    if settings["language"] == "hinglish":
        # Bulbul reads Hindi best in its own script.
        rest = f"{task} आपका इंतज़ार कर रहा है।" if task else "Shorts अभी के लिए बंद है।"
        return f"{hello}{me} बोल रही हूँ। {rest}", "hi-IN"
    return f"{hello}{me} here. {task + ' is waiting.' if task else 'The feed is locked.'}", "en-IN"


def nudge_line(settings, task, position):
    """What ADA says when I paused a study video and drifted. position = "12:40", or "" if it isn't known."""
    name, task = settings["name"], short(task)
    if settings["language"] == "hinglish":
        hello = f"{name}, आपने" if name else "आपने"
        where = f"{position} पर " if position else ""
        return f"{hello} {task or 'अपना study video'} {where}रोका था। जारी रखें?", "hi-IN"
    hello = f"{name}, you" if name else "You"
    where = f" at {position}" if position else ""
    return f"{hello} paused {task or 'your study video'}{where}. Continue?", "en-IN"


def reminder_line(settings, title):
    """What ADA says when an important task starts."""
    title = short(title)
    hello = f"{settings['name']}, " if settings["name"] else ""
    if settings["language"] == "hinglish":
        return f"{hello}{title} का time हो गया है।", "hi-IN"
    return f"{hello}it's time for {title}.", "en-IN"


def change_line(settings, change):
    """What ADA says after rearranging. change = ("moved", "shortened" or "dropped", title, "8 PM")"""
    kind, title, at = change
    title = short(title)
    hello = f"{settings['name']}, " if settings["name"] else ""
    if settings["language"] == "hinglish":
        rest = {"moved": f"{title} अब {at.replace('tomorrow', 'कल')} पर है।", "shortened": f"{title} को थोड़ा छोटा कर दिया है।",
                "dropped": f"{title} को list से हटा दिया है।"}[kind]
        return hello + rest, "hi-IN"
    rest = {"moved": f"{title} moved to {at}.", "shortened": f"I made {title} shorter.",
            "dropped": f"I dropped {title}."}[kind]
    return hello + rest, "en-IN"


def short(title, most=60):
    """A long title without its end, so that ADA doesn't talk for ages."""
    return title if len(title) <= most else title[:most].rsplit(" ", 1)[0]


def play_file(path):
    """Returns when the line has been spoken."""
    winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_NODEFAULT)


class Voice:
    def __init__(self, folder, make=bulbul.speak, play=play_file, run=background.run, in_call=mic_in_use):
        self.folder, self.make, self.play, self.run, self.in_call = Path(folder), make, play, run, in_call
        self.lock = threading.Lock()      # so the same line is never made twice at once
        self.speaking = threading.Lock()  # one line after the other
        self.playing = ""                 # the words that are being spoken right now, for the robot

    def prepare(self, text, language_code):
        """Make the audio now, so that it can start at once later."""
        self.run(self._file, text, language_code)

    def say(self, text, language_code):
        self.run(self._say, text, language_code)

    def forget(self):
        """Delete every spoken line."""
        with self.lock:
            shutil.rmtree(self.folder, ignore_errors=True)

    def _say(self, text, language_code):
        asked = time.monotonic()
        path = self._file(text, language_code)
        if path:
            with self.speaking:
                # A line that had to wait too long is about something old, and nobody wants ADA in a call.
                if time.monotonic() - asked < TOO_LATE_SECONDS and not self.in_call():
                    self.playing = text
                    try:
                        self.play(path)
                    finally:
                        self.playing = ""

    def _file(self, text, language_code):
        name = hashlib.sha256(f"{bulbul.SPEAKER}|{language_code}|{text}".encode()).hexdigest()[:24]
        path = self.folder / f"{name}.wav"
        with self.lock:
            if not path.exists():
                try:
                    audio = self.make(text, language_code)
                    self.folder.mkdir(parents=True, exist_ok=True)
                    path.with_suffix(".part").write_bytes(audio)
                    path.with_suffix(".part").replace(path)
                except sarvam.NoKey:
                    return None
                except Exception as error:
                    logging.warning("Bulbul: %s", sarvam.describe(error))
                    return None
        return path
