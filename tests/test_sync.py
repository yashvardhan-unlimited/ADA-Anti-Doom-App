"""Two laptops with a pretend Supabase between them. It follows the same rules as dashboard/sync.sql."""
import json
import threading
from dataclasses import replace
from types import SimpleNamespace as NS

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import sync
from backend.goals import Goals
from backend.planner.planner import Planner, Refused
from backend.planner.schedule import DONE, MOMENT, PLANNED, SESSION, Task, day_of
from backend.server import Settings, create_app
from backend.store import Store
from backend.sync import Sync

NOW = 1_798_434_000.0  # 28 December 2026, 10:30 in India
ADA = {"X-ADA-Client": "test"}
URL, KEY = "https://abcdefghijklmnop.supabase.co", "sb_publishable_x"


class Supabase:
    def __init__(self):
        self.rows, self.rev, self.epoch, self.fail, self.refresh, self.token, self.asked, self.bodies = {}, 0, "e1", None, 0, 0, 0, []
        self.signup = 200, {"access_token": "t", "refresh_token": "r"}

    def post(self, url, json=None, headers=None):
        self.asked += 1
        self.bodies.append(json)
        assert headers["apikey"] == KEY
        if self.fail is TimeoutError:
            raise httpx.ConnectTimeout("no")
        path = url.removeprefix(URL)
        code, found = (self.fail, {}) if self.fail else self.answer(path, json, headers)
        return httpx.Response(code, json=found, request=httpx.Request("POST", url))

    def answer(self, path, body, headers):
        body = json.loads(json.dumps(body))
        if path == "/auth/v1/signup":
            return self.signup
        if path.startswith("/auth/"):
            if "password" in path and body["password"] != "right" or "refresh" in path and not body["refresh_token"].startswith("r"):
                return 400, {}
            self.refresh += 1
            self.token += 1
            return 200, {"access_token": f"t{self.token}", "refresh_token": f"r{self.refresh}", "expires_in": 3600}
        if not headers["Authorization"].startswith("Bearer t"):
            return 401, {}
        if path.endswith("ada_delete"):
            self.rows, self.epoch = {}, self.epoch + "x"
            return 200, None
        if body["known"] not in (None, self.epoch):
            return 200, {"gone": True}
        assert len(body["changes"]) <= 500
        found, saved = sorted((r for r in self.rows.values() if r["rev"] > body["since"]), key=lambda r: r["rev"]), []
        for one in body["changes"]:
            key = one["kind"], one["id"]
            if self.rows.get(key, {"rev": 0})["rev"] == one["rev"]:
                self.rev += 1
                self.rows[key] = {**one, "rev": self.rev}
                saved.append({"kind": one["kind"], "id": one["id"], "rev": self.rev})
        return 200, {"epoch": self.epoch, "rows": found, "saved": saved}


class Laptop:
    def __init__(self, folder, online, clock):
        self.secret, self.changed = {}, 0
        self.store = Store(folder)
        self.store.set("settings", {"name": "Yash", "weekday": ["00:00", "23:30"], "weekend": ["00:00", "23:30"]})
        self.planner = Planner(self.store, clock=lambda: clock.now, run=lambda job, *args: job(*args))
        self.goals = Goals(self.store, clock=lambda: clock.now)
        self.day = {"day": "2026-12-28", "left": 3}
        self.sync = Sync(self.store, self.planner, self.goals, lambda: setattr(self, "changed", self.changed + 1), lambda s: Settings(**s), lambda: clock.now, online,
                         NS(read=self.secret.get, write=lambda value, name: self.secret.update({name: value}), delete=lambda name: self.secret.pop(name, None)), lambda: self.day)

    def add(self, title, **more):
        return self.planner.add([Task(title, SESSION, str(day_of(NOW, self.planner.hours())), 60, **more)])[0]

    def titles(self):
        return sorted(t.title for t in self.planner.plan.tasks.values() if not t.deleted)

    def task(self, title):
        return next(t for t in self.planner.plan.tasks.values() if t.title == title)

    def times(self):
        return {self.planner.plan.tasks[b.task].title: b.start for b in self.planner.plan.blocks if b.state == PLANNED}


class Clock:
    now = NOW


@pytest.fixture
def world(tmp_path):
    clock, online = Clock(), Supabase()
    one, two = Laptop(tmp_path / "1", online, clock), Laptop(tmp_path / "2", online, clock)
    w = NS(clock=clock, online=online, one=one, two=two)

    def both(times=2):
        for _ in range(times):
            clock.now += 1
            one.sync.now(), two.sync.now()
        assert not one.sync.trouble and not two.sync.trouble
    w.both = both
    for laptop in (one, two):
        laptop.sync.connect(URL + "/", KEY, "me@example.com", "right")
    return w


