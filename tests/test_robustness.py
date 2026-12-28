"""The problems from the check for 1.2.0: a full disk, a wrong clock, unknown choices, a hanging watcher and signing in again."""
import contextlib
import json
import os
import queue
import sqlite3
import time
from dataclasses import replace
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import rules, server, ui, voice
from backend.alarms import Alarms
from backend.feed import Feed
from backend.planner.planner import Planner
from backend.planner.schedule import DONE, OPEN, PLANNED, SESSION, Task
from backend.store import Store
from tests.test_sync import KEY, NOW, URL, Laptop, Supabase

HOUR = 3600_000
SETTINGS = {"weekday": ["00:00", "23:30"], "weekend": ["00:00", "23:30"]}


@pytest.fixture
def clock():
    return NS(now=NOW)


@pytest.fixture
def laptop(tmp_path, clock):
    one = Laptop(tmp_path / "a", Supabase(), clock)
    one.sync.connect(URL, KEY, "me@example.com", "right")
    return one


def fill(store):
    """From now on the disk is full."""
    store.db.execute(f"PRAGMA max_page_count = {store.db.execute('PRAGMA page_count').fetchone()[0]}")


def empty(store):
    store.db.execute("PRAGMA max_page_count = 1000000")


def page(store, planner, **more):
    return TestClient(server.create_app(store, planner=planner, **more), base_url="http://127.0.0.1:8765", headers={"X-ADA-Client": "test"}, raise_server_exceptions=False)


# --- Signing in again ---

def changes_offline(laptop, clock):
    laptop.add("DSA"), laptop.add("OS")
    laptop.sync.now()
    laptop.sync.http.fail = TimeoutError
    laptop.planner.finish(laptop.task("DSA").id)
    os_task = laptop.task("OS")
    laptop.planner.edit(os_task.id, replace(os_task, notes="chapter 4"))
    clock.now += 60
    laptop.sync.now()
    laptop.sync.http.fail = None


def test_signing_in_again_keeps_what_i_did_offline(laptop, clock):
    changes_offline(laptop, clock)
    laptop.sync.connect(URL, KEY, " Me@example.com", "right")
    assert laptop.task("DSA").state == DONE and laptop.task("OS").notes == "chapter 4"
    online = {row["data"]["task"]["title"]: row["data"]["task"] for row in laptop.sync.http.rows.values() if row["kind"] == "task"}
    assert online["DSA"]["state"] == DONE and online["OS"]["notes"] == "chapter 4"


def test_signing_out_and_in_again_keeps_it_too(laptop, clock, tmp_path):
    changes_offline(laptop, clock)
    app = page(laptop.store, laptop.planner, sync=laptop.sync)
    assert app.delete("/api/sync").status_code == 200
    assert not laptop.sync.on and "me@example.com" not in json.dumps(laptop.store.get("sync")) and KEY not in json.dumps(laptop.store.get("sync"))
    laptop.sync.connect(URL, KEY, "me@example.com", "right")
    assert laptop.task("DSA").state == DONE and laptop.task("OS").notes == "chapter 4"


def test_after_deleting_my_data_nothing_is_deleted_online(laptop, monkeypatch):
    monkeypatch.setattr("backend.credentials.delete", lambda *a: None)
    monkeypatch.setattr("backend.startup.turn", lambda on: None)
    laptop.add("DSA")
    laptop.sync.now()
    app = page(laptop.store, laptop.planner, sync=laptop.sync)
    app.delete("/api/sync")
    assert app.post("/api/forget").status_code == 200 and laptop.titles() == []
    laptop.sync.connect(URL, KEY, "me@example.com", "right")
    assert laptop.titles() == ["DSA"]


def test_a_backup_while_i_am_signed_out_deletes_nothing_online(laptop):
    app = page(laptop.store, laptop.planner, sync=laptop.sync, goals=laptop.goals)
    old = app.get("/api/backup").json()
    laptop.add("DSA")
    laptop.sync.now()
    app.delete("/api/sync")
    assert app.post("/api/backup", json=old).status_code == 200 and laptop.titles() == []
    laptop.sync.connect(URL, KEY, "me@example.com", "right")
    assert laptop.titles() == ["DSA"]


