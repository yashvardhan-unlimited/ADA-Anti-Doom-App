"""The Guard: fun is fine while my tasks are safe. Every rule, with a pretend clock."""
from dataclasses import replace

import pytest

from backend import guard as module
from backend.cards import NOTICE
from backend.focus.engine import AWAY_SECONDS
from backend.focus.groups import TYPES, group_of, type_of
from backend.focus.screen import Screen
from backend.guard import NEAR, OVER, SPARE, STOP, Guard
from backend.planner.planner import Refused
from backend.planner.schedule import MOMENT, Task
from backend.planner.spare import latest
from tests.test_planner import World
from tests.test_schedule import FRI, SAT, SUN, deadline, session, t

# On Saturday I'm free from 10:00 to 23:00, with 10 minutes between two tasks.
GAME, INSTAGRAM = "cs2.exe", "instagram.com"


class Life(World):
    """My day: what is in front, second by second."""
    def __init__(self, folder, clock="15:00", day=SAT):
        super().__init__(folder, t(day, clock))
        self.advice, self.call = [], False
        self.restart()

    def restart(self):
        self.open()
        self.screen = Screen(self.store)
        self.guard = Guard(self.store, self.planner, clock=lambda: self.now, show=self.advice.append, in_call=lambda: self.call)

    def use(self, key, minutes, idle=0, playing=False, step=5):
        """Use something for so long. Returns what ADA said."""
        before = len(self.advice)
        for _ in range(int(minutes * 60 / step)):
            self.now += step
            self.screen.record(self.now, idle, key, playing)
            self.guard.tick(key, self.guard.kind_of(key), idle < AWAY_SECONDS or playing)
        return self.advice[before:]

    def add(self, *tasks):
        self.planner.add(tasks)


@pytest.fixture
def life(tmp_path):
    return Life(tmp_path)


kinds = lambda said: [a.kind for a in said]


# --- What an app is ---

@pytest.mark.parametrize("key, kind", [
    ("linkedin.com", "social"), ("in.linkedin.com", "social"), ("cs2.exe", "games"), ("spotify.exe", "music"), ("whatsapp.exe", "chat"),
    ("netflix.com", "movies"), ("youtube.com", "movies"), ("code.exe", "work"), ("github.com", "study"), ("ms-teams.exe", "work"),
    ("explorer.exe", "neutral"), ("safeexambrowser.exe", "neutral"), ("mystery.exe", None), ("private window", None)])
def test_sensible_defaults(key, kind):
    assert type_of(key, {}, {}) == kind


def test_my_earlier_choices_stay():
    groups = {"notes.exe": "practice", "blog.org": "study", "odd.exe": "distraction", "spotify.exe": "distraction"}
    assert [type_of(key, {}, groups) for key in groups] == ["work", "study", "other", "music"]
    assert group_of("spotify.exe", groups) == "distraction"
    assert type_of("blog.org", {"blog.org": "games"}, groups) == "games"


def test_an_unknown_app_is_asked_about_once_after_5_minutes(life):
    life.use("mystery.exe", 4.9)
    assert not life.guard.should_ask("mystery.exe")
    life.use("mystery.exe", 0.5)
    assert life.guard.should_ask("mystery.exe") and not life.guard.should_ask("mystery.exe")
    life.use("cs2.exe", 6)
    assert not life.guard.should_ask("cs2.exe")
    life.restart()
    assert not life.guard.should_ask("mystery.exe")


# --- Limits ---

def test_social_has_a_heads_up_and_a_limit(life):
    said = life.use(INSTAGRAM, 50)
    assert kinds(said) == [NEAR, OVER]
    assert [round(a.seconds / 60) for a in said] == [30, 45] and said[0].most == 45 and said[1].what == "social"


def test_a_limit_counts_every_app_of_its_type_and_only_this_type(life):
    life.use("x.com", 20)
    life.use("code.exe", 60)
    life.use("netflix.com", 200)
    assert life.advice == []  # movies have no limit
    assert kinds(life.use(INSTAGRAM, 11)) == [NEAR]


