"""Alarms at a time I choose. They ring until I press Stop, as long as ADA is running."""
import logging
import os
import sqlite3
import threading
import time
import uuid
import winsound
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator, BaseModel, Field

from .timing import SNOOZE_SECONDS

RING_SECONDS = 5 * 60   # then ADA gives up and says so
LATE_SECONDS = 10 * 60  # after waking the laptop, an alarm still rings if it is no later than this
SOUNDS = 10             # Windows brings Alarm01.wav to Alarm10.wav
MOST = 50


def play(sound, loop=False):
    """sound: 1 to 10, or None for silence. Returns at once."""
    if sound is None:
        winsound.PlaySound(None, 0)
        return
    path = Path(os.environ["SystemRoot"], "Media", f"Alarm{sound:02}.wav")
    try:  # if the file is missing, Windows plays its own warning sound
        winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | (winsound.SND_LOOP if loop else 0))
    except RuntimeError as error:
        logging.warning("alarm sound: %s", error)


def next_time(clock, days, now):
    """The first moment after now at this time of day. days: 0 is Monday, and none means any day."""
    today, wanted = datetime.fromtimestamp(now).date(), datetime.strptime(clock, "%H:%M").time()
    for n in range(8):
        day = today + timedelta(days=n)
        moment = datetime.combine(day, wanted).timestamp()
        if moment > now and (not days or day.weekday() in days):
            return moment


class Alarms:
    """Each alarm: {id, time, label, days, sound, on, next}. next is when it rings, in seconds."""

    def __init__(self, store, sound=play, missed=lambda alarm, why: None, clock=time.time):
        self.store, self.sound, self.missed, self.clock = store, sound, missed, clock
        self.lock = threading.RLock()  # my buttons, the clock and the page all come here
        self.rings = {}                # id -> {id, label, at, sound, since}
        self.later = {}                # id -> (when to ring again, the same)
        self.rang = {}                 # id -> the time it rang for, in case the disk is full and that can't be saved

    # --- My list ---

    def all(self):
        return sorted(self.store.get("alarms", []), key=lambda a: (a["time"], a["label"]))

    def next(self):
        return min((a for a in self.all() if a["on"]), key=lambda a: a["next"], default=None)

    def save(self, form, alarm_id=None):
        """A new alarm, or other values for one that exists. Returns its id."""
        with self.lock:
            alarms = self.all()
            if alarm_id:
                self._find(alarm_id)
                self.stop(alarm_id)
            elif len(alarms) >= MOST:
                raise HTTPException(422, f"You have {MOST} alarms. Delete one first.")
            alarm = {**form, "id": alarm_id or uuid.uuid4().hex[:12], "on": True,
                     "next": next_time(form["time"], form["days"], self.clock())}
            self.store.set("alarms", [a for a in alarms if a["id"] != alarm_id] + [alarm])
            return alarm["id"]

    def switch(self, alarm_id, on):
        with self.lock:
            alarm = self._find(alarm_id)
            self.stop(alarm_id)
            self._change(alarm_id, on=on, next=next_time(alarm["time"], alarm["days"], self.clock()))

    def remove(self, alarm_id):
        with self.lock:
            self._find(alarm_id)
            self.stop(alarm_id)
            self.store.set("alarms", [a for a in self.all() if a["id"] != alarm_id])

    def _find(self, alarm_id):
        for alarm in self.all():
            if alarm["id"] == alarm_id:
                return alarm
        raise HTTPException(404, "That alarm is gone.")

    def _change(self, alarm_id, **new):
        self.store.set("alarms", [{**a, **new} if a["id"] == alarm_id else a for a in self.all()])

    # --- Ringing ---

    def tick(self):
        """Once per second."""
        with self.lock:
            now = self.clock()
            for alarm in self.all():
                if not alarm["on"] or alarm["next"] > now:
                    continue
                late, new = now - alarm["next"], self.rang.get(alarm["id"]) != alarm["next"]
                self.rang[alarm["id"]] = alarm["next"]
                if new and late <= LATE_SECONDS:
                    self.ring(alarm["id"], alarm["label"], alarm["next"], alarm["sound"])
                elif new:
                    self.missed(alarm, "alarm.asleep")
                try:
                    self._change(alarm["id"], on=bool(alarm["days"]), next=next_time(alarm["time"], alarm["days"], now))
                except sqlite3.OperationalError as error:  # it is tried again every second
                    if new:
                        logging.error("an alarm isn't saved: %s", error)
            for key, (when, ring) in list(self.later.items()):
                if when <= now:
                    del self.later[key]
                    self.ring(key, ring["label"], ring["at"], ring["sound"])
            for key, ring in list(self.rings.items()):
                if now - ring["since"] >= RING_SECONDS:
                    self.stop(key)
                    self.missed(ring, "alarm.rang")

    def ring(self, key, label, at=None, sound=1):
        with self.lock:
            now = self.clock()
            if not self.rings:
                self.sound(sound, loop=True)
            self.rings[key] = {"id": key, "label": label, "at": at or now, "sound": sound, "since": now}

    def ringing(self):
        with self.lock:
            return list(self.rings.values())

    def stop(self, key):
        with self.lock:
            self.later.pop(key, None)
            if self.rings.pop(key, None) and not self.rings:
                self.sound(None)

    def snooze(self, key):
        with self.lock:
            ring = self.rings.get(key)
            self.stop(key)
            if ring:
                self.later[key] = (self.clock() + SNOOZE_SECONDS, ring)

    def forget(self):
        """My data was deleted."""
        with self.lock:
            for key in [*self.rings, *self.later]:
                self.stop(key)


# --- The page's part ---

class AlarmForm(BaseModel):
    time: Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
    label: Annotated[str, Field(max_length=80), AfterValidator(lambda text: " ".join(text.split()))] = ""
    days: Annotated[list[Annotated[int, Field(ge=0, le=6)]], Field(max_length=7),
                    AfterValidator(lambda days: sorted(set(days)))] = []
    sound: int = Field(1, ge=1, le=SOUNDS)


class Switch(BaseModel):
    on: bool


class Try(BaseModel):
    sound: int = Field(ge=1, le=SOUNDS)


def add_routes(app, alarms):
    @app.get("/api/alarms")
    def look():
        return {"alarms": alarms.all()}

    @app.post("/api/alarms")
    def add(form: AlarmForm):
        return {"id": alarms.save(form.model_dump())}

    @app.post("/api/alarms/try")
    def try_sound(choice: Try):
        if not alarms.ringing():
            alarms.sound(choice.sound)

    @app.put("/api/alarms/{alarm_id}")
    def edit(alarm_id: str, form: AlarmForm):
        alarms.save(form.model_dump(), alarm_id)

    @app.delete("/api/alarms/{alarm_id}")
    def remove(alarm_id: str):
        alarms.remove(alarm_id)

    @app.post("/api/alarms/{alarm_id}/switch")
    def switch(alarm_id: str, choice: Switch):
        alarms.switch(alarm_id, choice.on)

    @app.post("/api/alarms/{alarm_id}/stop")
    def stop(alarm_id: str):
        alarms.stop(alarm_id)

    @app.post("/api/alarms/{alarm_id}/snooze")
    def snooze(alarm_id: str):
        alarms.snooze(alarm_id)
