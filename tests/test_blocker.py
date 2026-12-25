"""The decision made inside the mouse and keyboard hooks, without installing any hook."""
import pytest

from backend import blocker as B

SHORTS, OTHER = 100, 200


@pytest.fixture
def block():
    b = B.InputBlocker()
    b.hwnd, b.keys, b.until = SHORTS, True, 10.0
    return b


@pytest.mark.parametrize("key", [0x21, 0x22, 0x26, 0x28])
def test_feed_keys_are_swallowed(block, key):
    assert block.swallows_key(key, front=SHORTS, ctrl=False, now=9)


def test_other_keys_pass(block):
    assert not any(block.swallows_key(k, SHORTS, False, 9) for k in range(256) if k not in (0x21, 0x22, 0x26, 0x28))


def test_everything_passes_in_another_window(block):
    assert not block.swallows_key(0x28, OTHER, False, 9)
    assert not block.swallows_wheel(OTHER, False, 9)


def test_wheel_over_shorts_is_swallowed_but_zoom_is_not(block):
    assert block.swallows_wheel(SHORTS, False, 9)
    assert not block.swallows_wheel(SHORTS, True, 9)


def test_ctrl_page_down_still_switches_tabs(block):
    assert not block.swallows_key(0x22, SHORTS, True, 9)


def test_arrow_keys_work_while_typing(block):
    block.keys = False
    assert not block.swallows_key(0x28, SHORTS, False, 9)


def test_input_returns_if_the_rest_of_ada_hangs(block):
    assert not block.swallows_wheel(SHORTS, False, 11)
    assert not block.swallows_key(0x28, SHORTS, False, 11)
