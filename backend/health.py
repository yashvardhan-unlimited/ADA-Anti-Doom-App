"""Keeps ADA's parts running, says what works, and writes the problem report.

A part is one thread that repeats one step. An error in a step is written down, the part cleans up and goes on.
If it fails FAILS times in a row, ends or hangs, it starts again: at most RESTARTS times in WINDOW seconds.
After that ADA tells me, and waits until it may try once more.
"""
import json
import logging
import platform
import threading
import time
from pathlib import Path

from . import __version__

FAILS, RESTARTS, WINDOW = 5, 3, 600
PUBLIC = ("language", "voice", "scrolls", "lock_minutes", "screen_time", "theme", "accent", "updates", "calls")  # settings that say nothing about me
NETWORKS = "{DCB00C01-570F-4A9B-8D69-199FDBA5723B}"  # Windows' Network List Manager


class Part:
    def __init__(self, name, step, every=1.0, begin=None, clean=lambda: None, patience=60.0):
        """begin() runs first in each new thread. patience: seconds without a sign of life, or None if a step may take forever."""
        self.name, self.step, self.every, self.begin, self.clean, self.patience = name, step, every, begin, clean, patience
        self.thread, self.turn = None, 0      # a thread from an earlier turn stops as soon as it can
        self.beat = self.fine = 0.0           # when it last did something, and when that last went well
        self.crashes, self.told = [], False


class Keeper:
    def __init__(self, stopping, tell, now=time.monotonic):
        """tell(name): this part keeps failing."""
        self.stopping, self.tell, self.now, self.parts, self.last = stopping, tell, now, {}, now()

    def add(self, part):
        self.parts[part.name] = part
        self._start(part)

    def watch(self):
        """Look after the parts until ADA stops."""
        while not self.stopping.wait(1):
            try:
                self.look()
            except Exception:
                logging.exception("keeper")

    def look(self):
        now = self.now()
        slept, self.last = now - self.last > 10, now  # so did the parts, then
        for part in self.parts.values():
            if slept:
                part.beat = now
            part.crashes = [at for at in part.crashes if now - at < WINDOW]
            part.told &= bool(part.crashes)
            hangs = part.patience is not None and now - part.beat > part.patience
            if part.thread.is_alive() and not hangs:
                continue
            self._clean(part)
            if len(part.crashes) < RESTARTS:
                logging.error(part.name + " starts again")
                part.crashes.append(now)
                self._start(part)
            elif not part.told:
                part.told = True
                self.tell(part.name)

    def works(self, name):
        """Is this part alive, and did its last steps go well?"""
        part = self.parts.get(name)
        return bool(part and part.thread.is_alive() and (part.patience is None or self.now() - part.fine < 5 + part.every))

    def _start(self, part):
        part.turn += 1
        part.beat = part.fine = self.now()
        part.thread = threading.Thread(target=self._run, args=(part, part.turn), daemon=True)
        part.thread.start()

    def _run(self, part, turn):
        fails = 0
        try:
            if part.begin:
                part.begin()
            while part.turn == turn and not self.stopping.wait(part.every):
                part.beat = self.now()
                try:
                    part.step()
                    part.fine, fails = self.now(), 0
                except Exception:
                    logging.exception(part.name)
                    self._clean(part)
                    fails += 1
                    if fails >= FAILS or self.stopping.wait(1):
                        break
        except BaseException:  # also the SystemExit of a web server that can't start
            logging.exception(part.name)
        if part.turn == turn:
            self._clean(part)

    @staticmethod
    def _clean(part):
        try:
            part.clean()
        except Exception:
            logging.exception(part.name)


def online():
    """Is there internet? Windows knows, so ADA asks nobody else. None if it won't say."""
    try:
        from . import windows  # here, because importing it already starts COM in this thread
        windows.start_com()
        return bool(windows.comtypes.client.CreateObject(NETWORKS, dynamic=True).IsConnectedToInternet)
    except Exception:
        return None


