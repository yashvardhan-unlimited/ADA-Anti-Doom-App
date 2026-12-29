"""Everything ADA remembers, in one SQLite file on this laptop."""
import contextlib
import json
import os
import shutil
import sqlite3
import threading
import time
from dataclasses import astuple
from pathlib import Path

from .focus.engine import Event


def data_dir():
    return Path(os.environ.get("ADA_DATA_DIR") or Path(os.environ["LOCALAPPDATA"], "ADA"))


KEPT = ("videos", "sessions", "events", "tasks", "blocks", "screen")  # and SPARE, which a backup leaves out
SPARE = ("undo", "answers")
HERE = ("shorts", "update", "update_asked", "calls", "own_voice", "own_voices", "sync", "laptop", "friends")  # settings about this laptop, not about me. A backup leaves them alone
KEEP_DAYS, KEEP_OTHERS = 7, 3
COPY_AGAIN = 3600  # seconds


class NewerData(Exception):
    """A newer ADA made this file. An older one could spoil it, so it stays closed."""


def _check(db):
    found = db.execute("PRAGMA quick_check(1)").fetchone()[0]
    if found != "ok":
        raise sqlite3.DatabaseError(found)


def _first(db):
    db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    # study = Prism's probability. mine = my correction: 1 study, 0 distraction, NULL none.
    db.execute("""CREATE TABLE IF NOT EXISTS videos (
        id TEXT PRIMARY KEY, title TEXT NOT NULL, channel TEXT NOT NULL, study REAL NOT NULL,
        mine INTEGER, asked INTEGER NOT NULL DEFAULT 0, added INTEGER NOT NULL DEFAULT (unixepoch()))""")
    # Prism's answers for each task: is it study, and does it help with the task (NULL: there was no task)
    db.execute("""CREATE TABLE IF NOT EXISTS answers (
        video TEXT NOT NULL, task TEXT NOT NULL, study REAL NOT NULL, fits REAL, PRIMARY KEY (video, task))""")
    db.execute("CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, start REAL NOT NULL, end REAL)")
    db.execute("""CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY, session INTEGER NOT NULL, start REAL NOT NULL, end REAL NOT NULL,
        app TEXT NOT NULL, site TEXT NOT NULL, title TEXT NOT NULL, video TEXT NOT NULL,
        shorts TEXT NOT NULL, playing INTEGER NOT NULL, idle INTEGER NOT NULL)""")
    # The timetable. Each row holds one task, one block or one earlier timetable as JSON.
    db.execute("CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, place INTEGER NOT NULL, data TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS blocks (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS undo (id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL)")
    # Screen time: one row for each stay in an app or on a website
    db.execute("CREATE TABLE IF NOT EXISTS screen (id INTEGER PRIMARY KEY, start REAL NOT NULL, end REAL NOT NULL, key TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS screen_by_end ON screen (end)")
    db.execute("CREATE INDEX IF NOT EXISTS events_by_session ON events (session, start)")


# UPGRADES[n] takes the file from version n to n + 1. Never change one that people have. Add the next one below it.
UPGRADES = [_first]