# --- A call ---

def test_a_call_is_noticed_when_windows_list_is_old(monkeypatch):
    users = []
    monkeypatch.setattr(voice, "_sound_system", lambda: users)
    monkeypatch.setattr(voice, "_in_list", lambda root: False)
    assert voice.mic_in_use() is False
    users[:] = ["zoom.exe"]
    assert voice.mic_in_use() is True and voice.mic_in_use(voice.SCREEN_USE) is False
    users[:] = ["obs64.exe"]
    assert voice.mic_in_use() is False


def test_without_an_answer_from_the_sound_system_windows_list_counts(monkeypatch):
    def broken():
        raise OSError
    monkeypatch.setattr(voice, "_sound_system", broken)
    for listed in (True, False):
        monkeypatch.setattr(voice, "_in_list", lambda root: listed)
        assert voice.mic_in_use() is listed


# --- A choice that this ADA doesn't know ---

def test_an_unknown_choice_becomes_the_normal_one_and_the_others_stay(tmp_path):
    store = Store(tmp_path)
    store.set("settings", {"name": "Yash", "language": "klingon", "scrolls": 5, "theme": "neon"})
    store.set("robot", {"name": "Bolt", "eyes": "gone", "size": 150})
    settings, robot = server.get_settings(store), server.get_robot(store)
    assert (settings["name"], settings["scrolls"], settings["language"], settings["theme"]) == ("Yash", 5, "english", "classic")
    assert (robot["name"], robot["size"], robot["eyes"]) == ("Bolt", 150, "square")
    store.set("settings", "nonsense")
    assert server.get_settings(store)["scrolls"] == 3


# --- Costumes and a voice style that 1.1.0 had ---

OLD_ROBOT = {"show": True, "name": "Bolt", "body": "#b3242c", "trim": "#d9a62e", "pattern": "plain", "glow": "ice", "eyes": "square", "hat": "none",
             "extra": "cape", "mask": "old_costume", "size": 150, "moves": "playful"}
CLASSIC = {**server.Robot().model_dump(), "name": "Bolt", "size": 150, "moves": "playful"}


def test_a_robot_in_an_old_costume_is_the_classic_one_again(tmp_path):
    store = Store(tmp_path)
    store.set("robot", OLD_ROBOT)
    assert server.get_robot(store) == CLASSIC and "mask" not in CLASSIC
    store.set("robot", {**OLD_ROBOT, "mask": "none"})
    assert server.get_robot(store) == {name: value for name, value in OLD_ROBOT.items() if name != "mask"}, "my own colours stay"


def test_an_old_voice_style_becomes_her_normal_voice(tmp_path):
    store = Store(tmp_path)
    store.set("settings", {"name": "Yash", "speaker": "oldstyle", "gender": "man"})
    settings = server.get_settings(store)
    assert (settings["name"], settings["speaker"]) == ("Yash", "") and voice.line(settings, "DSA")[2] == "shubh_enhi_companion"


def test_an_old_backup_with_both_can_still_be_restored(tmp_path, monkeypatch):
    monkeypatch.setattr(server.sarvam, "read_key", lambda: "")
    page = TestClient(server.create_app(Store(tmp_path)), base_url="http://127.0.0.1", headers={"X-ADA-Client": "t"})
    saved = page.get("/api/backup").json()
    saved["settings"] |= {"settings": {"name": "Yash", "speaker": "oldstyle", "scrolls": 5}, "robot": OLD_ROBOT}
    assert page.post("/api/backup", json=saved).status_code == 200
    now = page.get("/api/status").json()
    assert now["robot"] == CLASSIC and (now["settings"]["name"], now["settings"]["scrolls"], now["settings"]["speaker"]) == ("Yash", 5, "")


