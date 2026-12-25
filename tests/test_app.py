"""What app.py must survive. The windows themselves are tested by hand."""
from types import SimpleNamespace

from backend.app import App


def test_one_error_in_a_window_does_not_stop_the_others_for_good(caplog):
    app, again = App.__new__(App), []
    app.root = SimpleNamespace(after=lambda ms, job: again.append(job))

    def broken():
        raise RuntimeError("no such window")
    app.update_windows = broken
    app.follow()
    assert again == [app.follow] and "no such window" in caplog.text
