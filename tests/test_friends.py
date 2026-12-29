"""ADA's side of Friends, with a pretend Supabase. The database itself is tested in friends_sql.test.mjs."""
import json
import re
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace as NS

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import friends as my_friends
from backend import lines, rules
from backend.cards import FRIENDS, NOTICE, Card
from backend.focus.engine import Event
from backend.friends import CLOCK, DAYS, NOT_NOW, NOT_THERE, SIGN_IN, WAIT, Friends, clean_code, clean_name, points, remark
from backend.planner.planner import Planner, Refused
from backend.planner.schedule import SESSION, Task, day_of
from backend.server import create_app
from backend.store import Store

TODAY = date(2026, 12, 30)  # a Wednesday
SQL = (Path(my_friends.__file__).parent / "dashboard" / "friends.sql").read_text(encoding="utf-8")
PAGE = (Path(my_friends.__file__).parent / "dashboard" / "index.html").read_text(encoding="utf-8")
ADA = {"X-ADA-Client": "test"}
CODE = "ABCDE23456"
at = lambda hour, minute=0, day=TODAY: datetime(day.year, day.month, day.day, hour, minute).timestamp()
numbers = lambda minutes=0, tasks=0, scrolls=0: {"minutes": minutes, "tasks": tasks, "scrolls": scrolls, "points": points(minutes, tasks, scrolls)}


def person(name, week, today=0, streak=0):
    return {"id": "1", "name": name, "week": {**numbers(), "points": week}, "today": numbers(today), "streak": streak}


class Online:
    """Answers like friends.sql, for one account."""
    def __init__(self):
        self.on, self.hidden, self.fail, self.asked, self.board, self.days, self.told, self.today = False, False, None, [], [], {}, False, TODAY.isoformat()
        self.wait = self.full = False
        self.name, self.messages, self.streak, self.week = "", True, 0, 0

    def post(self, url, json=None, headers=None):
        name = url.partition("/rpc/ada_friends")[2]
        self.asked.append((name, json))
        assert headers == {"apikey": "k", "Authorization": "Bearer t"}
        if self.fail in (httpx.ConnectTimeout, httpx.ConnectError):
            raise self.fail("no")
        return httpx.Response(self.fail or 200, json=None if self.fail else getattr(self, "at" + name)(json), request=httpx.Request("POST", url))

    def at(self, what):
        if not self.on:
            return {"on": False}
        found = {"on": True, "name": self.name, "code": CODE, "messages": self.messages, "since": "2026-12-29", "today": self.today, "hidden": self.hidden, "friends": [], "asks": [], "blocked": []}
        return found if self.hidden else {**found, "me": person(self.name, self.week, streak=self.streak), "board": self.board, "days": self.days}

    def at_set(self, what):
        self.on, self.name, self.messages = True, what["name"], what["messages"]

    def at_off(self, what):
        self.on = False

    def at_hide(self, what):
        self.hidden = what["hide"]

    def at_ask(self, what):
        return {"wait": self.wait}

    def at_answer(self, what):
        return {"full": self.full}

    def at_tell(self, what):
        first, self.told = not self.told, True
        return first

    at_report = at_code = lambda self, what: None

    def sent(self, name):
        return [what for asked, what in self.asked if asked == name]


@pytest.fixture
def world(tmp_path):
    w = NS(now=at(12), online=Online(), said=[], quiet=True, store=Store(tmp_path))
    w.sync = NS(on=True, state={"url": "https://x", "key": "k", "email": "me"}, token="t")
    w.planner = Planner(w.store, clock=lambda: w.now, run=lambda job, *args: job(*args))
    w.tracker = my_tracker(w.store)
    w.friends = Friends(w.store, w.sync, w.tracker, w.planner, lambda: w.quiet, lambda *said: w.said.append(said), lambda: w.now, w.online)
    return w


def my_tracker(store):
    from backend.focus.tracker import Tracker
    return Tracker(store)


def study(world, start, minutes, app="code.exe"):
    session = world.store.open_session(start)
    world.store.add_event(session, Event(start, start + minutes * 60, app))
    world.store.close_session(session, start + minutes * 60)


def turn_on(world):
    world.friends.turn_on("Yash", True)
    world.online.asked.clear()


# --- The rules ---

