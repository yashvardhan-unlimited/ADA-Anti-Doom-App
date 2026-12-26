"""Sarvam Document AI: reads a photo or PDF of my class timetable."""
import json
import re
import time
from datetime import datetime, timedelta

from . import busy, client, options, time_limit

SECONDS = 120           # for everything. It usually takes much less
EVERY = 4               # seconds between two looks if it is ready
DONE, FAILED = ("completed", "partially_completed"), ("failed", "rejected")
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
MOST = 60               # classes in a week

_text = lambda about, **more: {"type": "string", "description": about, **more}
SCHEMA = {"type": "object", "properties": {"classes": {
    "type": "array", "description": "Every class of the week, one item for each day and time",
    "items": {"type": "object", "properties": {
        "subject": _text("Name of the class as it is written, with Lab or Tutorial if that is written"),
        "weekday": _text("The day of this class", enum=[day.title() for day in DAYS]),
        "start": _text("When it begins, HH:MM in 24-hour time"),
        "end": _text("When it ends, HH:MM in 24-hour time"),
        "room": _text("Room or place, if it is written")}}}}}
RULES = ("This is the weekly class timetable of a student, usually a table with days on one side and times on the other. "
         "Give one item for each filled cell. A class that covers several time columns is one item, from the first start to the last end. "
         "Leave out breaks, lunch, empty cells and headings. Times from 1 to 6 without AM are in the afternoon. Never guess what can't be read.")


@busy()
@time_limit(SECONDS, "Document AI")
def read_timetable(file, kind, now=None, wait=time.sleep):
    """The classes as filled-in task forms that repeat every week. The file is only passed on, never saved.

    Raises if Sarvam can't be reached or can't read it."""
    jobs = client().doc_ai
    job = jobs.extract(file=[(f"timetable.{kind.partition('/')[2]}", file, kind)], schema=json.dumps(SCHEMA), instructions=RULES,
                       language="en-IN", request_options=options(60))
    end = time.monotonic() + SECONDS
    status = ""
    while status not in DONE:
        wait(EVERY)
        status = jobs.get_status(job.job_id, request_options=options(15)).status
        if status in FAILED or time.monotonic() > end:
            raise ValueError("no result")
    found = jobs.get_results(job.job_id, request_options=options(30)).result
    return forms(found.get("classes") or [], datetime.fromtimestamp(now or time.time()))


def _minutes(text):
    """"09:00", "2.30 PM" or "2" as minutes of the day, or None. A class from 1 to 6 is in the afternoon."""
    found = re.search(r"(\d{1,2})(?:[:.](\d{2}))?\s*([ap])?", str(text or "").lower())
    if not found or int(found[1]) > 23 or int(found[2] or 0) > 59:
        return None
    hour = int(found[1])
    if hour < 12 and (found[3] == "p" or not found[3] and 1 <= hour <= 6):
        hour += 12
    return (0 if found[3] == "a" and hour == 12 else hour) * 60 + int(found[2] or 0)


def _clean(value, most):
    return " ".join(str(value or "").split())[:most]


def forms(classes, now):
    """What Document AI found, for the task form of the dashboard. What it couldn't read stays empty, for me to fill in."""
    week = []
    for one in classes:
        if not isinstance(one, dict) or not _clean(one.get("subject"), 120):
            continue
        day = next((n for n, name in enumerate(DAYS) if str(one.get("weekday") or "").strip().lower()[:3] == name[:3]), None)
        start, end = _minutes(one.get("start")), _minutes(one.get("end"))
        week.append([7 if day is None else day, -1 if start is None else start, end, _clean(one["subject"], 120), _clean(one.get("room"), 60)])
    joined = []
    for day, start, end, title, room in sorted(week, key=lambda c: (c[0], c[1])):
        last = joined[-1] if joined else None
        if last and [last[0], last[3]] == [day, title] and start >= 0 and last[2] is not None and last[2] >= start:  # a lab over two columns, or found twice
            last[2] = max(last[2], end or 0)
            continue
        joined.append([day, start, end, title, room])
    return [_form(*one, now) for one in joined[:MOST]]


def _form(day, start, end, title, room, now):
    today, begins = now.date(), f"{start // 60:02}:{start % 60:02}" if start >= 0 else ""
    first = today + timedelta(days=(day - today.weekday()) % 7 if day < 7 else 0)
    if first == today and 0 <= start <= now.hour * 60 + now.minute:  # today's is over or running
        first += timedelta(days=7)
    return {"title": title, "kind": "session", "day": str(first), "start": begins, "due": "", "priority": "medium", "repeat": "weekly",
            "minutes": end - start if start >= 0 and end and end > start else 60, "notes": f"Room {room}" if re.match(r"\d", room) else room}