def test_a_task_from_one_laptop_is_on_the_other(world):
    world.one.add("DSA", notes="Trees", priority="high")
    world.both()
    assert world.two.task("DSA") == world.one.task("DSA") and world.two.times() == world.one.times()
    world.two.planner.finish(world.two.task("DSA").id)
    world.both()
    assert world.one.task("DSA").state == DONE
    world.one.planner.delete(world.one.task("DSA").id)
    world.both()
    assert world.two.titles() == [] and Store(world.two.store.folder).load_plan() == ([], [])


def test_nothing_is_sent_when_nothing_changed(world):
    world.one.add("DSA")
    world.both()
    rev = world.online.rev
    world.both(5)
    assert world.online.rev == rev, "two laptops must not correct each other forever"
    asked = world.online.asked
    world.one.sync.tick()
    assert world.online.asked == asked
    world.clock.now += 3
    world.one.add("OS")
    world.one.sync.tick()
    assert world.online.asked > asked and world.online.rev > rev, "but my change goes at once"


def test_both_change_different_things_without_internet(world):
    world.one.add("DSA", not_before=NOW + 3600), world.two.add("OS", not_before=NOW + 3600)
    world.one.goals.add("week", "Run twice", day_of(NOW, world.one.planner.hours()))
    world.both(3)
    assert world.one.titles() == world.two.titles() == ["DSA", "OS"]
    assert world.one.times() == world.two.times() and len(set(world.one.times().values())) == 2, "they don't overlap"
    assert world.two.goals.look()["week"][0]["text"] == "Run twice"


def test_the_newest_of_two_changes_wins(world):
    task = world.one.add("DSA")
    world.both()
    for laptop, title in ((world.two, "older"), (world.one, "newer")):
        world.clock.now += 5
        laptop.planner.edit(task, replace(laptop.planner.plan.tasks[task], title=title))
        laptop.sync._changes()  # what the clock does every two seconds, also offline
    world.two.sync.now(), world.one.sync.now(), world.two.sync.now()
    assert world.one.titles() == world.two.titles() == ["newer"]


def test_what_i_did_counts_more_than_what_ada_moved_later(world):
    task = world.one.add("DSA")
    world.both()
    world.one.planner.finish(task)
    world.one.sync._changes()
    world.clock.now += 5 * 3600  # the other laptop slept, and thinks that I missed it
    world.two.planner.tick(), world.two.planner.tick()
    assert world.two.planner.plan.tasks[task].moves or world.two.planner.plan.tasks[task].state != DONE
    world.two.sync._changes()
    for order in ((world.one, world.two), (world.two, world.one)):
        [laptop.sync.now() for laptop in order]
    world.both()
    assert world.one.planner.plan.tasks[task].state == world.two.planner.plan.tasks[task].state == DONE


def test_the_timetable_waits_for_news_after_a_night(world):
    assert world.two.sync.fresh()
    world.clock.now += 9 * 3600
    assert not world.two.sync.fresh()
    world.online.fail = TimeoutError
    world.two.sync.tick()
    assert world.two.sync.fresh(), "but not forever: ADA works without the internet"
    world.online.fail = None
    world.clock.now += 61
    world.two.sync.tick()
    assert world.two.sync.fresh() and not world.two.sync.trouble


def test_a_repeating_task_isnt_doubled(world):
    world.one.planner.add([Task("Gym", MOMENT, str(day_of(NOW, world.one.planner.hours())), start=NOW + 7200, repeat="daily")])
    world.both()
    for _ in range(3):
        world.clock.now += 86400
        world.one.planner.tick(), world.two.planner.tick()  # both make the copy for the new day
        world.both()
    days = [t.origin for t in world.one.planner.plan.tasks.values()]
    assert len(days) == len(set(days)) >= 9 and world.one.planner.plan.tasks.keys() == world.two.planner.plan.tasks.keys()


def test_undo_here_doesnt_delete_what_came_from_there(world):
    world.one.add("DSA")
    world.both()
    world.one.planner.drop(world.one.task("DSA").id)
    world.two.add("From two")
    world.both()
    world.one.planner.undo(world.one.planner.message()["undo"])
    world.both()
    assert world.two.titles() == world.one.titles() == ["DSA", "From two"] and world.two.task("DSA").state == "open"