def test_the_rule_is_the_same_here_and_in_the_database():
    rule = re.search(r"select (greatest\(0,.+)\n", SQL)[1]
    for minutes in (0, 1, 24, 359, 360, 361, 1440):
        for tasks in (0, 1, 5, 6):
            for scrolls in (0, 10, 11, 60, 700):
                assert points(minutes, tasks, scrolls) == eval(rule, {"greatest": max, "least": min, "minutes": minutes, "tasks": tasks, "scrolls": scrolls})


def test_the_page_tells_the_rules_that_the_code_has():
    rules_text = PAGE[PAGE.index("How the points work"):PAGE.index("friends-asks-part")]
    assert points(1, 0, 0) == 1 and points(400, 0, 0) == 360 and "1 point for each minute" in rules_text and "at most 360 minutes" in rules_text
    assert points(0, 1, 0) == 20 and points(0, 9, 0) == 100 and "20 points for each finished task, for at most 5" in rules_text
    assert points(100, 0, 10) == 100 and points(100, 0, 11) == 98 and "Minus 2 points for each scroll after the first 10" in rules_text
    assert points(0, 0, 99) == 0 and "never goes below 0" in rules_text and "25 minutes" in rules_text and "minutes >= 25" in SQL


# --- What this laptop counts ---

def test_minutes_are_counted_by_the_minute_and_by_the_day(world):
    study(world, at(23, 30, TODAY - timedelta(1)), 60)      # half of it was yesterday
    study(world, at(10), 45)
    study(world, at(10, 30), 45)                            # the same quarter of an hour twice
    found = {day["day"]: int(day["studied"], 16).bit_count() for day in world.friends._numbers(DAYS)}
    assert len(found) == 8 and found["2026-12-29"] == 30 and found["2026-12-30"] == 30 + 75
    today = world.friends._numbers(1)[0]["studied"]
    assert len(today) == 360 and f"{int(today, 16):01440b}"[600:675] == "1" * 75, "the first bit is midnight"


def test_only_effective_study_counts(world):
    study(world, at(9), 30, "steam.exe")
    world.store.set("groups", {"steam.exe": "distraction"})
    assert int(world.friends._numbers(1)[0]["studied"], 16) == 0


def test_finished_tasks_count_on_the_day_i_finished_them(world):
    for title in ("a", "b", "c"):
        world.planner.add([Task(title, SESSION, str(day_of(world.now, world.planner.hours())), 30)])
    ids = [task.id for task in world.planner.plan.tasks.values()]
    for own_id in ids[:2]:
        world.planner.finish(own_id)
    assert world.friends._numbers(1)[0]["tasks"] == 2
    world.now += 86400
    assert [day["tasks"] for day in world.friends._numbers(2)] == [2, 0]


def test_scrolls_are_counted_from_the_day_friends_is_on(world):
    world.friends.scrolled()
    world.friends.tick()
    assert world.friends._numbers(1)[0]["scrolls"] == 0
    turn_on(world)
    for _ in range(4):
        world.friends.scrolled()
    world.friends.tick()
    assert world.friends._numbers(1)[0]["scrolls"] == 4 and Store(world.store.folder).get("friends")["scrolls"] == {"2026-12-30": 4}
    world.now += 9 * 86400
    world.friends.scrolled()
    world.friends.tick()
    assert list(world.store.get("friends")["scrolls"]) == ["2027-01-08"], "old days are forgotten"


def test_a_backup_does_not_make_another_laptop_this_one(world):
    turn_on(world)
    laptop = world.store.get("friends")["laptop"]
    assert re.fullmatch("[0-9a-f]{6}", laptop) and "friends" not in world.store.dump()["settings"]
    world.store.forget()
    assert world.store.get("friends") is None


# --- What is sent, and when ---

def test_nothing_leaves_the_laptop_without_an_account(world):
    world.sync.on, world.sync.state = False, {}
    world.friends.tick()
    with pytest.raises(Refused, match=SIGN_IN[:10]):
        world.friends.turn_on("Yash", True)
    found = world.friends.look()
    assert world.online.asked == [] and not found["signed_in"] and found["found"] is None and found["preview"]["week"]["points"] == 0


def test_off_sends_no_numbers(world):
    study(world, at(10), 45)
    for _ in range(100):
        world.friends.tick()
        world.now += 60
    assert [name for name, _ in world.online.asked] == ["", ""], "one small question an hour, if another laptop turned it on"
    assert all(list(what) == ["ahead"] for _, what in world.online.asked)