def test_the_limit_comes_again_after_10_minutes_until_i_say_not_today(life):
    life.use(INSTAGRAM, 46)
    assert kinds(life.use(INSTAGRAM, 21)) == [OVER, OVER]
    life.guard.not_today("social")
    assert life.use(INSTAGRAM, 60) == []


def test_never_two_reminders_within_10_minutes(life):
    life.store.set("guard", {"limits": {"social": {"near": 1, "most": 2}}})
    life.add(session("DSA", minutes=60, start=t(SAT, "15:10")))
    seen = []
    for _ in range(60):
        seen += [life.now] * len(life.use(INSTAGRAM, 1))
    assert len(seen) == 6 and all(b - a >= 595 for a, b in zip(seen, seen[1:]))


def test_one_app_can_have_its_own_limit(life):
    life.store.set("guard", {"apps": {"x.com": {"near": None, "most": 10}}})
    said = life.use("x.com", 12)
    assert [(a.kind, a.what, a.most) for a in said] == [(OVER, "x.com", 10)]


def test_i_can_change_or_remove_a_limit(life):
    life.store.set("guard", {"limits": {"social": {"near": None, "most": None}, "movies": {"near": None, "most": 20}}})
    assert life.use(INSTAGRAM, 90) == []
    assert kinds(life.use("netflix.com", 21)) == [OVER]


def test_the_limit_says_which_task_is_waiting(life):
    life.add(deadline("CompArc", due=t(SUN, "20:00"), minutes=60))
    assert life.use("cs2.exe", 46)[0].title == "CompArc"


def test_a_new_day_starts_when_my_night_ends(tmp_path):
    life = Life(tmp_path, "23:30")
    life.store.set("settings", {"weekday": ["17:00", "23:00"], "weekend": ["10:00", "01:00"], "gap": 10})
    assert kinds(life.use("cs2.exe", 46)) == [NEAR]         # past midnight, and still Saturday
    assert kinds(life.use("cs2.exe", 50)) == [OVER] * 3     # 0:30, 0:40 and 0:50. From 1:00 on it is another day
    assert life.guard.look()["rows"][3]["used"] < 40 * 60


def test_at_midnight_the_count_starts_again(tmp_path):
    life = Life(tmp_path, "23:20")
    said = life.use(INSTAGRAM, 80)
    assert kinds(said) == [NEAR, NEAR]
    assert said[1].seconds == pytest.approx(30 * 60, abs=10)


def test_a_restart_does_not_give_me_a_new_day(life):
    life.use(INSTAGRAM, 31)
    life.restart()
    assert life.use(INSTAGRAM, 10) == []
    assert kinds(life.use(INSTAGRAM, 5)) == [OVER]


# --- What counts ---

def test_music_in_the_background_never_counts(life):
    life.store.set("guard", {"limits": {"music": {"near": None, "most": 5}}})
    assert life.use("code.exe", 60) == []  # the player isn't in front, so ADA doesn't even see it
    assert life.guard.look()["rows"][2]["used"] == 0


def test_a_film_counts_without_input_and_an_empty_chair_does_not(life):
    life.store.set("guard", {"limits": {"movies": {"near": None, "most": 60}}})
    life.use("netflix.com", 30, idle=AWAY_SECONDS + 1, playing=False)
    assert life.guard.used(life.now).get("movies", 0) == 0
    assert kinds(life.use("netflix.com", 61, idle=AWAY_SECONDS + 1, playing=True)) == [OVER]


def test_sleep_does_not_count(life):
    life.use(INSTAGRAM, 20)
    life.now += 5 * 3600
    assert life.use(INSTAGRAM, 9) == [] and life.guard.used(life.now)["social"] == pytest.approx(29 * 60, abs=20)
    assert kinds(life.use(INSTAGRAM, 2)) == [NEAR]


# --- Is there time to spare? ---