class Store:
    def __init__(self, folder=None):
        self.folder = Path(folder or data_dir())
        self.folder.mkdir(parents=True, exist_ok=True)
        self.backups = self.folder / "backups"
        self.lock = threading.Lock()  # the watcher, the server and the window all use this one connection
        self.restored = None  # the file was damaged: the day of the copy that took its place, or "" if there was none
        self.db = None
        try:
            self._open()
        except sqlite3.OperationalError:  # locked, or the disk is full. The file itself is fine
            raise
        except sqlite3.DatabaseError:
            self._repair()

    def _open(self):
        self.db = db = sqlite3.connect(self.folder / "ada.db", check_same_thread=False)
        db.row_factory = sqlite3.Row
        _check(db)
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > len(UPGRADES):
            db.close()
            raise NewerData
        if version < len(UPGRADES):
            if db.execute("SELECT 1 FROM sqlite_master").fetchone():
                self._copy(f"before-{version + 1}-{time.strftime('%Y-%m-%d')}.db")
                self._tidy("before-*", KEEP_OTHERS)
            try:
                with db:  # all of it or nothing
                    db.execute("BEGIN IMMEDIATE")
                    for upgrade in UPGRADES[version:]:
                        upgrade(db)
                    db.execute(f"PRAGMA user_version = {len(UPGRADES)}")
            except Exception:
                db.close()
                raise
        # ADA writes every second during a session. This keeps those writes cheap.
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("PRAGMA synchronous = NORMAL")

    def _repair(self):
        """Keep the damaged file, and go on with the newest copy that is whole."""
        self.db.close()
        self.backups.mkdir(exist_ok=True)
        file, stamp = self.folder / "ada.db", time.strftime("%Y-%m-%d %H%M%S")
        for end in ("", "-wal", "-shm"):
            part = Path(f"{file}{end}")
            if part.exists():
                part.replace(self.backups / f"damaged {stamp}.db{end}")
        self._tidy("damaged *.db", KEEP_OTHERS)
        copies = [*self.backups.glob("day-*.db"), *self.backups.glob("before-*.db")]
        for copy in sorted(copies, key=lambda path: (path.stem[-10:], path.stat().st_mtime), reverse=True):
            shutil.copyfile(copy, file)
            try:
                self._open()
            except (sqlite3.DatabaseError, NewerData):
                self.db.close()
                file.unlink()
            else:
                self.restored = copy.stem[-10:]
                return
        self._open()
        self.restored = ""

    def _copy(self, name):
        self.backups.mkdir(exist_ok=True)
        part = self.backups / "unfinished"
        part.unlink(missing_ok=True)
        with contextlib.closing(sqlite3.connect(part)) as copy:
            self.db.backup(copy)
            copy.execute("PRAGMA journal_mode = DELETE")  # one file, without helpers
        part.replace(self.backups / name)

    def _tidy(self, names, keep):
        for old in sorted(self.backups.glob(names))[:-keep]:
            for end in ("", "-wal", "-shm"):
                Path(f"{old}{end}").unlink(missing_ok=True)

    def back_up(self, day=None):
        """One copy a day, for a week. Today's is made again every hour. Cheap to call often."""
        name = f"day-{day or time.strftime('%Y-%m-%d')}.db"
        copy = self.backups / name
        if copy.exists() and abs(time.time() - copy.stat().st_mtime) < COPY_AGAIN:
            return
        with self.lock:
            _check(self.db)
            self._copy(name)
        self._tidy("day-*.db", KEEP_DAYS)

    def get(self, key, default=None):
        with self.lock:
            row = self.db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, json.dumps(value)))

    def forget(self):
        """Delete everything except the scroll count, or deleting my data would open a locked feed."""
        with self.lock:
            with self.db:
                self.db.execute("DELETE FROM settings WHERE key != 'shorts'")
                for table in (*KEPT, *SPARE):
                    self.db.execute(f"DELETE FROM {table}")
            self.db.execute("VACUUM")  # so nothing is left behind in the file
            self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            shutil.rmtree(self.backups, ignore_errors=True)

    def dump(self, all_of_it=False):
        """Everything that a backup holds. all_of_it: also my Undo, to put everything back as it was."""
        with self.lock:
            settings = {row["key"]: json.loads(row["value"]) for row in self.db.execute(f"SELECT * FROM settings WHERE key NOT IN {HERE}")}
            tables = {table: [dict(row) for row in self.db.execute(f"SELECT * FROM {table}")] for table in (*KEPT, *SPARE * all_of_it)}
        return {"settings": settings, "tables": tables}

    def load(self, data, all_of_it=False):
        """The opposite of dump(). It replaces all or nothing, and a locked feed stays locked."""
        kinds = {"TEXT": str, "INTEGER": int, "REAL": (int, float)}
        with self.lock, self.db:
            self.db.execute(f"DELETE FROM settings WHERE key NOT IN {HERE}")
            self.db.executemany("INSERT INTO settings VALUES (?, ?)",
                                [(key, json.dumps(value)) for key, value in data["settings"].items() if key not in HERE])
            for table in SPARE:
                self.db.execute(f"DELETE FROM {table}")
            for table in (*KEPT, *SPARE * all_of_it):
                columns = {row["name"]: kinds[row["type"]] for row in self.db.execute(f"PRAGMA table_info({table})")}
                self.db.execute(f"DELETE FROM {table}")
                for row in data["tables"][table]:
                    if not (row.keys() <= columns.keys() and all(v is None or isinstance(v, columns[name]) for name, v in row.items())):
                        raise ValueError(table)
                    self.db.execute(f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", list(row.values()))

    def video(self, video_id):
        with self.lock:
            row = self.db.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()
        return dict(row) if row else None

    def recent_videos(self, count=5):
        with self.lock:
            return [dict(row) for row in self.db.execute(
                "SELECT * FROM videos ORDER BY added DESC, rowid DESC LIMIT ?", (count,))]

    def add_video(self, video_id, title, channel, study):
        """study: Prism's newest answer. My own correction stays."""
        with self.lock, self.db:
            self.db.execute("""INSERT INTO videos (id, title, channel, study) VALUES (?, ?, ?, ?)
                ON CONFLICT (id) DO UPDATE SET study = excluded.study""", (video_id, title, channel, study))

    def answer(self, video_id, task):
        """(study, fits) from Prism for this video and this task, or None if it wasn't asked yet."""
        with self.lock:
            row = self.db.execute("SELECT study, fits FROM answers WHERE video = ? AND task = ?", (video_id, task)).fetchone()
        return tuple(row) if row else None

    def add_answer(self, video_id, task, study, fits):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO answers VALUES (?, ?, ?, ?)", (video_id, task, study, fits))

    def correct_video(self, video_id, study):
        with self.lock, self.db:
            self.db.execute("UPDATE videos SET mine = ? WHERE id = ?", (int(study), video_id))

    def mark_asked(self, video_id):
        with self.lock, self.db:
            self.db.execute("UPDATE videos SET asked = 1 WHERE id = ?", (video_id,))

    # --- Study sessions ---

    def open_session(self, now):
        with self.lock, self.db:
            return self.db.execute("INSERT INTO sessions (start) VALUES (?)", (now,)).lastrowid

    def close_session(self, session, now):
        with self.lock, self.db:
            self.db.execute("UPDATE sessions SET end = ? WHERE id = ?", (now, session))

    def close_open_sessions(self):
        with self.lock, self.db:
            self.db.execute("""UPDATE sessions SET end = COALESCE(
                (SELECT MAX(end) FROM events WHERE session = sessions.id), start) WHERE end IS NULL""")

    def sessions_since(self, moment):
        with self.lock:
            return [row["id"] for row in self.db.execute(
                "SELECT id FROM sessions WHERE end IS NULL OR end >= ? ORDER BY start", (moment,))]

    def add_event(self, session, event):
        with self.lock, self.db:
            return self.db.execute(
                "INSERT INTO events (session, start, end, app, site, title, video, shorts, playing, idle)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (session, *astuple(event))).lastrowid

    def extend_event(self, row, end):
        with self.lock, self.db:
            self.db.execute("UPDATE events SET end = ? WHERE id = ?", (end, row))

    def events(self, session):
        with self.lock:
            rows = self.db.execute("""SELECT start, end, app, site, title, video, shorts, playing, idle
                FROM events WHERE session = ? ORDER BY start, id""", (session,)).fetchall()
        return [Event(*row[:7], bool(row["playing"]), bool(row["idle"])) for row in rows]

    # --- Screen time ---

    def add_stay(self, now, key):
        with self.lock, self.db:
            return self.db.execute("INSERT INTO screen (start, end, key) VALUES (?, ?, ?)", (now, now, key)).lastrowid

    def extend_stay(self, row, end):
        """False if the row is gone, because I deleted my data."""
        with self.lock, self.db:
            return self.db.execute("UPDATE screen SET end = ? WHERE id = ?", (end, row)).rowcount > 0

    def forget_stays(self, before):
        with self.lock, self.db:
            self.db.execute("DELETE FROM screen WHERE end < ?", (before,))

    def stays(self, start, end):
        with self.lock:
            return [tuple(row) for row in self.db.execute(
                "SELECT start, end, key FROM screen WHERE end >= ? AND start < ? ORDER BY start, id", (start, end))]

    # --- The timetable ---

    def load_plan(self):
        """(tasks in the order I added them, blocks), as dictionaries"""
        with self.lock:
            tasks = self.db.execute("SELECT data FROM tasks ORDER BY place").fetchall()
            blocks = self.db.execute("SELECT data FROM blocks").fetchall()
        return [json.loads(row[0]) for row in tasks], [json.loads(row[0]) for row in blocks]

    def save_plan(self, tasks, blocks, before=None, message=None, back_to=None, keep=20):
        """Replaces the whole timetable at once, so it is never half saved.

        before: the timetable to go back to, for Undo. message: what changed. back_to: the row that Undo has just used."""
        # ponytail: rewrites every row. Save only the changed ones if there are ever thousands of tasks.
        with self.lock, self.db:
            self.db.execute("DELETE FROM tasks")
            self.db.execute("DELETE FROM blocks")
            self.db.executemany("INSERT INTO tasks VALUES (?, ?, ?)",
                                [(t["id"], n, json.dumps(t)) for n, t in enumerate(tasks)])
            self.db.executemany("INSERT INTO blocks VALUES (?, ?)", [(b["id"], json.dumps(b)) for b in blocks])
            row = None
            if before is not None:
                row = self.db.execute("INSERT INTO undo (data) VALUES (?)", (json.dumps(before),)).lastrowid
                self.db.execute("DELETE FROM undo WHERE id <= ?", (row - keep,))
            if back_to is not None:
                self.db.execute("DELETE FROM undo WHERE id = ?", (back_to,))
            if message is not None:
                self.db.execute("INSERT OR REPLACE INTO settings VALUES ('plan_message', ?)", (json.dumps({**message, "undo": row}),))

    def undo(self, row):
        """The earlier timetable, if it is still the latest one."""
        with self.lock:
            last = self.db.execute("SELECT id, data FROM undo ORDER BY id DESC LIMIT 1").fetchone()
        return json.loads(last["data"]) if last and last["id"] == row else None

    def change_undo(self, change):
        """change(an earlier timetable) -> the same one with the news from another laptop"""
        with self.lock, self.db:
            for row in self.db.execute("SELECT id, data FROM undo").fetchall():
                self.db.execute("UPDATE undo SET data = ? WHERE id = ?", (json.dumps(change(json.loads(row["data"]))), row["id"]))

    def last_undo(self):
        with self.lock:
            return self.db.execute("SELECT MAX(id) FROM undo").fetchone()[0]
