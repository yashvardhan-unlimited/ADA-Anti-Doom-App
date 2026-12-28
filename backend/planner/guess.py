"""Guesses the type and the likely time of a new line from its words, the way a form guesses the answer type.

First come the times I wrote, then what I did with the same words before, then what is usual. Only for words that none of
these know does ADA ask Sarvam. Pure functions: no database, network or clock.
"""
import re
from datetime import date, datetime, timedelta

from .schedule import DEADLINE, MOMENT, SESSION, as_day, at, day_of, round_up

DAY_END = "23:59"
FILL_IN = {MOMENT: "start", DEADLINE: "due"}  # what a type can't do without
_words = lambda text: re.compile(rf"\b(?:{text})\b", re.I)

# (words, type, usual time, minutes, what I have to fill in if there is no usual time)
USUAL = [(_words(words), *rest) for words, *rest in [
    (r"wak(?:e|ing)[\s-]*up|get(?:ting)?\s*up|uth(?:na|ne|o)|jag(?:na|ne|o)", MOMENT, "07:00", None, "start"),
    (r"(?:go(?:ing)?\s+to\s+)?(?:sleep|bed)|bed\s*time|sona|sone", MOMENT, "23:00", None, "start"),
    (r"leave|nikal(?:na|ne|o)?|catch|bus|train|flight|medicines?|tablets?|dawai?|vitamins?|remind(?:er)?|drink", MOMENT, "", None, "start"),
    (r"^(?:call|phone|ring|text|message|wish)", MOMENT, "", None, "start"),
    (r"breakfast|nashta", SESSION, "08:00", 30, ""),
    (r"lunch", SESSION, "13:00", 45, ""),
    (r"dinner", SESSION, "20:30", 45, ""),
    (r"gym|workout|exercise", SESSION, "18:00", 60, ""),
    (r"walk|jog|jogging|morning run|yoga|meditat(?:e|ion)", SESSION, "06:30", 30, ""),
    (r"movie|party|match|cricket|football|badminton", SESSION, "", 60, "start"),
    (r"class|lecture|tuition|coaching|lab|meeting|meet|exam|test|quiz|viva|interview|appointment|seminar|office|"
     r"workshop|webinar|doctor|dentist|college|school", SESSION, "", 60, "start"),
    (r"study|studying|revis(?:e|ion|ing)|read|reading|practi[cs]e|solve|learn|watch|cod(?:e|ing)|padh(?:na|ai|ne|o)|work|"
     r"prepare|prep|notes?|dsa|leetcode|project|play|clean|cook|laundry|shopping|buy|write|draw|music|guitar", SESSION, "", 60, ""),
    (r"finish|complete|home\s*work|hw|khatam|wrap up", DEADLINE, DAY_END, 60, "due"),
    (r"submit|submission|assignment|deadline|due|pay|fees?|bill|register|registration|apply|application|renew|recharge|"
     r"lab (?:file|report|record)|jama", DEADLINE, "", 60, "due"),
]]


def _time(n):
    return rf"(?:(?P<w{n}>noon|midnight)|(?P<h{n}>\d{{1,2}})(?:(?P<s{n}>[:.])(?P<m{n}>[0-5]\d))?\s*(?P<p{n}>[ap]\.?m\b\.?|baje\b|o'?clock\b)?)"


RANGE = re.compile(rf"\b(?P<from>from\s+)?{_time(1)}\s*(?:to|till|until|se|-|–)\s*{_time(2)}(?:\s*(?:tak|ke\s+beech))?(?!\w)", re.I)
BY = _words(r"by|before|till|until|due|deadline|tak")
SINGLE = re.compile(rf"(?<![\w:.])(?P<at>(?:at|by|before|till|until|due)\s+|@\s*)?{_time(1)}(?!\w)(?P<end>(?=\s*(?:$|,|tak\b|today\b|tomorrow\b|"
                    r"tonight\b|on\b|for\b|in\s+the\b|with\b|sharp\b)))?", re.I)
WORDS_LENGTH = {"aadha ghanta": 30, "half an hour": 30, "ek ghanta": 60, "an hour": 60, "dedh ghanta": 90, "dhai ghante": 150}
LENGTH = re.compile(r"\b(?:for\s+)?(?:(?P<words>" + "|".join(WORDS_LENGTH) + r")|(?P<h>\d{1,2}(?:\.\d)?)\s*(?:hours?|hrs?|h|ghant[ae])"
                    r"(?:\s*(?P<hm>\d{1,2})\s*(?:minutes?|mins?|m))?|(?P<m>\d{1,3})\s*(?:minutes?|mins?))\b", re.I)
