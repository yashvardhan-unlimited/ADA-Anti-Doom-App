"""Decides what to do as pages change. Pure logic, so it can be tested without a browser."""
from typing import NamedTuple

from . import rules


class Decision(NamedTuple):
    locked: bool = False
    block: bool = False    # swallow the wheel and feed keys
    covered: bool = False  # this Short isn't allowed: cover and pause it
    card: bool = False     # show the 5-second card


class Feed:
    def __init__(self, state=None):
        self.state = state
        # tab -> the Short that tab may show. Missing = not in Shorts, "" = came in through the bare feed.
        self.allowed = {}

    def scrolls_left(self, now):
        return rules.scrolls_left(self.state, now)

    def see(self, tab, url, now, typed=False):
        """This tab is showing `url`. Safe to call any number of times with the same page."""
        was_locked = rules.is_locked(self.state, now)
        short = rules.short_id(url)
        if short is None:
            self.allowed.pop(tab, None)
            return Decision(locked=was_locked)

        allowed = None if typed else self.allowed.get(tab)
        card = False
        if short == "":
            self.allowed.setdefault(tab, "")
        elif short != allowed and not (was_locked and allowed is not None):
            self.state = rules.move(self.state, allowed, short, now)
            self.allowed[tab] = short
            card = not allowed or rules.is_locked(self.state, now) != was_locked

        locked = rules.is_locked(self.state, now)
        covered = short != "" and short != self.allowed.get(tab)
        return Decision(locked, block=locked, covered=covered, card=card)