def test_the_preview_is_what_friends_then_see(world):
    study(world, at(10), 45)
    study(world, at(10, 0, TODAY - timedelta(1)), 90)
    assert world.friends.look()["preview"] == {"today": {"minutes": 45, "tasks": 0, "scrolls": 0}, "week": {"minutes": 45, "tasks": 0, "scrolls": 0, "points": 45}, "streak": 1}


def test_on_sends_these_numbers_and_nothing_else(world):
    study(world, at(10), 45)
    world.planner.add([Task("Secret task", SESSION, "2026-12-30", 30, notes="secret", link="https://secret.example")])
    turn_on(world)
    world.friends.tick()
    world.now += 301
    world.friends.tick()
    [report] = world.online.sent("_report")
    assert set(report) == {"laptop", "days", "ahead"} and [set(day) for day in report["days"]] == [{"day", "studied", "tasks", "scrolls"}] * 2
    assert [day["day"] for day in report["days"]] == ["2026-12-29", "2026-12-30"], "nothing from before I turned it on"
    assert not re.search("(?i)secret|code.exe|Yash", json.dumps(world.online.asked))


def test_another_laptop_turned_it_on(world):
    world.friends.tick()
    world.online.on = True
    world.now += 3601
    world.friends.tick()
    assert len(world.online.sent("_report")) == 1 and world.store.get("friends")["on"]


def test_hidden_sends_nothing_and_says_nothing(world):
    turn_on(world)
    world.friends.do("_hide", hide=True, ahead=0)
    world.online.asked.clear()
    world.now += 301
    world.friends.tick()
    assert [name for name, _ in world.online.asked] == [""] and "board" not in world.friends.look()["found"] and world.said == []


def test_offline_days_are_sent_later(world):
    turn_on(world)
    study(world, at(13), 50)
    world.online.fail = httpx.ConnectTimeout
    world.now = at(20)
    world.friends.tick()
    assert world.friends.trouble == NOT_NOW
    world.now, world.online.fail, world.online.today = at(9, 0, TODAY + timedelta(3)), None, "2027-01-02"
    world.friends.tick()
    sent = {day["day"]: int(day["studied"], 16).bit_count() for day in world.online.sent("_report")[-1]["days"]}
    assert sent["2026-12-30"] == 50 and sent["2027-01-02"] == 0 and world.friends.trouble == ""


def test_it_asks_less_often_while_it_does_not_work(world):
    turn_on(world)
    world.online.fail = 500
    for _ in range(6 * 60):
        world.now += 60
        world.friends.tick()
    assert len(world.online.asked) < 20


def test_the_tables_are_not_there_yet(world):
    world.online.fail = 404
    world.friends.tick()
    assert world.friends.look()["trouble"] == NOT_THERE and world.friends.wait == my_friends.OFF_EVERY


def test_it_never_renews_the_sign_in(world):
    """A refresh token works only once, so a second user of it would sign me out."""
    world.sync.token = ""
    world.friends.tick()
    assert world.online.asked == []
    source = Path(my_friends.__file__).read_text(encoding="utf-8")
    assert "refresh_token" not in source and "credentials" not in source and "sync.working" not in source and "_sign_in" not in source


def test_another_account_never_sees_the_old_board(world):
    turn_on(world)
    world.online.board = [person("Aman", 10)]
    world.now += 301
    world.friends.tick()
    assert world.friends.look()["found"]["board"]
    world.sync.state = {**world.sync.state, "email": "other"}
    assert world.friends.look()["found"] is None
    world.online.on = False
    world.friends.tick()
    assert world.friends.look()["found"] == {"on": False}
    world.sync.on = False
    assert world.friends.look()["found"] is None


def test_a_wrong_date_is_said(world):
    turn_on(world)
    world.online.today = "2026-12-25"
    world.now += 301
    world.friends.tick()
    assert world.friends.look()["trouble"] == CLOCK


# --- Names and codes ---

def test_names():
    assert clean_name("  Yash   G ") == "Yash G" and clean_name("यश") == "यश" and clean_name("a\u202eb") == "a b"
    for bad in ("", "a", "x" * 21, "me@example.com", "\u200b\u200b\u200b"):
        with pytest.raises(Refused):
            clean_name(bad)


def test_codes():
    assert clean_code(" abcde-23456 ") == CODE
    for bad in ("", "ABCDE", "ABCDE-23450", "ABCDE-2345I", CODE + "7", "me@example.com"):
        with pytest.raises(Refused):
            clean_code(bad)