COUNTED = re.compile(r"(?:chapters?|ch|units?|pages?|parts?|sections?|modules?|lessons?|questions?|ques|q|problems?|no|week|day)\.?\s*$", re.I)
EVENING = _words(r"movie|party|cricket|football|badminton")
EARLY, LATE = _words(r"subah|(?:in\s+the\s+)?morning"), _words(r"dopahar|sha+m|raat|(?:in\s+the\s+)?(?:afternoon|evening)|(?:at\s+)?night|tonight")
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_MONTH = (r"(?P<month>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|"
          r"nov(?:ember)?|dec(?:ember)?)")
WEEK = "monday tuesday wednesday thursday friday saturday sunday".split()
_ON = r"(?:(?:on|by|next|this)\s+)*"
DAYS = [re.compile(rf"\b{_ON}{words}\b", re.I) for words in (
    r"(?P<near>day\s+after\s+tomorrow|parso|today|aaj|tonight|tomorrow|tmrw?|kal)", rf"(?P<week>{'|'.join(WEEK)})",
    rf"(?P<n>\d{{1,2}})(?:st|nd|rd|th)?\s+{_MONTH}", rf"{_MONTH}\s+(?P<n>\d{{1,2}})(?:st|nd|rd|th)?")]

# "in 2 days", "in half an hour", "2 din mein", "3 ghante baad"
NUMBERS = {"half an": 0.5, "aadhe": 0.5, "a": 1, "an": 1, "one": 1, "ek": 1, "two": 2, "do": 2, "three": 3, "teen": 3, "four": 4, "char": 4,
           "five": 5, "paanch": 5}
# "DSA, then gym"
THEN = r"(?<!\w)(?:and\s+then|aur\s+phir|us\s?ke\s+baad|after\s+that|(?:phir|fir)(?!\s+se\b)|then|फिर|उसके\s+बाद|इसके\s+बाद)(?!\w)"
UNITS = {"d": 86400, "w": 7 * 86400, "h": 3600, "g": 3600, "m": 60}  # by the first letter. Hafta is a week
_HOW_FAR = r"(?P<n{0}>\d{{1,3}}(?:\.\d)?|" + "|".join(NUMBERS) + r")\s*(?P<u{0}>days?|din|weeks?|haft[ae]|hours?|hrs?|ghant[ae]|minutes?|mins?)"
SOON = re.compile(rf"\b(?:(?:in|within)\s+{_HOW_FAR.format(1)}(?:\s+time)?|{_HOW_FAR.format(2)}\s+(?:mein|me|main|(?:ke\s+)?baad))\b", re.I)


def follows(text, titles):
    """For each title: does it come after the one before it, because I said "then" between them?"""
    text, spots, begin = text.lower(), [], 0
    for title in titles:
        words = [w for w in re.split(r"[\s,.:;!?-]+", title.lower()) if w]
        found = [m for w in [w for w in words if len(w) > 2] or words if (m := re.compile(rf"(?<!\w){re.escape(w)}(?!\w)").search(text, begin))]
        first = min(found, key=lambda m: m.start(), default=None)
        spots.append(first and first.span())
        begin = first.end() if first else begin
    return [bool(n and spots[n - 1] and here and re.search(THEN, text[spots[n - 1][1]:here[0]], re.I)) for n, here in enumerate(spots)]


def has_passed(moment, now):
    """In seconds. A minute late is still now."""
    return moment <= now - 60


def suggests(clock):
    """What I read when the time that I wrote was over. clock: 19:00"""
    said = datetime.strptime(clock, "%H:%M").strftime("%I:%M %p").lstrip("0").replace(":00", "")
    return f"{said} has passed today, so ADA suggests tomorrow at {said}."


def _seconds_away(found):
    """(how many, seconds in each)"""
    number, unit = (found["n1"] or found["n2"]).lower(), (found["u1"] or found["u2"]).lower()
    unit = "w" if unit.startswith("haft") else unit[0]
    return NUMBERS.get(number) or float(number), UNITS[unit]


def _options(found, n):
    """The minutes of the day that a written time can mean: one, two if AM or PM is missing, or none."""
    word, half = (found[f"w{n}"] or "").lower(), (found[f"p{n}"] or "").lower().replace(".", "")
    if word:
        return [720 if word == "noon" else 0]
    hour, minute = int(found[f"h{n}"]), int(found[f"m{n}"] or 0)
    if hour > 23 or (half in ("am", "pm") and not 1 <= hour <= 12):
        return []
    if half in ("am", "pm"):
        return [hour % 12 * 60 + minute + 720 * (half == "pm")]
    return [hour * 60 + minute] if hour > 12 or hour == 0 else [hour % 12 * 60 + minute, hour % 12 * 60 + minute + 720]