def test_a_laptop_with_an_old_voice_style_doesnt_stop_the_others(laptop, tmp_path, clock):
    other = Laptop(tmp_path / "b", laptop.sync.http, clock)
    other.sync.connect(URL, KEY, "me@example.com", "right")
    other.store.set("settings", {**other.store.get("settings"), "speaker": "oldstyle", "scrolls": 7})
    for _ in range(2):
        clock.now += 5
        other.sync.now(), laptop.sync.now()
    assert server.get_settings(laptop.store)["scrolls"] == 7 and server.get_settings(laptop.store)["speaker"] == ""


def test_an_unknown_choice_here_doesnt_stop_settings_from_the_other_laptop(laptop, tmp_path, clock):
    other = Laptop(tmp_path / "b", laptop.sync.http, clock)
    other.store.set("settings", {"language": "klingon", **SETTINGS})
    other.sync.connect(URL, KEY, "me@example.com", "right")
    laptop.store.set("settings", {**laptop.store.get("settings"), "scrolls": 7})
    clock.now += 5
    laptop.sync.now(), other.sync.now()
    assert other.store.get("settings")["scrolls"] == 7


def test_my_name_never_reaches_the_log_with_an_error():
    with pytest.raises(ValueError) as found:
        server.Settings(name="Yashvardhan" * 9, language="Yashvardhan")
    assert "Yashvardhan" not in str(found.value)


# --- The clock ---

@pytest.mark.parametrize("ahead", [5.5, 24 * 365])
def test_a_wrong_clock_that_is_corrected_doesnt_lock_for_days(ahead):
    now, feed = int(NOW * 1000), Feed()
    wrong = now + int(ahead * HOUR)
    for n, short in enumerate("abcd"):
        feed.see(1, f"https://www.youtube.com/shorts/{short}", wrong + n * 10_000)
    assert rules.is_locked(feed.state, wrong + 40_000)
    assert feed.put_back(now) and rules.is_locked(feed.state, now)
    assert not rules.is_locked(feed.state, now + 61 * 60_000)
    assert not feed.put_back(now + 1000)


def test_a_small_correction_of_the_clock_changes_nothing():
    now, feed = int(NOW * 1000), Feed()
    for short in "abcd":
        feed.see(1, f"https://www.youtube.com/shorts/{short}", now)
    before = feed.state
    assert not feed.put_back(now - 30_000) and feed.state == before and not Feed().put_back(now)


# --- A full disk ---

def test_a_task_that_couldnt_be_saved_isnt_shown_and_i_hear_why(tmp_path):
    store = Store(tmp_path)
    store.set("settings", SETTINGS)
    planner = Planner(store, clock=lambda: NOW, run=lambda job, *args: job(*args))
    planner.add([Task("Safe", SESSION, "2026-12-29", 30)])
    was, message = planner.plan, planner.message()
    fill(store)
    app = page(store, planner)
    answers = [app.post("/api/tasks", json={"tasks": [{"title": f"T{n}", "day": "2099-01-05", "start": "10:00", "minutes": 30, "notes": "x" * 1900}]}) for n in range(4)]
    lost = [a for a in answers if a.status_code != 200]
    assert lost and all(a.status_code == 507 and "disk is full" in a.json()["detail"] for a in lost)
    assert len(planner.plan.tasks) == len(store.load_plan()[0]) == 1 + len(answers) - len(lost)
    empty(store)
    if len(lost) == 4:
        assert planner.plan == was and planner.message() == message


def test_undo_on_a_full_disk_can_be_tried_again(tmp_path, monkeypatch):
    store = Store(tmp_path)
    store.set("settings", SETTINGS)
    planner = Planner(store, clock=lambda: NOW, run=lambda job, *args: job(*args))
    task = planner.add([Task("Safe", SESSION, "2026-12-29", 30)])[0]
    planner.delete(task)
    row, real = planner.message()["undo"], store.save_plan

    def full(*args, **more):
        raise sqlite3.OperationalError("database or disk is full")
    monkeypatch.setattr(store, "save_plan", full)
    with pytest.raises(sqlite3.OperationalError):
        planner.undo(row)
    monkeypatch.setattr(store, "save_plan", real)
    planner.undo(row)
    assert task in planner.plan.tasks


