"""Screen time: which app or website was in front, all day long. Names and times only, never a title."""
import threading
import time
from datetime import date, timedelta

from .engine import AWAY_SECONDS, GAP_SECONDS
from .groups import type_of

KEEP_DAYS = 90
GLANCE_SECONDS = 5  # shorter than this isn't leaving what I'm doing
NOT_USED = ("", "lockapp.exe")  # the desktop, and the lock screen


def merge(stays):
    """([[start, end, app or website]] without short looks at something else, how often I switched), in order of time."""
    merged, switches = [], 0
    for start, end, key in stays:
        if end - start < GLANCE_SECONDS:
            continue
        last = merged[-1] if merged else None
        follows = last and start - last[1] <= GAP_SECONDS + GLANCE_SECONDS
        if follows and last[2] == key:
            last[1] = end
            continue
        switches += bool(follows)
        merged.append([start, end, key])
    return merged, switches


def measure(stays):
    """The attention span and more."""
    merged, switches = merge(stays)
    lengths = [end - start for start, end, _ in merged]
    return {"attention_span": sum(lengths) / len(lengths) if lengths else None,
            "longest": max(lengths, default=None), "switches": switches}


def _midnight(day):
    return time.mktime((day.year, day.month, day.day, 0, 0, 0, 0, 0, -1))


def _within(stays, start, end):
    return [(max(a, start), min(b, end), key) for a, b, key in stays if b > start and a < end]


class Screen:
    def __init__(self, store):
        self.store = store
        self.lock = threading.Lock()
        self.last = None       # [row in the database, start, end, key]
        self.watched = 0.0     # when a video last played without any input
        self.cleaned = None    # the day on which I last deleted old rows

    def record(self, now, idle_seconds, key, playing=False):
        """Once per second. key: the app or website in front."""
        with self.lock:
            if key in NOT_USED or not self.store.get("settings", {}).get("screen_time", True):
                self.last = None
                return
            if idle_seconds >= AWAY_SECONDS:
                if not playing:
                    if self.last:  # I was already gone before ADA noticed
                        row, start, end, _ = self.last
                        self.store.extend_stay(row, max(start, min(end, max(now - idle_seconds, self.watched))))
                        self.last = None
                    return
                self.watched = now
            if self.last and self.last[3] == key and now - self.last[2] <= GAP_SECONDS and self.store.extend_stay(self.last[0], now):
                self.last[2] = now
                return
            today = date.fromtimestamp(now)
            if self.cleaned != today:
                self.cleaned = today
                self.store.forget_stays(now - KEEP_DAYS * 86400)
            self.last = [self.store.add_stay(now, key), now, now, key]

    def day(self, now, day=None):
        """Everything the page shows about one day, and the last 7 days beside it."""
        today = date.fromtimestamp(now)
        day = date.fromisoformat(str(day)) if day else today
        start, end = _midnight(day), _midnight(day + timedelta(days=1))
        stays = _within(self.store.stays(start, end), start, end)
        apps, hours = {}, [0.0] * 24
        for a, b, key in stays:
            apps[key] = apps.get(key, 0) + b - a
            while a < b:
                until = min(b, _next_hour(a))
                hours[time.localtime(a).tm_hour] += until - a
                a = until
        types, groups = self.store.get("types", {}), self.store.get("groups", {})
        days = [today - timedelta(days=n) for n in range(6, -1, -1)]
        week = self.store.stays(_midnight(days[0]), now + 1)
        return {
            "day": day.isoformat(), "today": today.isoformat(), "total": sum(apps.values()), "hours": hours,
            "on": self.store.get("settings", {}).get("screen_time", True), **measure(stays),
            "apps": [{"key": key, "seconds": seconds, "type": type_of(key, types, groups)}
                     for key, seconds in sorted(apps.items(), key=lambda one: -one[1]) if seconds >= 1],
            "history": [{"key": key, "start": a, "end": b} for a, b, key in reversed(merge(stays)[0])],  # the newest first
            "week": [{"day": one.isoformat(), "seconds": sum(
                b - a for a, b, _ in _within(week, _midnight(one), _midnight(one + timedelta(days=1))))} for one in days],
        }


def _next_hour(moment):
    """When the next hour begins on my clock. India is 5 and a half hours from UTC, so not at a round number."""
    clock = time.localtime(moment)
    return moment + 3600 - clock.tm_min * 60 - clock.tm_sec - moment % 1
