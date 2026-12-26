"""Records what is in front during a study session, and answers questions about it."""
import threading
import time
from dataclasses import asdict, dataclass, replace

from ..timing import DRIFT_SECONDS, NUDGE_GAP_SECONDS
from ..videos import STUDY, label_of
from . import engine
from .engine import AWAY_SECONDS, DISTRACTED, GAP_SECONDS, Event
from .groups import group_of, type_of

ASK_AFTER_SECONDS = 10


@dataclass
class Paused:
    """The last study video I had in front."""
    video: str
    title: str
    position: float  # seconds into the video, or None


def position_text(seconds):
    """760 -> '12:40'"""
    if seconds is None:
        return ""
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"


class Tracker:
    def __init__(self, store):
        self.store = store
        self.lock = threading.RLock()  # the watcher records while the dashboard reads
        store.close_open_sessions()    # ADA was closed during a session: it ended at its last record
        self.session = None
        self._forget()

    def _forget(self):
        self.row = self.last = None          # the event being recorded, and its row in the database
        self.key_since = ("", 0.0)           # the app in front, and since when
        self.last_study = None               # Paused
        self.nudged_at = float("-inf")

    # --- The session ---

    def start(self, now):
        with self.lock:
            if not self.session:
                self._forget()
                self.session = self.store.open_session(now)

    def stop(self, now):
        with self.lock:
            if self.session:
                self.store.close_session(self.session, now)
                self.session = None

    # --- Recording, once per second ---

    def record(self, now, idle_seconds, app, site="", title="", video="", shorts="", playing=False,
               position=None, finished=False):
        with self.lock:
            if not self.session:
                return
            event = Event(now, now, app, site, title, video, shorts, playing, idle_seconds >= AWAY_SECONDS)
            last = self.last
            joined = last and now - last.end <= GAP_SECONDS
            if joined:
                self.store.extend_event(self.row, now)
                self.last = last = Event(**{**asdict(last), "end": now})
            # The title is left out: some pages change theirs every second.
            same = lambda e: (e.app, e.site, e.video, e.shorts, e.playing, e.idle)
            if not joined or same(last) != same(event):
                self.row, self.last = self.store.add_event(self.session, event), event

            if video and shorts != "feed" and self._labels()(video) == STUDY:
                self.last_study = None if finished else Paused(video, title, position)

    # --- Questions ---

    def _labels(self):
        known = {}

        def label(video):
            if video not in known:
                row = self.store.video(video)
                known[video] = label_of(row) if row else None
            return known[video]
        return label

    def group(self, key):
        return group_of(key, self.store.get("groups", {}))

    def events(self):
        return self.store.events(self.session)

    def _timeline(self, events):
        mine = self.store.get("groups", {})
        return engine.timeline(events, self._labels(), lambda key: group_of(key, mine))

    def should_ask(self, key, now):
        """True once ever for each unknown app, after it has been in front for a while."""
        with self.lock:
            if not self.session or self.key_since[0] != key:
                self.key_since = (key, now)
                return False
            asked = self.store.get("asked_groups", [])
            if now - self.key_since[1] < ASK_AFTER_SECONDS or key in asked \
                    or type_of(key, self.store.get("types", {}), self.store.get("groups", {})):
                return False
            self.store.set("asked_groups", [*asked, key])
            return True

    def nudge(self, now, is_playing):
        """The study video to remind me of, or None. is_playing(title) says if it still plays somewhere."""
        with self.lock:
            paused = self.last_study
            if not self.session or not paused or now - self.nudged_at < NUDGE_GAP_SECONDS:
                return None
            drifting_since = None
            for s in reversed(self._timeline(self.events())):
                if s.state != DISTRACTED:
                    break
                drifting_since = s.start
            if drifting_since is None or now - drifting_since < DRIFT_SECONDS or is_playing(paused.title):
                return None
            self.nudged_at = now
            return paused

    def streak(self):
        """Seconds of study without drifting in this session."""
        with self.lock:
            return engine.streak_now(self._timeline(self.events())) if self.session else 0

    def effective_between(self, start, end):
        """Seconds of effective study in this stretch of time."""
        with self.lock:
            total = 0
            for session in self.store.sessions_since(start):
                for s in self._timeline(self.store.events(session)):
                    if s.state in engine.EFFECTIVE:
                        total += max(0, min(s.end, end) - max(s.start, start))
            return total

    def today(self, now):
        """Everything the dashboard shows about today."""
        midnight = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
        with self.lock:
            # A session may have started yesterday. Only the part after midnight belongs to today.
            days_events = [[replace(e, start=max(e.start, midnight)) for e in self.store.events(s) if e.end > midnight]
                           for s in self.store.sessions_since(midnight)]
            timelines = [self._timeline(events) for events in days_events]
            keys = dict.fromkeys(e.site or e.app for events in days_events for e in events
                                 if not e.video and not e.shorts)
            groups = {key: self.group(key) for key in keys}
            return {
                "session": bool(self.session),
                "state": timelines[-1][-1].state if self.session and timelines and timelines[-1] else None,
                **engine.measure(timelines),
                "timeline": [[{"start": s.start, "end": s.end, "state": s.state, "what": s.what} for s in segments]
                             for segments in timelines],
                "apps": [{"key": key, "group": group} for key, group in groups.items() if group != "neutral"],
            }