def test_settings_come_along_but_not_those_of_one_laptop(world):
    now = world.one.store.get("settings")
    world.one.store.set("settings", {**now, "language": "hinglish", "speaker": "own:0a0a0a0a", "calls": 5, "voice": False})
    world.both()
    there = world.two.store.get("settings")
    assert there["language"] == "hinglish" and "speaker" not in there and "calls" not in there and "voice" not in there and world.two.changed == 1
    world.two.store.set("settings", {**there, "speaker": "girish_en_documentary"})
    world.both()
    assert world.one.store.get("settings")["speaker"] == "girish_en_documentary" and "0a0a0a0a" not in json.dumps(world.online.bodies)


def test_a_second_laptop_joins_with_its_own_tasks(world, tmp_path):
    world.one.add("DSA")
    world.one.store.set("settings", {**world.one.store.get("settings"), "name": "Yash G"})
    world.both()
    three = Laptop(tmp_path / "3", world.online, world.clock)
    three.add("Only here")
    three.sync.connect(URL, KEY, "me@example.com", "right")
    world.both()
    assert three.titles() == world.one.titles() == ["DSA", "Only here"] and three.store.get("settings")["name"] == "Yash G"


def test_many_tasks_go_in_pieces(world, monkeypatch):
    monkeypatch.setattr(sync, "AT_ONCE", 7)
    day = str(day_of(NOW, world.one.planner.hours()))
    world.one.planner.add([Task(f"T{n}", MOMENT, day, start=NOW + 3600 + n * 60) for n in range(40)])
    world.both()
    assert len(world.two.titles()) == 40


def test_without_internet_nothing_is_lost_and_ada_goes_on(world):
    world.online.fail = TimeoutError
    world.one.add("DSA")
    assert world.one.sync.now() == sync.NO_INTERNET and world.one.sync.look()["waiting"] == 1
    again = Sync(world.one.store, world.one.planner, world.one.goals, clock=lambda: world.clock.now, http=world.online, secrets=world.one.sync.secrets)  # ADA was restarted
    world.online.fail = None
    assert again.now() == "" and again.look()["waiting"] == 0
    world.two.sync.now()
    assert world.two.titles() == ["DSA"]


def test_the_sign_in_is_renewed_and_never_the_password_kept(world):
    before = world.online.token
    world.clock.now += 7200
    world.both(1)
    assert world.online.token == before + 2
    assert "right" not in json.dumps(world.one.store.get("sync")) + json.dumps(world.one.secret)
    world.one.secret[sync.SECRET] = "broken"
    world.clock.now += 7200
    assert world.one.sync.now() == sync.AGAIN and world.one.sync.on and world.one.sync.fresh()
    asked = world.online.asked
    world.clock.now += 100
    world.one.sync.tick()
    assert world.online.asked == asked, "it doesn't try again by itself"


@pytest.mark.parametrize("url, key, password, words", [
    ("http://abcdefghijklmnop.supabase.co", KEY, "right", "address"), ("https://evil.example", KEY, "right", "address"), (URL, "sb_secret_abc", "right", "secret"),
    (URL, "x.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.y", "right", "secret"), (URL, "", "right", "publishable"), (URL, KEY, "wrong", "password")])
def test_wrong_ways_to_connect(world, tmp_path, url, key, password, words):
    new = Laptop(tmp_path / "n", world.online, world.clock)
    with pytest.raises(Refused, match=words):
        new.sync.connect(url, key, "me@example.com", password)
    assert not new.sync.on and new.store.get("sync") is None


def test_missing_tables_are_named(world, tmp_path):
    new, ask = Laptop(tmp_path / "n", world.online, world.clock), world.online.answer
    world.online.answer = lambda path, *more: (404, {}) if "rpc" in path else ask(path, *more)
    with pytest.raises(Refused, match="setup text"):
        new.sync.connect(URL, KEY, "me@example.com", "right")


def test_after_the_online_copy_is_deleted_the_laptops_keep_theirs(world):
    world.one.add("DSA")
    world.both()
    world.one.sync.delete_online()
    assert not world.one.sync.on and world.online.rows == {} and world.one.secret == {}
    world.two.sync.now()
    assert not world.two.sync.on and world.two.sync.look()["trouble"] == sync.GONE and world.online.rows == {}
    assert world.one.titles() == world.two.titles() == ["DSA"]


@pytest.mark.parametrize("change", [
    {"kind": "other"}, {"start": "x"}, {"day": "soon"}, {"title": 5}, {"link": "javascript:alert(1)"}, {"minutes": -5}, {"id": "ffffffffffff"}, {"start": 10**12}])
