"""My data must survive upgrades, damage and mistakes."""
import contextlib
import sqlite3

import pytest

from backend import store as storage
from backend.store import NewerData, Store


def version(file):
    with contextlib.closing(sqlite3.connect(file)) as db:
        return db.execute("PRAGMA user_version").fetchone()[0]


def closed(store):
    store.db.close()
    return store.folder


def damage(folder):
    """Write nonsense over the middle of the file, as a failing disk does."""
    for end in ("-wal", "-shm"):
        (folder / f"ada.db{end}").unlink(missing_ok=True)
    file = folder / "ada.db"
    data = bytearray(file.read_bytes())
    data[100:] = b"\x5a" * (len(data) - 100)
    file.write_bytes(data)


def names(folder):
    return sorted(path.name for path in (folder / "backups").glob("*"))


def test_a_new_file_has_the_newest_version_and_needs_no_copy(tmp_path):
    assert version(closed(Store(tmp_path)) / "ada.db") == len(storage.UPGRADES)
    assert not (tmp_path / "backups").exists()


def test_a_file_from_before_version_numbers_keeps_everything(tmp_path):
    store = Store(tmp_path)
    store.set("settings", {"name": "Yash"})
    store.db.execute("PRAGMA user_version = 0")
    closed(store)
    store = Store(tmp_path)
    assert store.get("settings") == {"name": "Yash"} and version(tmp_path / "ada.db") == len(storage.UPGRADES)
    assert len(names(tmp_path)) == 1 and names(tmp_path)[0].startswith("before-")


def test_an_upgrade_copies_first(tmp_path, monkeypatch):
    store = Store(tmp_path)
    store.set("a", 1)
    closed(store)
    monkeypatch.setattr(storage, "UPGRADES", [*storage.UPGRADES, lambda db: db.execute("CREATE TABLE extra (x)")])
    store = Store(tmp_path)
    assert store.get("a") == 1 and store.db.execute("SELECT * FROM extra").fetchall() == []
    copy = tmp_path / "backups" / names(tmp_path)[0]
    assert version(copy) == len(storage.UPGRADES) - 1


def test_a_failed_upgrade_changes_nothing(tmp_path, monkeypatch):
    store = Store(tmp_path)
    store.set("a", 1)
    closed(store)
    before = len(storage.UPGRADES)

    def breaks(db):
        db.execute("DELETE FROM settings")
        raise ZeroDivisionError
    with monkeypatch.context() as patch:
        patch.setattr(storage, "UPGRADES", [*storage.UPGRADES, breaks])
        with pytest.raises(ZeroDivisionError):
            Store(tmp_path)
    assert version(tmp_path / "ada.db") == before and Store(tmp_path).get("a") == 1


def test_an_older_ada_leaves_newer_data_alone(tmp_path):
    store = Store(tmp_path)
    store.db.execute("PRAGMA user_version = 99")
    closed(store)
    before = (tmp_path / "ada.db").read_bytes()
    with pytest.raises(NewerData):
        Store(tmp_path)
    assert (tmp_path / "ada.db").read_bytes() == before


def test_one_copy_a_day_for_a_week(tmp_path):
    store = Store(tmp_path)
    for day in range(10, 20):
        store.set("day", day)
        store.back_up(f"2026-12-{day}")
        store.set("day", 0)
        store.back_up(f"2026-12-{day}")  # there is one already
    assert names(tmp_path) == [f"day-2026-12-{day}.db" for day in range(13, 20)]
    with contextlib.closing(sqlite3.connect(tmp_path / "backups" / "day-2026-12-19.db")) as db:
        assert db.execute("SELECT value FROM settings WHERE key = 'day'").fetchone() == ("19",)


def test_damage_brings_back_the_newest_good_copy(tmp_path):
    store = Store(tmp_path)
    for day in (10, 11, 12):
        store.set("day", day)
        store.back_up(f"2026-12-{day}")
    closed(store)
    (tmp_path / "backups" / "day-2026-12-12.db").write_bytes(b"broken too")
    damage(tmp_path)
    store = Store(tmp_path)
    assert store.get("day") == 11 and store.restored == "2026-12-11"
    assert any(name.startswith("damaged") for name in names(tmp_path))  # nothing is thrown away
    closed(store)
    assert Store(tmp_path).restored is None  # said once


def test_damage_without_a_copy_still_starts(tmp_path):
    closed(Store(tmp_path))
    damage(tmp_path)
    store = Store(tmp_path)
    store.set("a", 1)
    assert store.restored == "" and store.get("a") == 1


def test_a_healthy_file_isnt_restored(tmp_path):
    closed(Store(tmp_path))
    assert Store(tmp_path).restored is None


def test_a_damaged_file_is_never_kept_as_a_copy(tmp_path):
    store = Store(tmp_path)
    for n in range(400):
        store.add_video(str(n), "t" * 200, "c", 0.5)
    store.back_up("2026-12-10")
    folder = closed(store)
    damage(folder)
    store = Store.__new__(Store)
    store.folder, store.backups, store.lock = folder, folder / "backups", storage.threading.Lock()
    store.db = sqlite3.connect(folder / "ada.db")
    with pytest.raises(sqlite3.DatabaseError):
        store.back_up("2026-12-11")
    store.db.close()
    assert names(folder) == ["day-2026-12-10.db"]


def test_deleting_my_data_deletes_the_copies(tmp_path):
    store = Store(tmp_path)
    store.set("settings", {"name": "Yash"})
    store.back_up("2026-12-10")
    store.forget()
    assert not (tmp_path / "backups").exists()
    assert all(b"Yash" not in path.read_bytes() for path in tmp_path.rglob("*") if path.is_file())
