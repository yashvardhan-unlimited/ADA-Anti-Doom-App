"""Everything ADA remembers, in one SQLite file on this laptop."""
import json
import os
import sqlite3
import threading
from pathlib import Path


def data_dir():
    return Path(os.environ.get("ADA_DATA_DIR") or Path(os.environ["LOCALAPPDATA"], "ADA"))


class Store:
    def __init__(self, folder=None):
        folder = Path(folder or data_dir())
        folder.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()  # the watcher, the server and the window all use this one connection
        self.db = sqlite3.connect(folder / "ada.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        # study = Prism's probability. mine = my correction: 1 study, 0 distraction, NULL none.
        self.db.execute("""CREATE TABLE IF NOT EXISTS videos (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, channel TEXT NOT NULL, study REAL NOT NULL,
            mine INTEGER, asked INTEGER NOT NULL DEFAULT 0, added INTEGER NOT NULL DEFAULT (unixepoch()))""")

    def get(self, key, default=None):
        with self.lock:
            row = self.db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, json.dumps(value)))

    def video(self, video_id):
        with self.lock:
            row = self.db.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()
        return dict(row) if row else None

    def recent_videos(self, count=5):
        with self.lock:
            return [dict(row) for row in self.db.execute(
                "SELECT * FROM videos ORDER BY added DESC, rowid DESC LIMIT ?", (count,))]

    def add_video(self, video_id, title, channel, study):
        with self.lock, self.db:
            self.db.execute("INSERT OR IGNORE INTO videos (id, title, channel, study) VALUES (?, ?, ?, ?)",
                            (video_id, title, channel, study))

    def correct_video(self, video_id, study):
        with self.lock, self.db:
            self.db.execute("UPDATE videos SET mine = ? WHERE id = ?", (int(study), video_id))

    def mark_asked(self, video_id):
        with self.lock, self.db:
            self.db.execute("UPDATE videos SET asked = 1 WHERE id = ?", (video_id,))