def test_a_row_that_ada_cant_read_changes_nothing(world, change):
    task = world.one.add("DSA")
    world.both()
    row = world.online.rows["task", task]
    world.online.rev += 1
    world.online.rows["task", task] = {**row, "rev": world.online.rev, "data": {**row["data"], "task": {**row["data"]["task"], **change}}}
    broken = json.dumps(world.online.rows["task", task])
    world.two.add("OS")
    world.both()
    assert world.one.titles() == world.two.titles() == ["DSA", "OS"] and json.dumps(world.online.rows["task", task]) == broken


def test_fields_from_a_newer_ada_start_no_quarrel(world):
    task = world.one.add("DSA")
    world.both()
    row = world.online.rows["task", task]
    world.online.rev += 1
    world.online.rows["task", task] = {**row, "rev": world.online.rev, "data": {"blocks": row["data"]["blocks"], "task": {**row["data"]["task"], "title": "New", "colour": "red"}}}
    rev = world.online.rev
    world.both(4)
    assert world.one.titles() == ["New"] and world.online.rev == rev


def test_i_change_something_while_it_is_on_its_way(world):
    task, post = world.one.add("DSA"), world.online.post

    def slow(url, **more):
        answer = post(url, **more)
        world.online.post = post
        world.one.planner.edit(task, replace(world.one.planner.plan.tasks[task], title="Changed"))
        return answer
    world.online.post = slow
    world.both()
    assert world.two.titles() == world.one.titles() == ["Changed"]


# --- The page ---

@pytest.fixture
def page(world, monkeypatch):
    from backend import credentials, startup
    monkeypatch.setattr(credentials, "delete", lambda: None)
    monkeypatch.setattr(startup, "turn", lambda on: None)
    app = create_app(world.one.store, planner=world.one.planner, goals=world.one.goals, sync=world.one.sync)
    return TestClient(app, base_url="http://127.0.0.1:8765", headers=ADA)


def test_the_page_shows_and_turns_it_off(world, page):
    world.one.add("DSA")
    found = page.post("/api/sync").json()
    assert found["on"] and found["email"] == "me@example.com" and found["last"] and found["trouble"] == "" and KEY not in json.dumps(found)
    assert page.delete("/api/sync").status_code == 200 and not page.get("/api/sync").json()["on"]
    assert world.one.titles() == ["DSA"] and world.online.rows, "nothing is deleted"
    wrong = page.put("/api/sync", json={"url": URL, "key": KEY, "email": "me@example.com", "password": "secret99"})
    assert wrong.status_code == 422 or wrong.status_code == 409
    assert "password" in wrong.json()["detail"] and "secret99" not in wrong.text
    assert "ada_sync" in page.get("/sync.sql").text


def test_delete_my_data_leaves_the_other_laptop_alone(world, page):
    world.one.add("DSA")
    world.both()
    assert page.post("/api/forget").status_code == 200
    world.two.sync.now()
    assert world.two.titles() == ["DSA"] and not world.one.sync.on and world.one.store.get("sync") is None


def test_an_old_backup_deletes_nothing_on_the_other_laptop(world, page):
    world.one.add("Old")
    world.both()
    backup = page.get("/api/backup").json()
    assert "supabase" not in json.dumps(backup) and "me@example.com" not in json.dumps(backup)
    world.two.add("Newer")
    world.both()
    assert page.post("/api/backup", json=backup).status_code == 200
    world.both()
    assert world.one.titles() == world.two.titles() == ["Newer", "Old"]


def test_it_runs_beside_everything_else(world):
    stop = threading.Event()
    stop.wait = lambda seconds: bool(stop.set()) or world.online.asked > 99
    world.online.asked = 99
    world.one.sync.tick = lambda: setattr(world.online, "asked", 100) or 1 / 0  # an error ends nothing
    world.one.sync.run(stop)
    assert world.online.asked == 100


# --- Accounts and the website ---

def test_an_account_that_was_deleted_on_the_website(world, monkeypatch):
    world.one.add("DSA")
    answer = world.online.answer
    monkeypatch.setattr(world.online, "answer", lambda path, *more: (409, {"code": "23503"}) if "ada_sync" in path else answer(path, *more))
    world.one.sync.now()
    assert not world.one.sync.on and "deleted" in world.one.sync.look()["trouble"] and world.one.titles() == ["DSA"] and not world.one.secret


def test_i_only_need_my_email_and_password(world, tmp_path, monkeypatch):
    monkeypatch.setattr(sync, "PROJECT", {"url": "", "key": ""})
    new = Laptop(tmp_path / "3", world.online, world.clock)
    with pytest.raises(Refused, match="no project"):
        new.sync.connect("", "", "me@example.com", "right")
    assert new.sync.look()["ready"] is False
    monkeypatch.setattr(sync, "PROJECT", {"url": URL, "key": KEY})
    new.sync.connect("", "", "me@example.com", "right")
    assert new.sync.on and new.sync.look()["ready"]


