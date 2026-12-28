"""My account: the same tasks, goals and settings on all my laptops and on the website. Supabase keeps them.

Every laptop keeps everything itself and works without the internet. Every few seconds this file compares it with what was
last the same everywhere ("base"), sends what I changed here and takes what changed on another laptop. If both changed the
same thing, what I did myself counts more than what ADA rearranged, and after that the newest change wins.
The online part is dashboard/sync.sql, and dashboard/account.json says which project ADA uses. I can also use one of my own.
Nothing here runs until I sign in.
"""
import base64
import contextlib
import hashlib
import json
import logging
import os
import re
import threading
import time
from dataclasses import asdict, fields
from datetime import date
from pathlib import Path
from uuid import uuid4

import httpx
from pydantic import BaseModel, Field

from . import credentials
from .goals import NewGoal
from .planner.planner import Refused, _known
from .planner.schedule import CHECK, DEADLINE, DONE, DROPPED, MISSED, MOMENT, OPEN, PLANNED, SESSION, Block, Task
from .rules import clean_link

EVERY = 10         # seconds between two looks
LOOK = 2           # seconds between two looks for my own changes
LONGEST_WAIT = 60  # after errors
STALE = 60         # after so long without news, the timetable first waits for the other laptops
AT_ONCE = 200      # changes in one request. The online part takes 500
LARGEST = 50_000   # characters in one row
SECRET = "ADA sync" + (f" of {os.environ['ADA_DATA_DIR']}" if os.environ.get("ADA_DATA_DIR") else "")  # a test copy keeps its own
ADDRESS = re.compile(r"https://[a-z0-9]{10,40}\.supabase\.co" + (r"|http://127\.0\.0\.1:\d+" if os.environ.get("ADA_DATA_DIR") else ""))

PROJECT = json.loads((Path(__file__).parent / "dashboard" / "account.json").read_text(encoding="utf-8"))  # the publishable key is made to be public

# The microphone, screen time, Sarvam's limit and updates are about one laptop
SETTINGS = ("name", "language", "speaker", "gender", "pace", "emotion", "weekday", "weekend", "gap", "scrolls", "lock_minutes", "theme", "accent")
MEMORY = ("epoch", "since", "base", "changed", "odd")  # what this laptop knows about the online copy
MINE = ("title", "kind", "minutes", "due", "priority", "link", "notes", "not_before", "repeat", "alarm", "deleted")  # of a task: only I change these

NO_INTERNET = "No connection just now. ADA keeps your changes and sends them later."
AGAIN = "Please sign in again: Supabase doesn't accept the old sign-in any more."
DELETED = "This account was deleted, so you are signed out. Everything on this laptop is still here."
GONE = "The online copy was deleted, so sync is off. Everything on this laptop is still here."


REFUSALS = {"weak_password": "That password is too easy. Take at least 8 characters.", "user_already_exists": "There is an account with this email already. Sign in instead.",
            "email_exists": "There is an account with this email already. Sign in instead.", "signup_disabled": "New accounts are closed at the moment.",
            "email_address_invalid": "That email address doesn't work.", "email_address_not_authorized": "New accounts are closed at the moment.", "over_email_send_rate_limit": "Too many new accounts just now. Try again in an hour.",
            "over_request_rate_limit": "Too many tries. Wait a few minutes."}


class Lost(Exception):
    """The sign-in doesn't count any more."""


