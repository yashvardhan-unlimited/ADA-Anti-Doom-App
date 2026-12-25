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
        self.db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")

    def get(self, key, default=None):
        with self.lock:
            row = self.db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, json.dumps(value)))
