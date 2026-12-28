"""Today's Sarvam calls, and the limit. Nothing here reaches Sarvam."""
import re
from pathlib import Path

import pytest

from backend import sarvam
from backend.sarvam.meter import Meter
from backend.store import Store


@pytest.fixture
def day():
    return ["2026-12-27"]


@pytest.fixture
def told():
    return []


@pytest.fixture
def limit():
    return [3]


@pytest.fixture
def meter(tmp_path, monkeypatch, day, told, limit):
    meter = Meter(Store(tmp_path), lambda: limit[0], lambda: told.append(1), lambda: day[0])
    monkeypatch.setattr(sarvam, "meter", meter)
    return meter


def call(product="Prism", job=lambda: "answer"):
    return sarvam.time_limit(5, product)(job)()


def test_counts_each_product_and_starts_again_every_day(meter, day):
    call("Prism"), call("Prism"), call("Bulbul")
    assert meter.count() == {"Prism": 2, "Bulbul": 1}
    day[0] = "2026-12-28"
    assert meter.count() == {} and call() == "answer"


def test_the_count_survives_a_restart(meter, tmp_path, day):
    call()
    meter.store.db.close()
    assert Meter(Store(tmp_path), today=lambda: day[0]).count() == {"Prism": 1}


def test_at_the_limit_nothing_is_sent_and_i_hear_it_once(meter, told, limit):
    sent = []
    for _ in range(3):
        call(job=lambda: sent.append(1))
    for _ in range(4):
        with pytest.raises(sarvam.LimitReached) as error:
            call(job=lambda: sent.append(1))
    assert len(sent) == 3 and told == [1] and "limit" in sarvam.refusal(error.value)
    limit[0] = 4
    call(job=lambda: sent.append(1))
    with pytest.raises(sarvam.NoKey):  # so everything that works without a key works now too
        call()
    assert len(sent) == 4 and told == [1, 1]


def test_no_ai_at_all(meter, limit):
    limit[0] = 0
    with pytest.raises(sarvam.LimitReached):
        call()
    assert meter.count() == {}


def test_a_failed_call_counts_but_one_without_a_key_doesnt(meter):
    def no_key():
        raise sarvam.NoKey
    with pytest.raises(sarvam.NoKey):
        call(job=no_key)
    assert meter.count() == {}
    with pytest.raises(ZeroDivisionError):
        call(job=lambda: 1 / 0)
    assert meter.count() == {"Prism": 1}


def test_every_sarvam_call_is_counted():
    """A new product can't be forgotten: whoever uses client() has to name itself."""
    for path in Path(sarvam.__file__).parent.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert text.count("client().") == len(re.findall(r'^@time_limit\(.*, ".+"\)$|time_limit\(.+, NAMES\[model\]\)\(lambda: client\(\)', text, re.M)), path.name
