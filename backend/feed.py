"""Decides what to do as pages change. Pure logic, so it can be tested without a browser."""
from typing import NamedTuple

from . import rules


class Decision(NamedTuple):
    locked: bool = False
    block: bool = False    # swallow the wheel and feed keys
    covered: bool = False  # this Short isn't allowed: go back, or cover it
    back: str = ""         # the key that leads back to the Short I may watch: "up", "down", or "" if there is none
    card: bool = False     # show the 5-second card
    direct: bool = False   # I opened this Short myself, from search or a link


class Feed:
    def __init__(self, state=None):
        self.state = state
        self.limit, self.lock_ms = rules.LIMIT, rules.LOCK_MS  # from my settings
        # tab -> the Short that tab may show. Missing = not in Shorts, "" = came in through the bare feed.
        self.allowed = {}
        self.direct = {}  # tab -> the Short I opened directly there
        self.chatting = set()  # tabs that show Instagram's messages

    def scrolls_left(self, now):
        return rules.scrolls_left(self.state, now, self.limit)

    def put_back(self, now):
        """Call it often. True if the laptop's clock was put back, so that the state is another one now."""
        before, self.state = self.state, rules.put_back(self.state, now)
        return self.state is not before

    def see(self, tab, url, now, typed=False):
        """This tab is showing `url`. Safe to call any number of times with the same page."""
        was_locked = rules.is_locked(self.state, now)
        short = rules.short_id(url)
        if short is None:
            self.allowed.pop(tab, None)
            self.direct.pop(tab, None)
            (self.chatting.add if rules.in_messages(url) else self.chatting.discard)(tab)
            return Decision(locked=was_locked)
        if short and tab not in self.allowed and tab not in self.chatting and rules.in_reels_feed(url):
            self.allowed[tab] = ""  # the bare feed was too short for ADA to see

        allowed = None if typed else self.allowed.get(tab)
        card = False
        if short == "":
            self.allowed.setdefault(tab, "")
        elif short != allowed and not (was_locked and allowed is not None):
            self.state = rules.move(self.state, allowed, short, now, self.limit, self.lock_ms)
            self.allowed[tab] = short
            self.direct[tab] = short if allowed is None else None
            card = not allowed or rules.is_locked(self.state, now) != was_locked

        locked = rules.is_locked(self.state, now)
        covered = short != "" and short != self.allowed.get(tab)
        direct = short != "" and short == self.direct.get(tab)
        slides = not short.startswith(rules.REEL)  # going back is only known to work on YouTube
        back = "" if not covered or not slides or not self.allowed.get(tab) else "down" if short in self.state["seen"] else "up"
        return Decision(locked, block=locked, covered=covered, back=back, card=card, direct=direct)
