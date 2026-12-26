"""Which videos ADA checks, when it asks Prism, and what it does with the answer. Prism is a fake here."""
import pytest

from backend.store import Store
from backend.videos import Judge, clean_title, is_aside, video_id

TASK = "Micrograd"


@pytest.mark.parametrize("url, expected", [
    ("youtube.com/watch?v=aircAruvnKk", "aircAruvnKk"),
    ("https://www.youtube.com/watch?app=desktop&v=aircAruvnKk&t=30s", "aircAruvnKk"),
    ("youtube.com/shorts/Md5tj8ct9BA", "Md5tj8ct9BA"),
    ("youtube.com/shorts/", None),
    ("youtube.com/results?search_query=v=abc", None),
    ("example.com/watch?v=aircAruvnKk", None),
    ("", None),
])
def test_video_id(url, expected):
    assert video_id(url) == expected


@pytest.mark.parametrize("window, expected", [
    ("Beyonder vs Thor - YouTube - Google Chrome", "Beyonder vs Thor"),
    ("(3) Beyonder vs Thor - YouTube - Brave", "Beyonder vs Thor"),
    ("A - B - YouTube and 2 more pages - Personal - Microsoft\u200b Edge", "A - B"),
    ("YouTube - Google Chrome", ""),
    ("youtube.com/watch?v=x - Google Chrome", ""),
])
def test_clean_title(window, expected):
    assert clean_title(window) == expected


class Setup:
    def __init__(self, folder, answer=0.9):
        self.store, self.answer, self.asked = Store(folder), answer, []
        self.judge = Judge(self.store, ask=self.prism, run=lambda job, *args: job(*args))

    def prism(self, *args):
        self.asked.append(args)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer if isinstance(self.answer, tuple) else (self.answer, None)

    def watch(self, seconds, video="v1", title="T", channel="C", start=0, tab="t", task=TASK):
        """Stay on one video, looking twice a second. Returns the cards that were asked for."""
        looks = [self.judge.see(tab, video, title, lambda: channel, task, start + i / 2)
                 for i in range(int(seconds * 2) + 1)]
        return [card for card in looks if card]


@pytest.fixture
def setup(tmp_path):
    return Setup(tmp_path)


def test_study_video_is_checked_once_and_ada_stays_quiet(setup):
    assert setup.watch(20) == []
    assert setup.asked == [("T", "C", TASK)]
    assert setup.judge.label("v1") == "study"


@pytest.mark.parametrize("p, label", [
    (0.70, "study"), (0.69, "unsure"), (0.31, "unsure"), (0.30, "distraction")])
def test_limits(setup, p, label):
    setup.answer = p
    setup.watch(5)
    assert setup.judge.label("v1") == label


def test_distraction_shows_one_card_per_visit(setup):
    setup.answer = 0.1
    assert setup.watch(30) == ["distraction"]
    setup.judge.leave("t")
    assert setup.watch(30, start=100) == ["distraction"]
    assert len(setup.asked) == 1


def test_unsure_video_is_asked_about_only_once_ever(setup):
    setup.answer = 0.5
    assert setup.watch(10) == ["unsure"]
    setup.judge.leave("t")
    assert setup.watch(10, start=100) == []


def test_my_correction_beats_prism(setup):
    setup.answer = 0.1
    setup.watch(5)
    setup.judge.correct("v1", True)
    setup.judge.leave("t")
    assert setup.watch(10, start=100) == []
    assert setup.judge.label("v1") == "study"


def test_waits_for_the_new_title_after_the_address_changes(setup):
    setup.watch(1, video="v2", title="Old video")
    setup.watch(5, video="v2", title="New video", start=1.5)
    assert [title for title, *_ in setup.asked] == ["New video"]


def test_waits_for_the_channel_but_not_forever(setup):
    setup.watch(10, channel="")
    assert setup.asked == []
    setup.watch(10, channel="", start=10.5)
    assert setup.asked == [("T", "", TASK)]


def test_does_not_ask_before_the_page_has_a_title(setup):
    setup.watch(30, title="")
    assert setup.asked == []


def test_a_failed_call_is_quiet_and_tried_again_later(setup):
    setup.answer = TimeoutError()
    assert setup.watch(30) == []
    assert len(setup.asked) == 1
    setup.answer = 0.1
    assert setup.watch(60, start=30.5) == ["distraction"]


def test_labels_survive_a_restart(setup, tmp_path):
    setup.watch(5)
    assert Judge(Store(tmp_path), ask=None).label("v1") == "study"


def test_a_lesson_about_something_else_is_study_but_not_for_this_task(setup):
    setup.answer = (0.9, 0.05)
    assert setup.watch(30) == ["aside"]                       # one card for each visit
    assert setup.judge.label("v1") == "study"                 # never a distraction
    assert is_aside(setup.store, setup.store.video("v1"), TASK)


def test_another_task_is_a_new_question_and_each_answer_is_kept(setup):
    setup.answer = (0.9, 0.05)
    setup.watch(10)
    setup.answer = (0.9, 0.95)
    assert setup.watch(10, start=20, task="Guitar") == []     # my task changed while I watched
    assert [task for *_, task in setup.asked] == [TASK, "Guitar"]
    setup.judge.leave("t")
    assert setup.watch(10, start=40) == ["aside"] and len(setup.asked) == 2
    assert not is_aside(setup.store, setup.store.video("v1"), "guitar ")


def test_a_distraction_for_one_task_can_be_study_for_another(setup):
    setup.answer = (0.1, 0.02)
    assert setup.watch(10) == ["distraction"]
    setup.answer = (0.2, 0.9)                                 # my task is about this match
    assert setup.watch(10, start=20, task="Match report") == [] and setup.judge.label("v1") == "study"
    setup.judge.leave("t")
    assert setup.watch(10, start=40) == ["distraction"]


@pytest.mark.parametrize("mine, cards", [(True, []), (False, ["distraction"])])
def test_my_correction_wins_for_every_task(setup, mine, cards):
    setup.answer = (0.9, 0.05)
    setup.watch(10)
    setup.judge.correct("v1", mine)
    for n, task in enumerate([TASK, "Guitar", ""], 1):
        setup.judge.leave("t")
        assert setup.watch(10, start=n * 100, task=task) == cards
    assert len(setup.asked) == 1 and not is_aside(setup.store, setup.store.video("v1"), TASK)