def test_the_timetable_goes_on_when_the_disk_is_full(tmp_path, monkeypatch):
    """A reminder comes once, and a missed task still moves. It is saved as soon as there is room."""
    store, clock, shown = Store(tmp_path), NS(now=NOW), []
    store.set("settings", SETTINGS)
    planner = Planner(store, clock=lambda: clock.now, show=lambda kind, data: shown.append(kind), run=lambda job, *args: job(*args))
    task = planner.add([Task("DSA", SESSION, "2026-12-28", 30)])[0]
    clock.now = planner.plan.of(task, PLANNED)[0].start + 1
    real = store.save_plan

    def full(*args, **more):
        raise sqlite3.OperationalError("database or disk is full")
    monkeypatch.setattr(store, "save_plan", full)
    for _ in range(3):
        planner.tick()
    assert shown.count(app_module.REMINDER) == 1
    end = planner.plan.of(task, PLANNED)[0].end
    for clock.now in (end + 1, end + 2, end + 400, end + 401):
        planner.tick()
    assert planner.plan.tasks[task].state == OPEN and planner.plan.of(task, PLANNED)[0].start > end
    monkeypatch.setattr(store, "save_plan", real)
    planner.tick()
    assert [b["start"] for b in store.load_plan()[1] if b["state"] == PLANNED] == [planner.plan.of(task, PLANNED)[0].start]


def test_an_alarm_rings_once_on_a_full_disk(tmp_path, monkeypatch):
    rang, store = [], Store(tmp_path)
    alarms = Alarms(store, sound=lambda sound, loop=False: rang.append(sound), clock=lambda: now[0])
    now = [NOW]
    one = alarms.save({"time": time.strftime("%H:%M", time.localtime(NOW + 120)), "label": "Up", "days": [], "sound": 1})
    real = store.set

    def full(*args):
        raise sqlite3.OperationalError("database or disk is full")
    monkeypatch.setattr(store, "set", full)
    now[0] = NOW + 125
    alarms.tick(), alarms.tick()
    assert [ring["id"] for ring in alarms.ringing()] == [one] and rang == [1]
    alarms.stop(one)
    alarms.tick()
    assert alarms.ringing() == []
    monkeypatch.setattr(store, "set", real)
    alarms.tick()
    assert alarms.ringing() == [] and alarms.all()[0]["on"] is False


def test_the_feed_still_locks_on_a_full_disk(monkeypatch):
    app = app_module.App.__new__(app_module.App)

    def full(*args):
        raise sqlite3.OperationalError("database or disk is full")
    app.store, app.feed = NS(set=full), Feed()
    app.keep_feed()  # no error


def test_i_hear_once_that_the_disk_is_full(monkeypatch):
    app, told = app_module.App.__new__(app_module.App), []
    app.full, app.tell, free = False, lambda *what: told.append(what), [10**6]
    monkeypatch.setattr(app_module.shutil, "disk_usage", lambda folder: NS(free=free[0]))
    app.look_at_disk(), app.look_at_disk()
    assert told == [("disk.title", "disk.text")]
    free[0] = 10**10
    app.look_at_disk()
    free[0] = 10**6
    app.look_at_disk()
    assert len(told) == 2


# --- A hanging watcher ---

@pytest.mark.parametrize("silent, seen", [(0.5, "cover shown"), (6, "cover hidden")])
def test_the_locks_cover_goes_away_when_the_watcher_hangs(silent, seen):
    calls, now = [], int(time.time() * 1000)
    overlay = NS(show_alarm=lambda *a: None, show_cover=lambda *a: calls.append("cover shown"), hide_cover=lambda: calls.append("cover hidden"), card=None, hide_card=lambda: None)
    app = app_module.App.__new__(app_module.App)
    app.__dict__.update(wears="classic-green", view=app_module.View(1, (0, 0, 800, 600), True, (0, 0, 800, 600), None, "", "youtube.com"),
                        feed=NS(state={"scrolls": 3, "window_start": now, "locked_until": now + HOUR, "seen": []}), store=NS(get=lambda *a: {}), overlay=overlay,
                        alarms=NS(ringing=list, stop=None, snooze=None), cards=queue.Queue(), deck=app_module.Deck(), quit_at=None, guard=NS(cover=None),
                        looked_at=time.monotonic() - silent, show_talk=lambda view: False, update_pet=lambda *a: None)
    app.update_windows()
    assert calls == [seen]