def spare(life):
    found = life.planner.spare()
    return found and (found[0].title, found[1])


def test_a_day_without_tasks_is_mine(life):
    assert spare(life) is None and life.use("netflix.com", 120) == []


def test_a_wake_up_time_needs_no_free_hours(life):
    life.add(Task("Call Rohan", MOMENT, SAT, start=t(SAT, "18:00"), id="Call"))
    assert spare(life) is None


def test_today_ends_with_my_free_hours(life):
    life.add(session("DSA", minutes=120))
    assert spare(life) == ("DSA", t(SAT, "21:00"))


def test_two_overlapping_deadlines_add_up(life):
    life.add(deadline("CompArc", due=t(SAT, "20:00"), minutes=120), deadline("Essay", due=t(SAT, "21:00"), minutes=120))
    assert spare(life) == ("CompArc", t(SAT, "17:00"))  # 4 hours before 21:00, and the first one goes first
    life.add(deadline("Quick", due=t(SAT, "16:00"), minutes=30))
    assert spare(life) == ("Quick", t(SAT, "15:30"))


def test_a_class_in_between_takes_its_time(life):
    life.add(deadline("Essay", due=t(SAT, "20:00"), minutes=120), session("Class", minutes=60, start=t(SAT, "18:00")))
    # 19:10 to 20:00 is left after the class, and 70 minutes have to fit before 17:50
    assert spare(life) == ("Essay", t(SAT, "16:40"))


def test_a_deadline_uses_the_free_hours_of_all_days_before_it(life):
    life.add(deadline("Project", due=t(SUN, "12:00"), minutes=180))
    assert spare(life) == ("Project", t(SAT, "22:00"))


def test_more_work_than_time_means_now(life):
    life.add(deadline("Essay", due=t(SAT, "16:00"), minutes=300))
    assert spare(life) == ("Essay", life.now)


def test_what_i_did_already_does_not_count_again(life):
    life.add(session("DSA", minutes=120, start=t(SAT, "15:00")))
    life.now = t(SAT, "16:00")
    assert spare(life) == ("DSA", t(SAT, "16:00"))
    life.tracker.share = 0.5
    assert spare(life) == ("DSA", t(SAT, "16:00")) and life.planner.spare()[1] == life.now
    life.tracker.share = 1
    life.now = t(SAT, "16:30")
    assert spare(life) == ("DSA", t(SAT, "16:30"))


def test_work_goes_into_the_last_free_stretches():
    free = [(0, 100), (200, 300), (400, 500)]
    assert latest(500, 150, free) == 250 and latest(450, 50, free) == 400 and latest(500, 300, free) == 0
    assert latest(500, 301, free) is None


# --- The task check ---

def test_enough_spare_time_is_silent(life):
    life.add(session("DSA", minutes=60))
    assert life.use("netflix.com", 180) == []


def test_with_little_spare_time_ada_says_once_when_to_stop(life):
    life.now = t(SAT, "21:20")
    life.add(session("DSA", minutes=60))
    assert life.use("netflix.com", 10) == []
    said = life.use("netflix.com", 25)
    assert [(a.kind, a.title, a.at) for a in said] == [(STOP, "DSA", t(SAT, "22:00"))]
    assert kinds(life.use("netflix.com", 8)) == [SPARE]  # and then it is time


def test_now_is_now_although_time_goes_on_while_ada_thinks(life):
    life.add(session("DSA", minutes=60, start=t(SAT, "15:00")))

    def clock():
        life.now += 0.001
        return life.now
    life.planner.clock = clock
    assert kinds(life.use("netflix.com", 2)) == [SPARE]


def test_work_and_chat_are_never_checked(life):
    life.now = t(SAT, "22:10")
    life.add(session("DSA", minutes=45))
    for key in ("code.exe", "whatsapp.exe", "spotify.exe", "explorer.exe", "mystery.exe"):
        assert life.use(key, 3) == []