def test_a_new_account_is_made_and_signed_in(world, tmp_path):
    new = Laptop(tmp_path / "3", world.online, world.clock)
    new.sync.connect(URL, KEY, " new@example.com ", "right", new=True)
    assert {"email": "new@example.com", "password": "right"} in world.online.bodies and new.sync.look()["email"] == "new@example.com"
    assert "right" not in json.dumps(new.store.dump()) and "right" not in json.dumps(new.store.get("sync"))


@pytest.mark.parametrize("answer, words", [
    ((200, {"id": "u"}), "open the link"), ((422, {"error_code": "weak_password"}), "too easy"), ((422, {"code": "user_already_exists"}), "Sign in instead"),
    ((422, {"error_code": "signup_disabled"}), "closed"), ((400, {"error_code": "email_address_not_authorized"}), "closed"), ((429, {}), "didn't make"), ((400, {}), "didn't make"), ((500, {}), "can't reach")])
def test_why_there_is_no_new_account(world, tmp_path, answer, words):
    new = Laptop(tmp_path / "3", world.online, world.clock)
    world.online.signup = answer
    with pytest.raises(Refused, match=words):
        new.sync.connect(URL, KEY, "new@example.com", "right", new=True)
    assert not new.sync.on and not new.secret


def test_todays_numbers_go_online_only_if_i_say_so(world):
    days = lambda: {key: row["data"] for key, row in world.online.rows.items() if key[1].startswith("day_")}
    world.both()
    assert days() == {}
    world.one.sync.share(True)
    world.two.sync.share(True)
    world.both()
    assert len(days()) == 2 and world.one.store.get("laptop") != world.two.store.get("laptop")
    before = world.online.rev
    world.both(3)
    assert world.online.rev == before  # they don't correct each other
    world.one.day = {"day": "2026-12-28", "left": 0}
    world.both()
    assert sorted(day["left"] for day in days().values()) == [0, 3]
    world.one.sync.share(False)
    world.both()
    assert [day and day["left"] for day in days().values()].count(None) == 1 and 3 in [day and day["left"] for day in days().values()]
    assert not world.one.changed and "day_" not in json.dumps(world.one.store.get("settings"))


def test_a_task_from_the_website_gets_a_time(world):
    """As web/my.js writes it: without a block."""
    task = {"title": "From my phone", "kind": "session", "day": str(day_of(NOW, world.one.planner.hours())), "minutes": 60, "start": None, "due": None, "priority": "high", "link": "", "notes": "",
            "not_before": None, "repeat": "never", "series": "", "origin": "", "state": "open", "short": None, "moves": 0, "reason": "", "missed": False, "asking": False, "finished": None,
            "deleted": False, "alarm": False, "id": "ab12cd34ef56"}
    world.online.rev += 1
    world.online.rows["task", task["id"]] = {"kind": "task", "id": task["id"], "data": {"task": task, "blocks": []}, "changed_at": NOW, "rev": world.online.rev}
    world.both(3)
    assert world.one.times() == world.two.times() and world.one.times()["From my phone"] >= NOW
    assert len(world.online.rows["task", task["id"]]["data"]["blocks"]) == 1


def test_the_numbers_of_a_day_hold_no_names(tmp_path):
    from backend.day import Day
    from backend.focus.screen import Screen
    from backend.focus.tracker import Tracker
    store, clock = Store(tmp_path), Clock()
    screen = Screen(store)
    for n in range(121):
        screen.record(NOW + n, 0, "instagram.com")
    day = Day(store, screen, Tracker(store), lambda: clock.now)
    clock.now = NOW + 121
    found = day.look()
    assert (found["screen"], found["span"], found["left"], found["locked_until"], found["day"]) == (2, 120, 3, 0, "2026-12-28") and "instagram" not in json.dumps(found)
    clock.now += 1
    assert day.look() is found  # not worked out again within the minute
    store.set("shorts", {"scrolls": 3, "window_start": NOW * 1000, "locked_until": (NOW + 3600) * 1000, "seen": []})
    assert (day.look()["left"], day.look()["locked_until"]) == (0, NOW + 3600)
    store.set("settings", {"screen_time": False})
    clock.now += 60
    assert day.look()["screen"] is None


def test_the_account_page_talks_to_it(world, tmp_path, page):
    assert page.put("/api/sync/share", json={"on": True}, headers=ADA).json()["share"] is True
    assert page.put("/api/sync/share", json={"on": False}, headers=ADA).json()["share"] is False