def test_asking(world):
    turn_on(world)
    world.friends.add("zzzzz-zzzzz")
    assert world.online.sent("_ask") == [{"code": "ZZZZZZZZZZ"}]
    with pytest.raises(Refused, match="your own"):
        world.friends.add(CODE)
    world.online.wait = True
    with pytest.raises(Refused, match=WAIT[:20]):
        world.friends.add("ZZZZZZZZZZ")


# --- What the robot says ---

def found(mine=0, board=(), days=None, streak=0):
    return {"me": person("Yash", mine, streak=streak), "board": list(board), "days": days or {}}


def week(first, *days):
    return {(first + timedelta(n)).isoformat(): day for n, day in enumerate(days)}


MONDAY = date(2026, 12, 28)
GOOD = {**week(MONDAY - timedelta(7), numbers(50), numbers(50), numbers(50)), **week(MONDAY, numbers(50), numbers(50), numbers(20))}


def test_the_example_of_a_friend_just_ahead():
    board = [person("Aman", 125, today=120), person("Ria", 40, today=40)]
    assert remark(found(100, board), TODAY) == ("friends.catch_up", {"name": "Aman", "minutes": 120, "need": 25})
    text = lines.say("english", "friends.catch_up", name="Aman", length=lines.long_length("english", 120), need=25)
    assert text == "Aman studied 2 hours today. 25 more minutes and you catch up."
    assert lines.long_length("english", 61) == "1 hour 1 minute" and lines.long_length("english", 0) == "0 minutes"


def test_minutes_that_only_make_up_for_scrolls_are_counted_too():
    board = [person("Aman", 125, today=120), person("Ria", 40)]
    days = {TODAY.isoformat(): {"minutes": 0, "tasks": 0, "scrolls": 20, "points": 0}}
    assert remark(found(100, board, days), TODAY)[1]["need"] == 25 + 20


def test_nobody_is_sent_past_six_hours_or_after_someone_far_away():
    board = [person("Aman", 125, today=120), person("Ria", 40)]
    assert remark(found(100, board, {TODAY.isoformat(): numbers(350)}), TODAY) is None
    assert remark(found(100, [person("Aman", 200, today=120), person("Ria", 40)]), TODAY) is None


def test_if_i_am_last_only_my_own_last_week_counts():
    board = [person("Aman", 125, today=120), person("Ria", 140, today=60)]
    days = {**week(MONDAY - timedelta(7), numbers(50, 0, 20), numbers(50), numbers(0)), **week(MONDAY, numbers(50, 0, 6), numbers(50), numbers(0))}
    assert remark(found(100, board, days), TODAY) == ("friends.scrolled_less", {"count": 14})
    assert remark(found(100, board), TODAY) is None, "and without a last week, nothing at all"


def test_in_a_bad_week_too():
    board = [person("Aman", 125, today=120), person("Ria", 10)]
    days = {**week(MONDAY - timedelta(7), numbers(90), numbers(90), numbers(60)), **week(MONDAY, numbers(50), numbers(50), numbers(100))}
    assert remark(found(100, board, days), TODAY) == ("friends.own_week", {"need": 40})


def test_more_study_than_last_week_counts_full_days_only():
    days = {**week(MONDAY - timedelta(7), numbers(50), numbers(50)), **week(MONDAY, numbers(80), numbers(50), numbers(5))}
    assert remark(found(135, (), days), TODAY) == ("friends.studied_more", {"minutes": 30})
    assert remark(found(80, (), days), MONDAY) is None, "on Monday there is nothing to compare yet"


def test_a_week_with_missing_days_is_not_compared():
    days = {**week(MONDAY - timedelta(6), numbers(50, 0, 40)), **week(MONDAY, numbers(50), numbers(50))}
    assert remark(found(100, (), days), TODAY) is None


def test_a_streak():
    assert remark(found(60, (), {TODAY.isoformat(): numbers(30)}, streak=5), TODAY) == ("friends.streak", {"count": 5})
    assert remark(found(60, (), {TODAY.isoformat(): numbers(5)}, streak=5), TODAY) is None


@pytest.mark.parametrize("code", lines.LANGUAGES)
def test_no_line_is_unkind(code):
    own = lines.LANGUAGES[code]["lines"]
    said = " ".join(text for key, text in own.items() if key.startswith("friends."))
    assert not re.search(r"(?i)\b(lazy|loser|worst|shame|bad|fail\w*|behind|last place|only)\b", said)