def test_a_short_look_is_fine(life):
    life.add(session("DSA", minutes=60, start=t(SAT, "15:00")))
    assert life.use("netflix.com", 0.9) == [] and life.use("code.exe", 5) == [] and life.use("netflix.com", 0.9) == []
    assert kinds(life.use("netflix.com", 1)) == [SPARE]


def test_15_more_minutes(life):
    life.add(session("DSA", minutes=60, start=t(SAT, "15:00")))
    assert kinds(life.use("netflix.com", 2)) == [SPARE]
    life.guard.wait()
    assert life.use("netflix.com", 14.5) == []
    assert kinds(life.use("netflix.com", 2)) == [SPARE]


def test_not_today_ends_the_reminders_for_this_task_only(life):
    life.add(session("DSA", minutes=60, start=t(SAT, "15:00")), session("OS", minutes=60, start=t(SAT, "16:10")))
    life.guard.not_today(life.use("netflix.com", 2)[0].task)
    assert life.use("netflix.com", 40) == []


def test_moving_the_task_shows_first_what_changes(life):
    life.add(session("DSA", minutes=60, start=t(SAT, "15:00")))
    before, advice = life.plan, life.use("netflix.com", 2)[0]
    assert advice.moves == (["moved", {"task": "DSA", "time": "tomorrow 10 AM"}],) and life.plan == before
    life.planner.postpone(advice.task)
    assert [b.start for b in life.plan.of("DSA")] == [t(SUN, "10:00")]
    assert life.planner.message()["text"] == "DSA moved to tomorrow 10 AM."
    assert life.use("netflix.com", 60) == []
    life.planner.undo(life.planner.message()["undo"])
    assert [b.start for b in life.plan.of("DSA")] == [t(SAT, "15:00")]


def test_what_is_due_today_or_repeats_cannot_move(life):
    life.add(deadline("Essay", due=t(SAT, "17:00"), minutes=120), replace(session("Gym", minutes=30), repeat="daily"))
    advice = life.use("netflix.com", 2)[0]
    assert advice.title == "Essay" and advice.moves is None
    gym = next(task.id for task in life.plan.tasks.values() if task.title == "Gym")
    assert life.planner.postponed(gym) is None
    with pytest.raises(Refused):
        life.planner.postpone("Essay")


def test_start_now_puts_the_task_here_and_the_others_make_room(life):
    life.add(session("OS", minutes=60), session("DSA", minutes=60))
    life.planner.start_now("DSA")
    assert [b.start for b in life.plan.of("DSA")] == [life.now]
    assert life.plan.of("OS")[0].start >= life.now + 70 * 60
    life.at(SAT, "15:01")
    assert life.cards == []  # no reminder for what I just began


def test_start_now_leaves_a_time_that_i_chose(life):
    life.add(session("Class", minutes=60, start=t(SAT, "18:00")))
    life.planner.start_now("Class")
    assert [b.start for b in life.plan.of("Class")] == [t(SAT, "18:00")]


def test_sleep_until_a_deadline_is_close(life):
    life.add(deadline("Essay", due=t(SAT, "20:00"), minutes=60))
    assert life.use("netflix.com", 5) == []
    life.now = t(SAT, "19:10")
    assert kinds(life.use("netflix.com", 2)) == [SPARE]


# --- How strong ---

def test_gentle_is_silent_and_firm_speaks(life):
    life.store.set("guard", {"strength": {"social": "gentle"}})
    assert [a.aloud for a in life.use(INSTAGRAM, 31)] == [False]
    assert [a.aloud for a in life.use("cs2.exe", 46)] == [True]


def test_nothing_is_covered_until_i_choose_strict(life):
    life.use(INSTAGRAM, 200)
    assert life.guard.cover is None


@pytest.fixture
def strict(life):
    life.store.set("guard", {"strength": {"games": "strict"}, "limits": {"games": {"near": None, "most": 60}}})
    life.use(GAME, 61)
    return life