# --- Deleting and importing ---

def test_deleting_my_data_waits_for_the_timetable(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.credentials.delete", lambda *a: None)
    monkeypatch.setattr("backend.startup.turn", lambda on: None)
    store = Store(tmp_path)
    store.set("settings", SETTINGS)
    planner = Planner(store, clock=lambda: NOW, run=lambda job, *args: job(*args))
    planner.add([Task("Private", SESSION, "2026-12-29", 30)])
    import threading
    real = store.forget

    def forget():
        real()
        ticking = threading.Thread(target=lambda: planner.lock.acquire(timeout=0.3) and (planner._save(planner.plan), planner.lock.release()))
        ticking.start()
        ticking.join()
    monkeypatch.setattr(store, "forget", forget)
    assert page(store, planner).post("/api/forget").status_code == 200
    assert store.load_plan() == ([], [])


def test_a_damaged_import_keeps_my_undo(tmp_path):
    store = Store(tmp_path)
    store.set("settings", SETTINGS)
    planner = Planner(store, clock=lambda: NOW, run=lambda job, *args: job(*args))
    planner.add([Task("Mine", SESSION, "2026-12-29", 30)])
    store.add_answer("v", "t", 0.9, None)
    app = page(store, planner)
    undo, file = planner.message()["undo"], app.get("/api/backup").json()
    assert "undo" not in file["tables"]
    file["tables"]["tasks"] = [{"id": "x", "place": 0, "data": "{}"}]
    assert app.post("/api/backup", json=file).status_code == 422
    assert undo and planner.message()["undo"] == undo and store.answer("v", "t") == (0.9, None)
    planner.undo(undo)
    assert planner.plan.tasks == {}


# --- What ADA says about accounts ---

@pytest.mark.parametrize("name, words", [("backend/dashboard/index.html", "can't send you a new password yet"), ("web/my.html", "can't send you a new password yet"), ("web/guide.html", "can't send you a new one yet")])
def test_accounts_are_marked_as_beta_and_without_a_password_reset(name, words):
    text = (server.DASHBOARD.parents[1] / name).read_text(encoding="utf-8")
    assert ">Beta<" in text and words in text


def test_no_page_says_that_there_are_no_accounts():
    for name in ("README.md", "PRIVACY.md"):
        text = (server.DASHBOARD.parents[1] / name).read_text(encoding="utf-8")
        assert "there are no accounts" not in text and "no ADA account" not in text


# --- The daily copy ---

def test_damage_costs_at_most_an_hour_and_not_a_day(tmp_path):
    store = Store(tmp_path)
    store.back_up("2026-12-28")
    copy = tmp_path / "backups" / "day-2026-12-28.db"

    def count():
        with contextlib.closing(sqlite3.connect(copy)) as db:
            return db.execute("SELECT count(*) FROM settings").fetchone()[0]

    store.set("a", 1)
    store.back_up("2026-12-28")
    assert count() == 0  # it is new enough
    old = time.time() - 3700
    os.utime(copy, (old, old))
    store.back_up("2026-12-28")
    assert count() == 1


def test_the_cover_is_wide_enough_for_its_words(monkeypatch):
    """Tamil needs more room than the width for English, and so does Hindi at 150%. The ends of the buttons were cut off."""
    placed = []
    monkeypatch.setattr(ui, "open_window", lambda *a, **more: NS(needs=733, geometry=placed.append, deiconify=lambda: None))
    overlay = ui.Overlay(None, None, None)
    monkeypatch.setattr(overlay, "run_cover", lambda cover: None)
    overlay.show_cover(NS(hwnd=0, covered=(700, 100, 1200, 900)), "OS", 10**13)
    assert placed == ["734x800+583+100"]