def _choose(options, text, usual, kind):
    if len(options) < 2:
        return options[0]
    early, late = options
    if EARLY.search(text):
        return early
    if LATE.search(text):
        return early if late < 13 * 60 and re.search(r"raat|night", text, re.I) else late  # 12 at night
    if EVENING.search(text):
        return late
    if usual and kind != DEADLINE:  # "wake up at 5" is in the morning, "dinner at 9" isn't
        near = lambda option: min(abs(option - usual), 1440 - abs(option - usual))
        return min(options, key=near)
    return early if early >= 7 * 60 and kind != DEADLINE else late


_marked = lambda found, n: bool(found[f"w{n}"] or found[f"p{n}"] or found[f"s{n}"] == ":")
_clock = lambda minutes: f"{minutes // 60 % 24:02}:{minutes % 60:02}"
_minutes = lambda clock: int(clock[:2]) * 60 + int(clock[3:])


def _day(text, today):
    """(the day I wrote, where it stands) or (None, None)"""
    for pattern in DAYS:
        found = pattern.search(text)
        if not found:
            continue
        got = found.groupdict()
        if got.get("near"):
            word = got["near"].lower()
            return today + timedelta(days=0 if word in ("today", "aaj", "tonight") else 2 if word[:3] in ("day", "par") else 1), found.span()
        if got.get("week"):
            wanted = WEEK.index(got["week"].lower())
            if re.search(r"\bnext\b", found[0], re.I):  # in the week that begins on the coming Monday
                return today + timedelta(days=7 - today.weekday() + wanted), found.span()
            return today + timedelta(days=(wanted - today.weekday() - 1) % 7 + 1), found.span()
        for year in (today.year, today.year + 1):
            try:
                day = date(year, MONTHS.index(got["month"][:3].lower()) + 1, int(got["n"]))
            except ValueError:
                break
            if day >= today:
                return day, found.span()
    return None, None


def _usual(text):
    """The first of the usual words. Of two at the same place, the longer."""
    found = [(m.start(), -m.end(), n) for n, (words, *_) in enumerate(USUAL) if (m := words.search(text))]
    return USUAL[min(found)[2]][1:] if found else None


def _before(title, known):
    """What I did with the same words last time."""
    same = " ".join(title.lower().split())
    for task in reversed(list(known)):
        if same and " ".join(task.title.lower().split()) == same:
            start = datetime.fromtimestamp(task.start).strftime("%H:%M") if task.start is not None else ""
            return task.kind, start, task.length or None, FILL_IN.get(task.kind, "")
    return None


