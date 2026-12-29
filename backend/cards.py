"""Decides which card is on screen when several want to be. Pure logic: ui.py does the drawing."""
from typing import NamedTuple

LOCK, QUESTION, REMINDER, NOTICE, GOALS, NUDGE = "lock", "question", "reminder", "notice", "goals", "nudge"
DISTRACTION, UNSURE, ASIDE, GROUP, ENTRY, GUARD, FRIENDS = "distraction", "unsure", "aside", "group", "entry", "guard", "friends"

# Lower goes first. QUESTION, REMINDER and NOTICE come from the planner.
PRIORITY = {LOCK: 0, QUESTION: 1, NOTICE: 2, REMINDER: 3, GUARD: 3, GOALS: 4, NUDGE: 4, DISTRACTION: 5, UNSURE: 5, ASIDE: 5, GROUP: 5, ENTRY: 5, FRIENDS: 6}
# These aren't about the page in front, so they wait for their turn. The others are pointless once I leave.
KEEP = {QUESTION, REMINDER, NOTICE, GOALS, NUDGE, FRIENDS}


class Card(NamedTuple):
    kind: str
    view: object         # the window it belongs to, or None for the desktop
    data: object = None  # whatever the card needs to say


class Deck:
    def __init__(self):
        self.waiting = []
        self.showing = None

    def add(self, card):
        if card.kind not in KEEP:  # only the newest card about a page matters
            self.waiting = [c for c in self.waiting
                            if c.kind in KEEP or PRIORITY[c.kind] != PRIORITY[card.kind]]
        if card.kind == NOTICE:  # it says how the day looks now, so an older one is out of date
            self.waiting = [c for c in self.waiting if c.kind != NOTICE]
        self.waiting.append(card)

    def closed(self):
        """The card on screen was answered or its time ran out."""
        self.showing = None

    def hide(self):
        """Something covers the screen. A card that can wait comes back afterwards."""
        if self.showing and self.showing.kind in KEEP:
            self.waiting.insert(0, self.showing)
        self.showing = None

    def next(self, relevant):
        """The card to put on screen now, or None to leave things as they are.

        relevant(card) says if I'm still on the page the card is about. If `showing` is None afterwards,
        no card should be on screen.
        """
        self.waiting = [c for c in self.waiting if relevant(c)]
        if self.showing and not relevant(self.showing):
            self.showing = None
        if not self.waiting:
            return None
        best = min(self.waiting, key=lambda c: PRIORITY[c.kind])  # the first one, if several are equal
        if self.showing:
            first, second = PRIORITY[best.kind], PRIORITY[self.showing.kind]
            if first > second or (first == second and best.kind in KEEP):
                return None
        self.waiting.remove(best)
        self.hide()
        self.showing = best
        return best
