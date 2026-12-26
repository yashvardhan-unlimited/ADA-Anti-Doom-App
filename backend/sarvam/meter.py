"""Counts today's Sarvam calls, and stops at my limit, so ADA never costs more than I want."""
import threading
import time


class Meter:
    def __init__(self, store=None, limit=lambda: None, tell=lambda: None, today=lambda: time.strftime("%Y-%m-%d")):
        """limit() -> the most calls for one day, or None. tell() is called once when it is reached."""
        self.store, self.limit, self.tell, self.today = store, limit, tell, today
        self.kept = {}  # without a store, as in the website and in tests
        self.lock = threading.Lock()

    def _day(self):
        found = self.store.get("calls", {}) if self.store else self.kept
        return found if found.get("day") == self.today() else {"day": self.today(), "count": {}, "told": None}

    def _keep(self, day):
        self.kept = day
        if self.store:
            self.store.set("calls", day)

    def spend(self, product):
        """One more call. False if my limit is reached: then it mustn't be made."""
        with self.lock:
            day, limit = self._day(), self.limit()
            full = limit is not None and sum(day["count"].values()) >= limit
            news = full and day["told"] != limit  # told once, and again only if I change the limit
            if full:
                day["told"] = limit
            else:
                day["count"][product] = day["count"].get(product, 0) + 1
            if news or not full:
                self._keep(day)
        if news:
            self.tell()
        return not full

    def refund(self, product):
        """It was never sent."""
        with self.lock:
            day = self._day()
            day["count"][product] = max(0, day["count"].get(product, 0) - 1)
            self._keep(day)

    def count(self):
        with self.lock:
            return {product: n for product, n in self._day()["count"].items() if n}
