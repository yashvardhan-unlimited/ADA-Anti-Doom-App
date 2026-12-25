"""ADA's spoken lines. Each different line is made once and kept as a file, so repeats are instant and free."""
import hashlib
import logging
import threading
import winsound
from pathlib import Path

from . import background, sarvam
from .sarvam import bulbul


def line(settings, task):
    """(what ADA says when the feed locks, its language code)"""
    name = settings["name"]
    hello = f"{name}, " if name else ""
    if settings["language"] == "hinglish":
        # Bulbul reads Hindi best in its own script.
        rest = f"{task} आपका इंतज़ार कर रहा है।" if task else "Shorts अभी के लिए बंद है।"
        return f"{hello}ADA बोल रही हूँ। {rest}", "hi-IN"
    return f"{hello}ADA here. {task + ' is waiting.' if task else 'The feed is locked.'}", "en-IN"


def nudge_line(settings, task, position):
    """What ADA says when I paused a study video and drifted. position = "12:40", or "" if it isn't known."""
    name = settings["name"]
    if settings["language"] == "hinglish":
        hello = f"{name}, आपने" if name else "आपने"
        where = f"{position} पर " if position else ""
        return f"{hello} {task or 'अपना study video'} {where}रोका था। जारी रखें?", "hi-IN"
    hello = f"{name}, you" if name else "You"
    where = f" at {position}" if position else ""
    return f"{hello} paused {task or 'your study video'}{where}. Continue?", "en-IN"


def play_file(path):
    winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)


class Voice:
    def __init__(self, folder, make=bulbul.speak, play=play_file, run=background.run):
        self.folder, self.make, self.play, self.run = Path(folder), make, play, run
        self.lock = threading.Lock()  # so the same line is never made twice at once

    def prepare(self, text, language_code):
        """Make the audio now, so that it can start at once later."""
        self.run(self._file, text, language_code)

    def say(self, text, language_code):
        self.run(self._say, text, language_code)

    def _say(self, text, language_code):
        path = self._file(text, language_code)
        if path:
            self.play(path)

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
                except Exception as error:
                    logging.warning("Bulbul: %s", sarvam.describe(error))
                    return None
        return path