def test_once_a_day_and_only_when_it_is_quiet(world):
    world.online.board, world.online.week = [person("Aman", 125, today=120), person("Ria", 40)], 100
    world.quiet = False
    world.friends.turn_on("Yash", True)
    world.now += 301
    world.friends.tick()
    assert world.said == [] and not world.online.sent("_tell"), "the message of today isn't used up"
    world.quiet = True
    for _ in range(5):
        world.now += 301
        world.friends.tick()
    assert world.said == [("friends.catch_up", {"name": "Aman", "minutes": 120, "need": 25})]


def test_i_can_turn_the_messages_off(world):
    world.online.board, world.online.week = [person("Aman", 125, today=120), person("Ria", 40)], 100
    world.friends.turn_on("Yash", False)
    world.now += 301
    world.friends.tick()
    assert world.said == [] and not world.online.sent("_tell")


# --- The page ---

@pytest.fixture
def page(world, monkeypatch):
    from backend import credentials, startup
    monkeypatch.setattr(credentials, "delete", lambda: None)
    monkeypatch.setattr(startup, "turn", lambda on: None)
    world.sync.turn_off = lambda: setattr(world.sync, "on", False)
    app = create_app(world.store, tracker=world.tracker, planner=world.planner, sync=world.sync, friends=world.friends)
    return TestClient(app, base_url="http://127.0.0.1:8765", headers=ADA)


def test_everything_on_the_page(world, page):
    assert page.get("/api/friends").json()["found"] is None
    found = page.put("/api/friends", json={"name": " Yash ", "messages": True}).json()
    assert found["found"]["on"] and found["found"]["name"] == "Yash" and found["preview"] is None
    assert page.put("/api/friends/hide", json={"on": True}).json()["found"]["hidden"] and not page.put("/api/friends/hide", json={"on": False}).json()["found"]["hidden"]
    assert page.post("/api/friends/code").status_code == 200 and page.post("/api/friends/ask", json={"code": "ZZZZZ-ZZZZZ"}).status_code == 200
    own_id = "0b0e7a54-7a55-4f0e-9a0c-0d5a4c0b8f11"
    for what in ("accept", "no", "remove", "block", "unblock"):
        assert page.post(f"/api/friends/{own_id}", json={"what": what}).status_code == 200
    assert [what["what"] for what in world.online.sent("_answer")] == ["accept", "no", "remove", "block", "unblock"]
    assert page.post(f"/api/friends/{own_id}", json={"what": "else"}).status_code == 422 and page.post("/api/friends/1", json={"what": "no"}).status_code == 422
    world.online.full = True
    assert "20 friends" in page.post(f"/api/friends/{own_id}", json={"what": "accept"}).json()["detail"]
    assert not page.delete("/api/friends").json()["found"]["on"]


def test_another_website_can_not_ask(page):
    for method in ("GET", "PUT", "DELETE"):
        assert page.request(method, "/api/friends", headers={"X-ADA-Client": ""}).status_code in (403, 200, 422)
    bare = TestClient(page.app, base_url="http://127.0.0.1:8765")
    assert bare.get("/api/friends").status_code == bare.delete("/api/friends").status_code == 403


def test_the_page_says_what_went_wrong(world, page):
    world.online.fail = httpx.ConnectError
    answer = page.put("/api/friends", json={"name": "Yash", "messages": True})
    assert answer.status_code >= 400 and answer.json()["detail"] == NOT_NOW


def test_done_but_no_news_afterwards(world):
    turn_on(world)
    ask, world.friends._ask = world.friends._ask, lambda function, **what: ask(function, **what) if function == "_hide" else (_ for _ in ()).throw(Refused(NOT_NOW))
    world.friends.do("_hide", hide=True, ahead=0)
    assert world.friends.look()["found"] is None, "an old board must not stay on the screen after I hid it"


def test_delete_my_data_forgets_friends_here(world, page):
    turn_on(world)
    world.friends.scrolled()
    assert page.post("/api/forget").status_code == 200
    world.friends.tick()
    assert world.store.get("friends") is None and page.get("/api/friends").json()["found"] is None


def test_the_page_never_waits_for_the_internet(world, page):
    world.online.post = lambda *a, **k: time.sleep(5)
    started = time.monotonic()
    assert page.get("/api/friends").status_code == 200 and time.monotonic() - started < 2


# --- An error here must never affect the lock, the timetable or sync ---

