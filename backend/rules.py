"""ADA's scroll rules. Pure functions: no Windows calls and no clock. extension/rules.js has the same ones for Shorts.

Instagram Reels count like Shorts, and "Short" means both here. Their ids start with REEL.

LIMIT and LOCK_MS are where Settings start. The extension always uses them.

state = {"scrolls", "window_start", "locked_until", "seen"}   (times in milliseconds)
"""
import re
from urllib.parse import urlsplit

from .timing import LOCK_SECONDS

LIMIT = 3
WINDOW_MS = 60 * 60 * 1000
LOCK_MS = LOCK_SECONDS * 1000
CLOCK_MS = 60 * 1000  # Windows corrects its clock by seconds all the time
EMPTY = {"scrolls": 0, "window_start": None, "locked_until": None, "seen": []}


def fresh(state, now):
    """The state as it stands now: empty again once the lock or the window has run out."""
    if not state or state["window_start"] is None:
        return EMPTY
    end = state["locked_until"] or state["window_start"] + WINDOW_MS
    return state if now < end else EMPTY


def put_back(state, now):
    """The state after the laptop's clock was put back, or a lock from a wrong clock could last for days. Everything in it moves along."""
    begun = state and state["window_start"]
    if not begun or begun <= now + CLOCK_MS:
        return state
    until = state["locked_until"]
    return {**state, "window_start": now, "locked_until": until and until - begun + now}


def is_locked(state, now):
    return fresh(state, now)["locked_until"] is not None


def scrolls_left(state, now, limit=LIMIT):
    return max(0, limit - fresh(state, now)["scrolls"])  # I may have lowered the limit since


def move(state, origin, to, now, limit=LIMIT, lock_ms=LOCK_MS):
    """I moved from Short `origin` to Short `to`. origin is None or "" if I didn't come from a Short."""
    s = fresh(state, now)
    if s["locked_until"] is not None or to in s["seen"]:
        return s
    if not origin:
        return s if s["window_start"] is None else {**s, "seen": [*s["seen"], to]}
    scrolls = s["scrolls"] + 1
    return {
        "scrolls": scrolls,
        "window_start": s["window_start"] or now,
        "locked_until": now + lock_ms if scrolls >= limit else None,
        "seen": list(dict.fromkeys([*s["seen"], origin, to])),
    }


REEL = "ig/"
SITE = r"(?:https?://)?(?:www\.|m\.)?"
END = r"/?(?:[?#]|$)"


def short_id(url):
    """'youtube.com/shorts/abc' -> 'abc', 'youtube.com/shorts' (the bare feed) -> '', other pages -> None

    'instagram.com/reels/abc' and 'instagram.com/reel/abc' -> 'ig/abc', and 'instagram.com/reels' -> ''"""
    reel = re.match(SITE + r"instagram\.com/(?:reels(?:/([\w-]*))?|(?:[\w.]+/)?reel/([\w-]+))" + END, url)
    if reel:
        found = reel[1] or reel[2]
        return REEL + found if found else ""
    match = re.match(SITE + r"youtube\.com/shorts(?:/([\w-]*))?" + END, url)
    return match and (match[1] or "")


def in_reels_feed(url):
    """instagram.com/reels/abc: the address of a Reel that came by scrolling. YouTube's addresses don't say it."""
    return bool(re.match(SITE + r"instagram\.com/reels/", url))


def in_messages(url):
    return bool(re.match(SITE + r"instagram\.com/direct(?:/|$)", url))


def clean_link(text):
    """A safe http(s) link, or '' if the text isn't one."""
    link = (text or "").strip()
    if re.match(r"[a-z][a-z0-9+.-]*:", link, re.I) is None:
        link = "https://" + link
    try:
        parts = urlsplit(link)
        host = parts.hostname
    except ValueError:
        return ""
    ok = parts.scheme in ("http", "https") and host and not re.search(r"\s", link)
    return link if ok else ""