def checks(settings, keeper, has_key, sarvam_last, voice_trouble, recording, internet, limit_reached):
    """The Health section: [{name, state, text}]. state: "ok", "off" (my choice) or "bad"."""
    again = "Quit ADA from its icon next to the clock and open it again. If it stays, copy a problem report below."
    lock = keeper.works("lock")
    found = [("Shorts lock", "ok" if lock else "bad", "Working in Chrome, Edge and Brave" if lock else f"It isn't answering. {again}")]
    if not settings["screen_time"]:
        found.append(("Screen time", "off", "Off. Turn on “Measure my screen time all day” above."))
    else:
        found.append(("Screen time", "ok", "Working") if lock and recording else ("Screen time", "bad", f"Nothing is being recorded. {again}"))
    if not settings["voice"]:
        found.append(("Voice", "off", "Off. Turn on “Let ADA speak” above."))
    elif not has_key:
        found.append(("Voice", "off", "ADA needs a Sarvam key to speak. Everything else on the cards works without it."))
    elif limit_reached:
        found.append(("Voice", "off", "Only lines that ADA has said before, until midnight or until you raise the daily limit."))
    else:
        found.append(("Voice", "bad", voice_trouble) if voice_trouble else ("Voice", "ok", "Working"))
    if not has_key:
        found.append(("Sarvam key", "off", "No key. ADA works without one, but can't speak, check videos or plan from words. Add it above."))
    elif sarvam_last["trouble"]:
        found.append(("Sarvam key", "bad", sarvam_last["trouble"]))
    else:
        found.append(("Sarvam key", "ok", f"Working. Sarvam last answered at {time.strftime('%H:%M', time.localtime(sarvam_last['worked']))}."
                      if sarvam_last["worked"] else "Saved. ADA hasn't needed it since it started."))
    found.append({True: ("Internet", "ok", "Working"), None: ("Internet", "off", "Windows doesn't say. ADA goes on either way.")}.get(
        internet, ("Internet", "bad", "Not connected. The Shorts lock, timetable, alarms and screen time work without it.")))
    names = {"timetable": "Timetable", "alarms": "Alarms", "guard": "The Guard"}
    found += [(names[name], "bad", f"It isn't answering. {again}") for name in names if not keeper.works(name)]
    return [{"name": name, "state": state, "text": text} for name, state, text in found]


# --- Problems ---

class Errors(logging.Handler):
    """Keeps the last errors for the problem report: the kind of error and where in ADA it was.

    Never its message or the values in it, because those can hold a title, an app or a name."""
    MOST = 20

    def __init__(self, file):
        super().__init__(logging.WARNING)
        self.file = Path(file)

    def recent(self):
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
            return [e for e in found if isinstance(e, dict) and e.keys() == {"at", "what", "where", "times"}] if isinstance(found, list) else []
        except (OSError, ValueError):
            return []

    def emit(self, record):
        try:
            own = Path(record.pathname).is_relative_to(Path(__file__).parent)
            what = str(record.msg) if own else f"from {record.name}"  # with its blanks still empty
            where = []
            if record.exc_info and record.exc_info[0]:
                what += f": {record.exc_info[0].__name__}"
                trace = record.exc_info[2]
                while trace:
                    code = trace.tb_frame.f_code
                    where.append(f"{Path(code.co_filename).name}:{trace.tb_lineno} {code.co_name}")
                    trace = trace.tb_next
            error = {"at": time.strftime("%Y-%m-%d %H:%M"), "what": what, "where": " > ".join(where[-4:]), "times": 1}
            found = self.recent()
            if found and all(found[-1][part] == error[part] for part in ("what", "where")):
                error["times"] = found.pop()["times"] + 1
            self.file.write_text(json.dumps([*found, error][-self.MOST:]), encoding="utf-8")
        except Exception:
            pass  # writing down a problem must never cause one


def report(settings, found, errors, source, demo):
    """Everything in it is shown to me first. It never holds tasks, apps, titles, my name or a key."""
    lines = [f"ADA {__version__}, {'from source' if source else 'installed'}{', demo mode' if demo else ''}",
             f"Windows {platform.version()}, {platform.machine()}", "", "Settings"]
    lines += [f"  {name}: {settings[name]}" for name in PUBLIC if name in settings]
    lines += ["", "Health", *(f"  {check['name']}: {check['text']}" for check in found), "", "Recent errors"]
    lines += [f"  {e['at']}  {e['what']}{' x' + str(e['times']) if e['times'] > 1 else ''}{chr(10) + '    ' + e['where'] if e['where'] else ''}"
              for e in errors] or ["  None"]
    return "\n".join(lines)