def guess(text, day, now, hours, known=(), ai=None, mine=None):
    """The fields of a new line. ai(title) -> {kind, time, minutes} or None, only asked if nothing else knows.

    mine: the kind, start and minutes that I chose myself, and if I gave a due date. They win.
    said: the fields that I wrote myself. passed: what to tell me if the time I wrote was over, so that it is on the next day now. needs: the field that I still have to fill in. sure: no need to ask the AI."""
    text, today, mine = " ".join(text.split()), day_of(now, hours), mine or {}
    said, cut, start, due_time, written = set(), [], None, None, None
    usual = _usual(text)
    kind = usual[0] if usual else None
    usual_time = _minutes(usual[1]) if usual and usual[1] else None

    soon, due_day = SOON.search(text), None
    if soon:
        number, unit = _seconds_away(soon)
        if unit >= 86400:
            said_day = today + timedelta(days=round(number * unit / 86400))
        else:
            moment = round_up(now + number * unit)
            there = datetime.fromtimestamp(moment)
            said_day, due_day, start = day_of(moment, hours), there.date(), there.hour * 60 + there.minute
        where = soon.span()
    else:
        said_day, where = _day(text, today)
    if where:
        said, cut = said | {"day"}, [*cut, where]
    length = LENGTH.search(text if not soon else text[:soon.start()] + " " * len(soon[0]) + text[soon.end():])
    minutes = None
    if length:
        minutes = WORDS_LENGTH[length["words"].lower()] if length["words"] else round(float(length["h"] or 0) * 60) + int(length["hm"] or length["m"] or 0)
        said, cut = said | {"minutes"}, [*cut, length.span()]
    clear = usual and usual[3] == "start"  # "class 10 to 12" can only be a time
    free = lambda found: all(found.end() <= a or found.start() >= b for a, b in cut)

    for found in filter(free, RANGE.finditer(text)):
        first, last = _options(found, 1), _options(found, 2)
        if start is None and first and last and (found["from"] or _marked(found, 1) or _marked(found, 2)
                               or clear and found.end() == len(text) and not COUNTED.search(text[:found.start()])):
            if len(last) == 1:  # "9 to 3 pm": the 9 that is nearest before
                start = min(first, key=lambda s: (last[0] - s - 1) % 1440)
            else:
                start = _choose(first, text, usual_time, SESSION)
            minutes = min((end - start - 1) % 1440 + 1 for end in last)
            kind, said, cut = SESSION, said | {"kind", "start", "minutes"}, [*cut, found.span()]
            break
    by = BY.search(text)
    if start is None:
        for found in filter(free, SINGLE.finditer(text)):
            options = _options(found, 1)
            if options and (_marked(found, 1) or (found["at"] and found["end"] is not None)):
                if by and kind != MOMENT:
                    kind, said = DEADLINE, said | {"kind"}
                start = written = _choose(options, text, usual_time, kind)
                cut.append(found.span())
                break
    if by and said_day and kind != MOMENT and "start" not in said:
        kind, said = DEADLINE, said | {"kind"}

    title = _title(text, cut, start is not None)
    before, by_ai = _before(title, known), None
    sure = bool(before or usual or mine.get("kind") or "kind" in said)
    if not sure and ai and title:
        by_ai = ai(title)
    if by_ai:
        before = by_ai["kind"], by_ai["time"], by_ai["minutes"], FILL_IN.get(by_ai["kind"], "")
    if before and ("kind" not in said or before[0] == kind):
        kind, usual = before[0], before
    kind = kind or SESSION
    if mine.get("kind"):
        kind, said = mine["kind"], said | {"kind"}
    elif mine.get("due"):
        kind = SESSION if mine.get("start") else DEADLINE
    elif (kind == DEADLINE and mine.get("start")) or (kind == MOMENT and mine.get("minutes")):
        kind = SESSION
    if usual and usual[0] != kind:
        usual = None
    if kind == DEADLINE:
        due_time, start = start, None
        said |= {"due"} if due_time is not None or said_day else set()
    elif start is not None:
        said.add("start")
    _, time, long, needs = usual or (kind, "", None, FILL_IN.get(kind, ""))

    day = as_day(day)
    line_day = max(said_day or day, today)
    if kind == DEADLINE:
        due = ""
        if due_time is not None or said_day or time:
            clock, over = DAY_END if due_time in (None, 0) else _clock(due_time), ""
            if datetime.fromisoformat(f"{due_day or line_day}T{clock}").timestamp() <= now:
                line_day, due_day, over = (due_day or line_day) + timedelta(days=1), None, suggests(clock) if written is not None else ""
            due = f"{due_day or line_day}T{clock}"
        return _answer(title, kind, day if day >= today else today, "", minutes or long or 60, due, said, needs if not due else "", sure, by_ai, over if due else "")
    usually = start is None and time
    if usually:
        start = _minutes(time)
        if start < 720 and LATE.search(text):  # an evening walk
            start += 720
    clock = _clock(start) if start is not None else ""
    clock, minutes = mine.get("start") or clock, mine.get("minutes") or minutes
    minutes = None if kind == MOMENT else minutes or long or 60
    over = ""
    if clock and has_passed(at(line_day, clock, hours), now):
        own = mine.get("start")
        if has_passed(at(line_day, clock, hours) + (minutes or 0) * 60, now) or written is not None and not own:  # it has passed today
            if not said_day or not own:
                line_day, over = line_day + timedelta(days=1), "" if own or usually else suggests(clock)
        elif usually and not own:  # a usual time that isn't over yet: any free time today is better
            clock = ""
    return _answer(title, kind, line_day, clock, minutes, "", said, "" if clock else needs, sure, by_ai, over)


def _answer(title, kind, day, start, minutes, due, said, needs, sure, by_ai, over):
    return {"title": title, "kind": kind, "day": day.isoformat(), "start": start, "minutes": minutes, "due": due,
            "said": sorted(said), "passed": over, "needs": needs, "sure": sure, "by": "Sarvam 105B" if by_ai else ""}


def _title(text, cut, timed):
    """The words without the times that now stand in their own cells."""
    if timed:
        cut = cut + [m.span() for words in (EARLY, LATE) for m in words.finditer(text)]
    rest = "".join(" " if any(a <= n < b for a, b in cut) else c for n, c in enumerate(text))
    if cut:
        rest = re.sub(r"\b(?:tak|by|before|till|until|at|on|from|for|due|se)\s*$|^\s*(?:tak|by|at|on|from|for)\b|\btak\b", " ", rest, flags=re.I)
    rest = " ".join(rest.split()).strip(" ,.-")
    rest = rest if re.search(r"\w", rest) else text
    return rest[:1].upper() + rest[1:] if rest[:2].islower() else rest