def test_an_error_does_not_end_the_thread(world, monkeypatch):
    stopping, turns = threading.Event(), []
    monkeypatch.setattr(world.friends, "tick", lambda: turns.append(1) or (stopping.set() if len(turns) > 2 else 1 / 0))
    monkeypatch.setattr(stopping, "wait", lambda seconds: stopping.is_set())
    world.friends.run(stopping)
    assert len(turns) == 3


@pytest.fixture
def whole(tmp_path, monkeypatch):
    """All of ADA, but without windows."""
    monkeypatch.setenv("ADA_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(app_module.sarvam, "meter", app_module.sarvam.meter)
    monkeypatch.setattr(app_module, "mic_in_use", lambda *what: False)
    monkeypatch.setattr(app_module, "is_night", lambda *when: False)
    return app_module.App()


def shorts(app, *urls):
    app.reader = NS(in_text_box=lambda: False, is_private=lambda hwnd: False)
    app.blocker = NS(hold=lambda *a, **k: None, release=lambda: None)
    app.media = NS(pause=lambda title: None, channel=lambda title: "")
    app.keep_out, app.next_pause, app.told_at, app.kept_out_since = lambda *a: None, 0, 0, None
    return [app.look_at_page(1, "x", NS(tab=1, url=f"youtube.com/shorts/{url}", typed=False, area=(0, 0, 9, 9))).locked for url in urls]


def test_the_lock_works_if_friends_is_broken(whole):
    shorts(whole, "a", "b", "b")
    assert len(whole.friends.fresh) == 1, "the first one is free, and staying isn't scrolling"
    whole.friends = NS()
    assert shorts(whole, "c", "d")[-1] and rules.is_locked(whole.store.get("shorts"), time.time() * 1000)


def test_a_hanging_friends_holds_no_lock_of_the_others(whole):
    """While its request hangs, the timetable, the study session and sync's own lock are free."""
    hangs, go_on = threading.Event(), threading.Event()
    whole.sync.state, whole.sync.token = {"url": "https://x", "key": "k", "email": "me", "changed": {}}, "t"
    whole.friends.http = NS(post=lambda *a, **k: (hangs.set(), go_on.wait(10), 1 / 0))
    thread = threading.Thread(target=lambda: pytest.raises(ZeroDivisionError, whole.friends.tick), daemon=True)
    thread.start()
    assert hangs.wait(5)
    try:
        for lock in (whole.planner.lock, whole.tracker.lock, whole.store.lock, whole.goals.lock, whole.sync.working):
            assert lock.acquire(timeout=1)
            lock.release()
        whole.friends.scrolled()
    finally:
        go_on.set()
        thread.join(5)


def test_when_the_robot_may_speak(whole, monkeypatch):
    whole.away = 0.0, False
    assert whole.nothing_else_matters()
    card = Card(FRIENDS, None, ("friends.streak", {"count": 5}))
    assert whole.still_there(card) and whole.reply_to(card) is None, "a friend's name never goes to Sarvam"
    whole.tracker.session = 1
    assert not whole.nothing_else_matters() and not whole.still_there(card)
    whole.tracker.session = None
    for name, value in (("mic_in_use", lambda *what: True), ("mic_in_use", lambda *what: 1 / 0), ("is_night", lambda *when: True)):
        with monkeypatch.context() as patch:
            patch.setattr(app_module, name, value)
            assert not whole.nothing_else_matters(), name
    whole.away = 90.0, False
    assert not whole.nothing_else_matters()
    whole.away = 0.0, False
    now = int(time.time() * 1000)
    whole.feed.state = {"scrolls": 3, "window_start": now, "locked_until": now + 60_000, "seen": []}
    assert not whole.nothing_else_matters()


def test_the_card_does_not_push_a_planner_card_away(whole):
    whole.away = 0.0, False
    shown = []
    whole.overlay = NS(show_card=lambda *what: shown.append(what))
    whole.deck.add(Card(NOTICE, None, {"title": "x"}))
    whole.deck.add(Card(FRIENDS, None, ("friends.catch_up", {"name": "Aman {x}", "minutes": 120, "need": 25})))
    assert whole.deck.next(whole.still_there).kind == NOTICE
    whole.deck.closed()
    whole.show_card(*whole.deck.next(whole.still_there), "", {})
    assert shown[0][2] == "Aman {x} studied 2 hours today. 25 more minutes and you catch up."