def test_strict_covers_the_app_after_the_limit(strict):
    assert strict.guard.cover[:5] == (GAME, "games", 60, 2, 0)
    assert strict.advice == []  # the cover says it
    strict.use("code.exe", 0.1)
    assert strict.guard.cover is None


def test_5_more_minutes_twice_a_day(strict):
    for left in (2, 1):
        assert strict.guard.cover.left == left
        strict.guard.more("games")
        assert strict.guard.cover is None
        assert strict.use(GAME, 4.9) == [] and strict.guard.cover is None
        strict.use(GAME, 0.2)
    assert strict.guard.cover.left == 0
    strict.guard.more("games")
    strict.use(GAME, 0.1)
    assert strict.guard.cover
    strict.restart()
    strict.use(GAME, 0.1)
    assert strict.guard.cover.left == 0


def test_the_emergency_unlock_takes_30_seconds_and_lasts_all_day(strict):
    strict.guard.unlock("games")
    strict.use(GAME, 0.4)
    assert strict.guard.cover.unlock_at
    strict.guard.unlock("games")  # pressing again doesn't start it again
    strict.use(GAME, 0.2)
    assert strict.guard.cover is None
    assert strict.use(GAME, 60) == [] and strict.guard.cover is None


def test_a_call_is_never_covered(strict):
    strict.call = True
    strict.use(GAME, 1)
    assert strict.guard.cover is None


@pytest.mark.parametrize("key", ["mystery.exe", "private window", "explorer.exe", "safeexambrowser.exe", "ms-teams.exe", "code.exe", ""])
def test_unknown_apps_exams_and_windows_itself_are_never_covered(life, key):
    life.store.set("guard", {"strength": {kind: "strict" for kind in module.GUARDED},
                             "limits": {kind: {"near": 1, "most": 1} for kind in module.GUARDED}, "apps": {key: {"near": 1, "most": 1}}})
    assert life.use(key, 10) == [] and life.guard.cover is None


# --- The page ---

def test_the_page_shows_limits_and_spare_time(life):
    life.add(session("DSA", minutes=120))
    life.store.set("guard", {"apps": {"x.com": {"near": 5, "most": 10}}})
    life.use("x.com", 3)
    look = life.guard.look()
    assert [row["what"] for row in look["rows"]] == [*module.GUARDED, "x.com"]
    social, own = look["rows"][0], look["rows"][-1]
    assert (social["near"], social["most"], social["strength"], own["app"], own["most"]) == (30, 45, "firm", True, 10)
    assert own["used"] == social["used"] == pytest.approx(180, abs=6)
    assert look["spare"] == {"title": "DSA", "stop": t(SAT, "21:00"), "seconds": t(SAT, "21:00") - life.now}


def test_every_type_has_a_group():
    assert set(module.GUARDED) < set(TYPES) and set(module.CHECKED) < set(module.GUARDED)


# --- For the robot ---

def test_it_presses_only_when_fun_meets_a_limit_or_a_task(life):
    life.use(GAME, 40)
    assert not life.guard.presses  # nothing is waiting, and the limit is far
    life.use(GAME, 6)
    assert life.guard.presses      # 45 of 60 minutes
    life.use("code.exe", 0.1)
    assert not life.guard.presses
    life.use(GAME, 0.1)
    assert life.guard.presses
    life.guard.not_today("games")
    life.use(GAME, 0.1)
    assert not life.guard.presses  # I heard it


def test_it_presses_when_a_task_has_to_start_soon(life):
    life.add(deadline("Lab", due=life.now + 80 * 60, minutes=60))
    life.use("vlc.exe", 0.1, playing=True)
    assert life.guard.presses      # 20 minutes to spare
    life.guard.wait()
    life.use("vlc.exe", 0.1, playing=True)
    assert not life.guard.presses  # "15 more minutes"
    life.use("vlc.exe", 16, playing=True)
    assert life.guard.presses
    life.guard.not_today("Lab")
    life.use("vlc.exe", 0.1, playing=True)
    assert not life.guard.presses