def _text(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _short(data):
    return hashlib.sha256(_text(data).encode()).hexdigest()[:16]


def _by_me(key, data):
    """The part of it that only I change: "what/when". Without a "when", ADA chose the time. For goals and settings it is all of it."""
    if data is None or not key.startswith("task/"):
        return _short(data) + "/"
    task = data["task"]
    reason = task.get("reason") or ""
    closed = task.get("state") if task.get("state") == DONE or reason == "Dropped by you" else ""
    return _short([*(task.get(name) for name in MINE), closed]) + "/" + ("" if reason else _short([task.get("day"), task.get("start")]))


def _i_did(new, old):
    """Is this a change of mine, and not only ADA who moved it? Both from _by_me()."""
    (what, _, when), (old_what, _, old_when) = new.partition("/"), old.partition("/")
    return what != old_what or bool(when) and when != old_when


def _check_task(data, own_id):
    """The row as ADA would have made it herself. Raises if something in it could trouble the planner."""
    number = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool) and 1.5e9 < value < 4.2e9  # 2017 to 2103
    task, blocks = _known(Task, data["task"]), [_known(Block, block) for block in data["blocks"]]
    good = (task.id == own_id and re.fullmatch("[0-9a-f]{12}", own_id) and task.kind in (MOMENT, SESSION, DEADLINE) and date.fromisoformat(task.day)
            and task.state in (OPEN, DONE, DROPPED, MISSED) and task.priority in ("high", "medium", "low") and task.repeat in ("never", "daily", "weekdays", "weekly")
            and all(isinstance(getattr(task, f.name), str) for f in fields(Task) if f.type is str or f.type == "str")
            and all(value is None or number(value) for value in (task.start, task.due, task.not_before, task.finished))
            and all(isinstance(value, (int, float)) and 0 <= value <= 6000 for value in (task.minutes, task.short or 0, task.moves))
            and (task.kind != MOMENT or task.start is not None) and (task.kind != DEADLINE or task.due is not None)
            and len(task.title) <= 200 and (not task.link or clean_link(task.link) == task.link) and (not task.origin or date.fromisoformat(task.origin)))
    good = good and all(block.task == own_id and number(block.start) and number(block.end) and block.start <= block.end and block.state in (PLANNED, DONE, CHECK, MISSED)
                        and re.fullmatch("[0-9a-f]{12}", block.id) and (block.remind_at is None or number(block.remind_at)) for block in blocks)
    if not good:
        raise ValueError("task")
    return task, blocks


def _check_goal(data, own_id):
    NewGoal(kind=data["kind"], text=data["text"], day=data["day"])
    if data["id"] != own_id or data["done"] and not date.fromisoformat(data["done"]):
        raise ValueError("goal")
    return {name: data[name] for name in ("id", "kind", "text", "day", "done")}


def _is_secret(key):
    """The other key of the project may do everything, so ADA doesn't take it."""
    if key.startswith("sb_secret_"):
        return True
    try:
        middle = key.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(middle + "=" * (-len(middle) % 4))).get("role") == "service_role"
    except (IndexError, ValueError, AttributeError):
        return False


