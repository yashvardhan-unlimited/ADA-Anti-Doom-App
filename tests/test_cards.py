"""Which card is on screen when several want to be. A view is just a page name here."""
import pytest

from backend.cards import DISTRACTION, ENTRY, GROUP, LOCK, NOTICE, NUDGE, QUESTION, REMINDER, Card, Deck

HERE = lambda card: card.view == "page"


def card(kind, view="page"):
    return Card(kind, view)


@pytest.fixture
def deck():
    return Deck()


def show(deck, *kinds):
    for kind in kinds:
        deck.add(card(kind))
    shown = deck.next(lambda c: True)
    return shown and shown.kind


def test_cards_come_in_order_of_priority(deck):
    order = [show(deck, GROUP, NUDGE, REMINDER, QUESTION, LOCK)]
    while deck.showing:
        deck.closed()
        following = deck.next(lambda c: True)
        if following:
            order.append(following.kind)
    assert order == [LOCK, QUESTION, REMINDER, NUDGE, GROUP]


def test_nothing_new_while_a_card_is_showing(deck):
    assert show(deck, REMINDER) == REMINDER
    assert show(deck, GROUP) is None
    assert deck.showing.kind == REMINDER


def test_the_lock_interrupts_a_reminder_which_then_comes_back(deck):
    assert show(deck, REMINDER) == REMINDER
    assert show(deck, LOCK) == LOCK
    deck.closed()
    assert deck.next(lambda c: True).kind == REMINDER


def test_two_reminders_are_shown_one_after_the_other(deck):
    first, second = Card(REMINDER, None, "DSA"), Card(REMINDER, None, "Notes")
    deck.add(first)
    assert deck.next(lambda c: True) == first
    deck.add(second)
    assert deck.next(lambda c: True) is None
    deck.closed()
    assert deck.next(lambda c: True) == second


def test_a_newer_card_about_the_page_replaces_the_older_one(deck):
    assert show(deck, ENTRY) == ENTRY
    assert show(deck, DISTRACTION) == DISTRACTION
    deck.closed()
    assert deck.next(lambda c: True) is None


def test_cards_about_a_page_i_left_are_dropped(deck):
    deck.add(card(DISTRACTION, "old page"))
    assert deck.next(HERE) is None
    deck.add(card(DISTRACTION))
    deck.next(HERE)
    assert deck.next(lambda c: False) is None and deck.showing is None


def test_the_cover_hides_a_reminder_until_it_is_gone(deck):
    show(deck, REMINDER)
    deck.hide()
    assert deck.showing is None
    assert deck.next(lambda c: True).kind == REMINDER


def test_the_cover_does_not_bring_back_cards_about_a_page(deck):
    show(deck, DISTRACTION)
    deck.hide()
    assert deck.next(lambda c: True) is None


def test_a_change_comes_up_at_once_because_ada_says_it_aloud(deck):
    assert show(deck, REMINDER) == REMINDER
    assert show(deck, NOTICE) == NOTICE
    deck.closed()
    assert deck.next(lambda c: True).kind == REMINDER
