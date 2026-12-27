"""Today's numbers for "My ADA" on the website, if I turned that on: how long, how often and until when. Never which app, website or video."""
import time
from datetime import date

from . import rules
from .server import get_settings


class Day:
    def __init__(self, store, screen, tracker, clock=time.time):
        self.store, self.screen, self.tracker, self.clock = store, screen, tracker, clock
        self.at, self.found = None, None

    def look(self):
        """New once a minute, and at once when the scrolls or the lock change."""
        now, settings = self.clock(), get_settings(self.store)
        state = self.store.get("shorts")
        until = (rules.fresh(state, now * 1000)["locked_until"] or 0) / 1000
        at = int(now // 60), until, rules.scrolls_left(state, now * 1000, settings["scrolls"]), settings["scrolls"]
        if at != self.at:
            screen, study = self.screen.day(now), self.tracker.today(now)
            self.at, self.found = at, {
                "day": date.fromtimestamp(now).isoformat(), "at": int(now), "locked_until": until, "left": at[2], "limit": at[3],
                "screen": round(screen["total"] / 60) if screen["on"] else None, "span": screen["attention_span"] and round(screen["attention_span"]),
                "study": round(study["effective"] / 60), "studying": study["session"]}
        return self.found