class Sync:
    def __init__(self, store, planner, goals, on_settings=lambda: None, check_settings=lambda settings: None, clock=time.time, http=None, secrets=credentials, day=lambda: None):
        """on_settings() is called after another laptop changed them. check_settings() raises if ADA can't use them. day(): see day.py."""
        self.store, self.planner, self.goals, self.clock = store, planner, goals, clock
        self.on_settings, self.check_settings, self.secrets = on_settings, check_settings, secrets
        self.http, self.day = http, day  # http is made when it is needed
        self.state = store.get("sync") or {}  # url, key, email, epoch, since, base {row: [rev, all of it, my part]}, changed {row: when}, odd [row], share
        if self.state.get("odd"):  # perhaps this is a newer ADA that can read them
            for key in self.state["odd"]:
                self.state["base"].pop(key, None)
            self.state.update(since=0, odd=[])
        self.working = threading.Lock()       # one round at a time
        self.token, self.ends = "", 0.0
        self.trouble, self.last, self.tried, self.wait = "", 0.0, 0.0, EVERY

    # --- What I press ---

    @property
    def on(self):
        return bool(self.state.get("url"))

    def look(self):
        return {"on": self.on, "email": self.state.get("email", ""), "last": self.last or None, "trouble": self.trouble, "waiting": len(self.state.get("changed", {})),
                "share": bool(self.state.get("share")), "ready": bool(PROJECT["url"])}

    def connect(self, url, key, email, password, new=False):
        """Raises Refused with the reason. new: make the account first. The password isn't kept, only the sign-in that Supabase gives for it."""
        if not url.strip() and not PROJECT["url"]:
            raise Refused("This ADA has no project for accounts yet. Fill in one of your own below.")
        url, key = (url, key) if url.strip() else (PROJECT["url"], PROJECT["key"])
        url, key = url.strip().rstrip("/").removesuffix("/rest/v1"), key.strip()
        if not ADDRESS.fullmatch(url):
            raise Refused("The project address looks like https://abcdefgh.supabase.co")
        if _is_secret(key):
            raise Refused("That is the secret key. Please use the publishable key, and don't give the secret one to any app.")
        if not key or any(c.isspace() for c in key):
            raise Refused("That doesn't look like a publishable key.")
        with self.working:
            before, who = self.state, _short([url, email.strip().lower()])
            self.state = {"url": url, "key": key, "email": email.strip(), "since": 0, "base": {}, "changed": {}, "odd": [], "who": who}
            try:
                if new:
                    self._sign_up(email.strip(), password)
                self._sign_in("password", {"email": email.strip(), "password": password})
                found = self._ask("ada_sync", {"since": 2**62, "known": None, "changes": []})  # are the tables there?
                if before.get("who", before.get("email") and _short([before.get("url"), before["email"].lower()])) == who and before.get("epoch") == found["epoch"]:
                    self.state |= {part: before[part] for part in MEMORY if part in before}  # the same account: what I did in between counts
            except Refused:
                self.state = before
                raise
            except Exception as error:
                self.state = before
                if _status(error) and "53400" in error.response.text:  # see accounts.sql
                    raise Refused("All places for this demo are taken. ADA works on this laptop without an account.")
                raise Refused({400: "Wrong email or password, or this account isn't confirmed yet.", 401: "Supabase doesn't accept this key.", 403: "Supabase doesn't accept this key.",
                               404: "The tables aren't there yet. Run the setup text in Supabase first.", 429: "Too many tries. Wait a few minutes."}.get(_status(error), "ADA can't reach this project. Check the address and your internet."))
            self._keep()
        self.now()

    def now(self):
        """Look at once. Returns why it didn't work, or ""."""
        self.wait = EVERY
        self._round()
        return self.trouble

    def share(self, on):
        """Show today's numbers on the website? Off deletes them there."""
        with self.working:
            if self.on:
                self.state["share"] = on
                self._keep()
        self.now()

    def turn_off(self, remember=False):
        """Everything stays on this laptop, and online too. remember: what was the same everywhere, for when I sign in again."""
        with self.working:
            self._off(remember=remember)

    def _off(self, why="", remember=False):
        if self.on:
            self.secrets.delete(SECRET)
            if remember and "who" not in self.state:
                self.state["who"] = _short([self.state["url"], self.state["email"].lower()])
        self.state = {part: self.state[part] for part in ("who", *MEMORY) if part in self.state} if remember else {}
        self.token, self.trouble, self.last = "", why, 0.0
        self.store.set("sync", self.state or None)

    def delete_online(self):
        with self.working:
            try:
                self._ask("ada_delete", {})
            except Exception as error:
                self._failed(error)
                raise Refused("The online copy couldn't be deleted just now, so it is still there. Try again later.")
            self._off()

    @contextlib.contextmanager
    def start_over(self):
        """This laptop gets other data in here, from a backup. What is missing in it isn't deleted on the others."""
        with self.working:
            yield
            if self.on:
                self.state.update(since=0, base={}, changed={}, odd=[])
            else:
                self.state = {}
            self._keep()

    # --- The clock ---

    def tick(self):
        """Called again and again by a thread of its own."""
        if not self.on or self.trouble == AGAIN:
            return
        now = self.clock()
        due = now - self.tried >= self.wait or now < self.tried  # the clock was put back
        if not due and not self.trouble and now - self.tried >= LOOK:
            with self.working:
                due = self.on and bool(self._changes())
        if due:
            self._round()

    def run(self, stopping):
        while not stopping.wait(1):
            try:
                self.tick()
            except Exception as error:
                logging.warning("Sync: %s", type(error).__name__)

    def fresh(self):
        """May the timetable decide about missed tasks? After a night the other laptop may know better, so ask it first."""
        return not self.on or bool(self.trouble) or 0 <= self.clock() - self.last < STALE

    # --- One round ---

    def _round(self):
        with self.working:
            if not self.on:
                return
            self.tried = self.clock()
            try:
                for _ in range(20):  # many changes go in pieces, and after a conflict there is something to send again
                    changes = self._changes()
                    answer = self._ask("ada_sync", {"since": self.state["since"], "known": self.state.get("epoch"), "changes": changes[:AT_ONCE]})
                    if answer.get("gone"):
                        return self._off(GONE)
                    self._take(answer, changes[:AT_ONCE])
                    if not self._changes():
                        break
            except Exception as error:
                if _status(error) == 409 and "23503" in error.response.text:  # the rows have no owner any more
                    return self._off(DELETED)
                return self._failed(error)
            self.trouble, self.last, self.wait = "", self.clock(), EVERY

    def _failed(self, error):
        logging.warning("Sync: %s %s", type(error).__name__, _status(error) or "")
        lost, status = isinstance(error, Lost), _status(error)
        self.trouble = AGAIN if lost else NO_INTERNET if status is None or status >= 500 or status == 429 else "Supabase refused the last changes. They are still on this laptop."
        self.wait = min(LONGEST_WAIT, self.wait * 2)

    def _rows(self):
        """Everything here that other laptops should have too."""
        plan, blocks = self.planner.plan, {}
        for block in plan.blocks:
            blocks.setdefault(block.task, []).append(asdict(block))
        rows = {f"task/{task.id}": {"task": asdict(task), "blocks": blocks.get(task.id, [])} for task in plan.tasks.values()}
        rows |= {f"goal/{goal['id']}": goal for goal in self.store.get("goals", [])}
        settings = self.store.get("settings") or {}
        rows |= {f"setting/{name}": settings[name] for name in SETTINGS
                 if name in settings and not (name == "speaker" and settings[name].startswith("own"))}  # a recorded voice belongs to this laptop
        if self.state.get("share") and (day := self.day()):
            rows[self._my_day()] = day
        return rows

    def _my_day(self):
        """The row with this laptop's numbers. Each laptop has its own, and the others don't use it."""
        own = self.store.get("laptop")
        if not own:
            self.store.set("laptop", own := uuid4().hex[:6])
        return f"setting/day_{own}"

    def _changes(self):
        """What to send: the rows that aren't as in `base`. Also notes when I changed them."""
        with self.planner.lock, self.goals.lock:
            rows, base, odd, day = self._rows(), self.state["base"], self.state["odd"], self._my_day()
        changed = [key for key, data in rows.items() if key not in odd and (key not in base or base[key][1] != _short(data)) and len(_text(data)) <= LARGEST]
        changed += [key for key, known in base.items() if key not in rows and key not in odd and (key == day or not key.startswith("setting/")) and known[1] != _short(None)]
        when = {key: self.state["changed"].get(key, self.clock()) for key in changed}
        if when != self.state["changed"]:
            self.state["changed"] = when
            self._keep()
        return [{"kind": key.partition("/")[0], "id": key.partition("/")[2], "data": rows.get(key), "changed_at": when[key], "rev": base.get(key, [0])[0]} for key in changed]

    def _take(self, answer, sent):
        with self.planner.lock, self.goals.lock:
            base, news = self.state["base"], {}
            data_of = {f"{one['kind']}/{one['id']}": one["data"] for one in sent}
            for one in answer["saved"]:
                key = f"{one['kind']}/{one['id']}"
                base[key] = [one["rev"], _short(data_of[key]), _by_me(key, data_of[key])]
            here = self._rows()
            for row in answer["rows"]:
                key, data = f"{row['kind']}/{row['id']}", row["data"]
                if row["rev"] <= base.get(key, [0])[0]:
                    continue
                if self._theirs(key, data, here.get(key), base.get(key), row["changed_at"]):
                    news[key] = data
                    base[key] = [row["rev"], "", ""]
                else:  # mine stays, and goes to them in the next piece
                    base[key] = [row["rev"], "", _by_me(key, data)]
            new_settings = self._use(news)
            here = self._rows()
            for key in news:
                if key in here or news[key] is None:  # as this ADA writes it, or two versions of ADA would correct each other forever
                    base[key][1:] = [_short(here.get(key)), _by_me(key, here.get(key))]
            self.state["changed"] = {key: when for key, when in self.state["changed"].items() if key not in news}
            self.state["epoch"] = answer["epoch"]
            self.state["since"] = max([self.state["since"], *(row["rev"] for row in (*answer["rows"], *answer["saved"]))])
            self._keep()
        if new_settings:
            self.on_settings()
        if any(key.startswith("task/") for key in news) or new_settings:
            self.planner.tidy()

    def _theirs(self, key, data, mine, known, at):
        """Take the version of the other laptop?"""
        if not known or known[1] == _short(mine) or mine is None and key.startswith("setting/"):
            return True  # I didn't change it here, or this laptop has just been connected
        me, they = _i_did(_by_me(key, mine), known[2]), _i_did(_by_me(key, data), known[2])
        return they if me != they else at >= self.state["changed"].get(key, self.clock())

    def _use(self, news):
        """Put these into my timetable, goals and settings. Returns: did a setting change? What this ADA can't read stays as it is on both sides."""
        tasks, goals, settings = {}, {}, {}
        for key, data in news.items():
            kind, _, own_id = key.partition("/")
            try:
                if kind == "task":
                    tasks[own_id] = data and _check_task(data, own_id)
                elif kind == "goal":
                    goals[own_id] = data and _check_goal(data, own_id)
                elif own_id in SETTINGS and data is not None:
                    self.check_settings({own_id: data})
                    settings[own_id] = data
                self.state["odd"] = [other for other in self.state["odd"] if other != key]
            except Exception as error:  # from a newer ADA
                logging.warning("Sync: a %s that this ADA can't read (%s)", kind, type(error).__name__)
                self.state["odd"] = [*{*self.state["odd"], key}]
        if tasks:
            self.planner.merge(tasks)
        if goals:
            before = self.store.get("goals", [])
            kept = [goals.get(goal["id"], goal) for goal in before]
            self.store.set("goals", [*filter(None, kept), *(goal for own_id, goal in goals.items() if goal and all(own_id != old["id"] for old in before))])
        old = self.store.get("settings") or {}
        if settings and {**old, **settings} != old:
            self.store.set("settings", {**old, **settings})
            return True
        return False

    def _keep(self):
        self.store.set("sync", self.state)

    # --- Supabase ---

    def _post(self, path, what, more=()):
        self.http = self.http or httpx.Client(timeout=10, follow_redirects=False)
        return self.http.post(self.state["url"] + path, json=what, headers={"apikey": self.state["key"], **dict(more)})

    def _sign_in(self, how, what):
        answer = self._post(f"/auth/v1/token?grant_type={how}", what)
        if how == "refresh_token" and answer.status_code in (400, 401, 403):
            raise Lost
        answer.raise_for_status()
        found = answer.json()
        self.token, self.ends = found["access_token"], self.clock() + found.get("expires_in", 3600) - 60
        self.secrets.write(found["refresh_token"], SECRET)  # each one works only once

    def _sign_up(self, email, password):
        answer = self._post("/auth/v1/signup", {"email": email, "password": password})
        found = answer.json() if answer.content else {}
        if answer.status_code in (400, 422, 429) or answer.status_code == 403:
            why = found.get("error_code") or found.get("code")
            raise Refused(REFUSALS.get(why, "Supabase didn't make this account. Check the email address and the password."))
        answer.raise_for_status()
        if not found.get("access_token"):  # it doesn't say so if there is an account already
            raise Refused("Almost there: open the link in the email you get now, then sign in here. No email? You may have an account already.")

    def _ask(self, function, what):
        for again in (False, True):
            if not self.token or not 0 < self.ends - self.clock() < 86400 or again:
                old = self.secrets.read(SECRET)
                if not old:
                    raise Lost
                self._sign_in("refresh_token", {"refresh_token": old})
            answer = self._post(f"/rest/v1/rpc/{function}", what, {"Authorization": f"Bearer {self.token}"})
            if answer.status_code != 401:
                break
        else:
            raise Lost
        answer.raise_for_status()
        return answer.json() if answer.content else None


def _status(error):
    return error.response.status_code if isinstance(error, httpx.HTTPStatusError) else None


class Connect(BaseModel):
    url: str = Field("", max_length=200)  # "": the project in account.json
    key: str = Field("", max_length=1000)
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)
    new: bool = False


class Share(BaseModel):
    on: bool


def add_routes(app, sync):
    @app.get("/api/sync")
    def look():
        return sync.look()

    @app.put("/api/sync")
    def connect(what: Connect):
        sync.connect(what.url, what.key, what.email, what.password, what.new)
        return sync.look()

    @app.post("/api/sync")
    def now():
        sync.now()
        return sync.look()

    @app.put("/api/sync/share")
    def share(what: Share):
        sync.share(what.on)
        return sync.look()

    @app.delete("/api/sync")
    def turn_off():
        sync.turn_off(remember=True)

    @app.delete("/api/sync/online")
    def delete_online():
        sync.delete_online()
