"""A class timetable from a photo or PDF, with a pretend Document AI and made-up timetables."""
import io
import json
from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend import sarvam
from backend.planner import api
from backend.planner.planner import Refused
from backend.sarvam import document
from backend.server import create_app
from backend.store import Store

ADA = {"X-ADA-Client": "test"}
NOW = datetime(2026, 12, 28, 10, 30)  # a Monday
one = lambda subject, day, start, end="", room="": {"subject": subject, "weekday": day, "start": start, "end": end, "room": room}


def test_a_class_becomes_a_weekly_task():
    [form] = document.forms([one("Operating Systems", "Tuesday", "09:00", "10:30", "204")], NOW)
    assert form == {"title": "Operating Systems", "kind": "session", "day": "2026-12-29", "start": "09:00", "minutes": 90, "due": "",
                    "priority": "medium", "repeat": "weekly", "notes": "Room 204"}


@pytest.mark.parametrize("day,start,first", [("Monday", "09:00", "2027-01-04"), ("Monday", "14:00", "2026-12-28"), ("Sunday", "09:00", "2027-01-03"), ("Fri", "9:00", "2027-01-01")])
def test_it_begins_on_the_next_such_day(day, start, first):
    assert document.forms([one("OS", day, start)], NOW)[0]["day"] == first


@pytest.mark.parametrize("text,minutes", [("09:00", 540), ("9.30 AM", 570), ("2", 840), ("2:15 pm", 855), ("12:00", 720), ("12 am", 0), ("14:00", 840),
                                          ("06:30", 1110), ("07:30", 450), ("", None), (None, None), ("99", None), ("9:75", None), ("noon-ish", None)])
def test_times(text, minutes):
    assert document._minutes(text) == minutes


def test_a_lab_over_two_columns_is_one_class():
    found = document.forms([one("Lab", "Tue", "10:00", "11:00"), one("OS", "Tue", "14:00", "15:00"), one("Lab", "Tue", "11:00", "12:00"),
                            one("Lab", "Wed", "12:00", "13:00"), one("OS", "Tue", "14:00", "15:00")], NOW)
    assert [(f["title"], f["day"][-2:], f["start"], f["minutes"]) for f in found] == [("Lab", "29", "10:00", 120), ("OS", "29", "14:00", 60), ("Lab", "30", "12:00", 60)]


def test_what_it_couldnt_read_stays_open():
    found = document.forms([one("OS", None, None), one("", "Mon", "09:00"), "x", one("Maths", "Tue", "11:00", "10:00")], NOW)
    assert [(f["title"], f["start"], f["minutes"]) for f in found] == [("Maths", "11:00", 60), ("OS", "", 60)]


# --- The job at Sarvam ---

class Jobs:
    def __init__(self, *states, classes=()):
        self.states, self.classes, self.sent = list(states), classes, None

    def extract(self, **sent):
        self.sent = sent
        return SimpleNamespace(job_id="j")

    def get_status(self, job, **more):
        return SimpleNamespace(status=self.states.pop(0))

    def get_results(self, job, **more):
        return SimpleNamespace(result={"classes": self.classes})


def ask(monkeypatch, jobs):
    monkeypatch.setattr(document, "client", lambda: SimpleNamespace(doc_ai=jobs))
    return document.read_timetable(b"file", "image/jpeg", NOW.timestamp(), wait=lambda seconds: None)


def test_it_waits_until_the_job_is_ready(monkeypatch):
    jobs = Jobs("pending", "running", "completed", classes=[one("OS", "Tue", "09:00", "10:00")])
    assert ask(monkeypatch, jobs)[0]["title"] == "OS"
    assert jobs.sent["file"] == [("timetable.jpeg", b"file", "image/jpeg")] and json.loads(jobs.sent["schema"])["type"] == "object"


@pytest.mark.parametrize("state", ["failed", "rejected"])
def test_a_job_that_fails(monkeypatch, state):
    with pytest.raises(ValueError):
        ask(monkeypatch, Jobs("running", state))


def test_nothing_found(monkeypatch):
    assert ask(monkeypatch, Jobs("completed", classes=None)) == []


# --- The file ---

def photo(kind="JPEG", size=(80, 60), **more):
    out = io.BytesIO()
    Image.new("RGB", size, "white").save(out, kind, **more)
    return out.getvalue()


def test_the_place_of_a_photo_doesnt_go_along():
    exif = Image.Exif()
    exif[0x010F] = "SecretPhone"
    exif.get_ifd(0x8825)[1] = "N"
    file = photo(exif=exif)
    sent, kind = api.for_sarvam(file)
    assert b"SecretPhone" in file and b"SecretPhone" not in sent and not Image.open(io.BytesIO(sent)).getexif() and kind == "image/jpeg"


def test_a_photo_that_lies_on_its_side_is_turned_and_made_smaller():
    exif = Image.Exif()
    exif[0x0112] = 6
    sent, _ = api.for_sarvam(photo(size=(4000, 2000), exif=exif))
    assert Image.open(io.BytesIO(sent)).size == (1500, 3000)


@pytest.mark.parametrize("file", [b"", b"hello", b"\xff\xd8\xff broken", photo("GIF"), b"PK\x03\x04", photo()[:200]])
def test_other_files_are_refused(file):
    with pytest.raises(Refused):
        api.for_sarvam(file)


def test_a_long_pdf_is_refused_because_each_page_costs_money():
    page = b"1 0 obj <</Type /Page /Parent 2 0 R>> endobj "
    assert api.for_sarvam(b"%PDF-1.4 <</Type /Pages>>" + page * 3)[1] == "application/pdf"
    with pytest.raises(Refused, match="more than 3 pages"):
        api.for_sarvam(b"%PDF-1.4" + page * 4)


# --- The page ---

@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(sarvam, "read_key", lambda: "key")
    got, store = [], Store(tmp_path)
    page = TestClient(create_app(store, read_timetable=lambda file, kind: got.append(kind) or document.forms([one("OS", "Tue", "09:00", "10:00")], datetime.now())),
                      base_url="http://127.0.0.1:8765", headers=ADA)
    return SimpleNamespace(page=page, got=got, store=store, folder=tmp_path)


def test_nothing_is_saved_until_i_press_save(world):
    found = world.page.post("/api/timetable", content=photo()).json()["tasks"]
    assert world.got == ["image/jpeg"] and world.page.get("/api/tasks").json()["tasks"] == []
    assert not [f for f in world.folder.rglob("*") if f.suffix in (".jpg", ".jpeg", ".pdf", ".png")]
    assert world.page.post("/api/tasks", json={"tasks": found}).status_code == 200
    assert {t["title"] for t in world.page.get("/api/tasks").json()["tasks"]} == {"OS"}


def test_no_key_and_too_big_and_broken(world, monkeypatch):
    monkeypatch.setattr(api, "MOST_FILE", 100)
    assert "too big" in world.page.post("/api/timetable", content=b"x" * 200).json()["detail"]
    assert "can't open" in world.page.post("/api/timetable", content=b"x").json()["detail"]
    monkeypatch.setattr(api, "MOST_FILE", 10**7)
    monkeypatch.setattr(sarvam, "read_key", lambda: "")
    assert "key" in world.page.post("/api/timetable", content=photo()).json()["detail"] and world.got == []


def test_a_full_week_can_be_saved_at_once(world):
    week = [one(f"Class {n}", day, f"{9 + n:02}:00", f"{9 + n:02}:50") for day in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat") for n in range(9)]
    assert world.page.post("/api/tasks", json={"tasks": document.forms(week, datetime.now())}).status_code == 200
