from backend.store import Store


def test_values_survive_a_restart(tmp_path):
    lock = {"scrolls": 3, "window_start": 1, "locked_until": 2, "seen": ["a"]}
    Store(tmp_path).set("shorts", lock)
    assert Store(tmp_path).get("shorts") == lock


def test_missing_value_gives_the_default(tmp_path):
    assert Store(tmp_path).get("task", {}) == {}
