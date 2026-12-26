"""Turns a list of timed events into focus states and measures.

Pure functions: no Windows calls, no clock and no database, so every rule can be tested with made-up events.
All times are in seconds.
"""
from dataclasses import dataclass, replace

from ..timing import BREAK_SECONDS

STUDYING, PRACTISING, DISTRACTED = "studying", "practising", "distracted"
BREAK, AWAY, UNSORTED = "break", "away", "unsorted"
EFFECTIVE = (STUDYING, PRACTISING)

AWAY_SECONDS = 5 * 60    # no input for this long means I'm away
GAP_SECONDS = 10         # nothing was recorded for this long: the laptop was asleep

GROUP_STATES = {"study": STUDYING, "practice": PRACTISING, "break": BREAK, "distraction": DISTRACTED}


@dataclass(frozen=True)
class Event:
    """One stretch of time in which nothing changed on screen."""
    start: float
    end: float
    app: str
    site: str = ""        # the website, if the app is a browser
    title: str = ""
    video: str = ""       # YouTube video or Short ID
    shorts: str = ""      # "feed", or "direct" for a Short I opened myself
    playing: bool = False
    idle: bool = False    # there had been no input for AWAY_SECONDS


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    state: str
    what: str             # the app or website
    watching: bool = False  # a study video was playing, so no input was needed


def _state(event, label, group):
    """The state of one event by itself. None means neutral: whatever I was doing before goes on."""
    if event.shorts == "feed":
        return DISTRACTED
    if event.video:
        return {"study": STUDYING, "distraction": DISTRACTED}.get(label(event.video), UNSORTED)
    kind = group(event.site or event.app)
    return None if kind == "neutral" else GROUP_STATES.get(kind, UNSORTED)


def _remove_idle_minutes(segments, since):
    """I was already gone during the minutes before ADA noticed, so they weren't study time."""
    kept = []
    for s in segments:
        if s.end <= since or s.state not in EFFECTIVE or s.watching:
            kept.append(s)
            continue
        if s.start < since:
            kept.append(replace(s, end=since))
        kept.append(replace(s, start=max(s.start, since), state=AWAY, what=""))
    return kept


def _merge(segments):
    merged = []
    for s in segments:
        last = merged[-1] if merged else None
        if last and (last.state, last.what) == (s.state, s.what):
            merged[-1] = replace(last, end=s.end)
        elif s.end > s.start:
            merged.append(s)
    return merged


def timeline(events, label, group):
    """Segments for one study session.

    label(video ID) -> "study", "distraction", "unsure" or None
    group(app or website) -> "study", "practice", "break", "distraction", "neutral" or None
    """
    segments = []
    carried = (UNSORTED, "")  # what a neutral window continues
    break_used = 0
    for e in events:
        if segments and e.start - segments[-1].end > GAP_SECONDS:
            segments.append(Segment(segments[-1].end, e.start, AWAY, ""))
            carried, break_used = (UNSORTED, ""), 0

        state = _state(e, label, group)
        watching = state == STUDYING and bool(e.video) and e.playing
        if e.idle and not watching:
            if not segments or segments[-1].state != AWAY:
                segments = _remove_idle_minutes(segments, e.start - AWAY_SECONDS)
            segments.append(Segment(e.start, e.end, AWAY, ""))
            carried, break_used = (UNSORTED, ""), 0
            continue

        what = ("Instagram Reels" if e.site == "instagram.com" else "YouTube Shorts") if e.shorts else e.site or e.app
        if state is None:
            state, what = carried
        carried = (state, what)

        start = e.start
        if state == BREAK:
            left = max(0, BREAK_SECONDS - break_used)
            break_used += e.end - e.start
            segments.append(Segment(start, min(e.end, start + left), BREAK, what))
            start, state = min(e.end, start + left), DISTRACTED
        elif state in EFFECTIVE:
            break_used = 0
        segments.append(Segment(start, e.end, state, what, watching))
    return _merge(segments)


def streak_now(segments):
    """Seconds of study since I last drifted off or left. measure() has the rules."""
    streak = 0
    for s in segments:
        streak = 0 if s.state in (DISTRACTED, AWAY) else streak + (s.end - s.start) * (s.state in EFFECTIVE)
    return streak


def measure(timelines):
    """The day's numbers from one timeline for each study session."""
    streaks, recoveries, ended_by, time_on = [], [], {}, {}
    for segments in timelines:
        streak, distracted_since = 0, None
        for s in segments:
            seconds = s.end - s.start
            if s.state in EFFECTIVE:
                streak += seconds
                if distracted_since is not None:
                    recoveries.append(s.start - distracted_since)
                    distracted_since = None
            elif s.state in (DISTRACTED, AWAY):
                if s.state == DISTRACTED:
                    time_on[s.what] = time_on.get(s.what, 0) + seconds
                    distracted_since = s.start if distracted_since is None else distracted_since
                    if streak:
                        ended_by[s.what] = ended_by.get(s.what, 0) + 1
                if streak:
                    streaks.append(streak)
                streak = 0
        if streak:
            streaks.append(streak)

    average = lambda values: sum(values) / len(values) if values else None
    return {
        "effective": sum(streaks),
        "streaks": streaks,
        "attention_span": average(streaks),
        "longest": max(streaks, default=None),
        "recovery": average(recoveries),
        # If two ended equally many streaks, the one that took more time wins.
        "biggest_distraction": max(ended_by, key=lambda w: (ended_by[w], time_on[w]), default=None),
    }
