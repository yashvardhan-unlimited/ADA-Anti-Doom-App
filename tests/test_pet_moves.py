import random

import pytest

from backend import pet
from backend.pet import HOLDS, Act, react
from backend.pet_art import (
    BODIES, EXTRAS, EYES, GLOWS, GRID, HATS, HIGH, LEFT, MASKS, PATTERNS, SKINS, TOP, WIDE, Design, Figure, draw, headroom, tones)
from backend.pet_moves import BLINK_SECONDS, LEVELS, MOVES, POSES, REST, STUDY, Motion, Mouse, aim, glide, hop, lid_at, steady

FRAME = 1 / 15


def run(motion, seconds, act=pet.IDLE, start=100.0, **more):
    """[(now, figure, up, aside)] at 15 pictures per second."""
    seen, act = [], act if isinstance(act, Act) else Act(act, holds=HOLDS.get(act, ""))
    for n in range(round(seconds / FRAME)):
        now = start + n * FRAME
        motion.plan(now, act, **more)
        seen.append((now, motion.figure(now), motion.up, motion.at["aside"]))
    return seen


# --- Its pictures ---

def dots(image):
    return [image.getpixel((x, y)) for x in range(image.width) for y in range(image.height)]


def test_every_cell_of_the_battery_is_one_square():
    empty = dots(draw(Design(), 0, Figure(), 2))
    lit = [sum(a != b for a, b in zip(empty, dots(draw(Design(), n, Figure(), 2)))) for n in range(pet.CELLS + 1)]
    assert lit == [4 * n for n in range(pet.CELLS + 1)]  # 2 x 2 dots


@pytest.mark.parametrize("part", ["look", "head"])
def test_eyes_and_head_move_by_less_than_a_square(part):
    assert len({draw(Design(), 9, Figure(**{part: (n / 4, 0)}), 4).tobytes() for n in range(5)}) == 5


def test_every_choice_looks_different():
    # A pattern needs a second colour to show, and so do ears and limbs
    designs = ([Design(body=b) for b in BODIES] + [Design(trim=t) for t in BODIES] + [Design(pattern=p) for p in PATTERNS if p != "plain"]
               + [Design(glow=g) for g in GLOWS if g != "emerald"] + [Design(eyes=e) for e in EYES if e != "square"]
               + [Design(hat=h) for h in HATS if h != "arrow"] + [Design(extra=x) for x in EXTRAS if x != "none"] + [Design(mask=m) for m in MASKS if m != "none"])
    assert len({draw(d, 9, Figure(), 2).tobytes() for d in designs}) == len(designs)
    assert len({draw(d, 9, Figure(), 2).tobytes() for d in SKINS.values()}) == len(SKINS) == 16


@pytest.mark.parametrize("k", [2, 3.5, 5 + 1 / 24, 12.5])
def test_it_can_have_any_size(k):
    for name, figure in (("Classic", Figure(prop="book", neck=2)), ("Claws", Figure(tilt=0.1, legs="walk", arms=(1, 2))), ("Thunder", Figure(head=(1, 0), fx="notes"))):
        image = draw(SKINS[name], 9, steady(figure, k), k)
        left, top, right, bottom = image.getbbox()
        assert image.size == (round(WIDE * k), round(HIGH * k)) and right - left > 14 * k and bottom > 30 * k


def test_my_own_colour_gets_a_light_and_a_dark_side():
    light, middle, dark = tones("#406080")
    assert middle == "#406080" and light == "#a0b0c0" and dark == "#203040"
    assert dots(draw(Design(body="#406080"), 9, Figure(), 2)).count((0x40, 0x60, 0x80, 255)) > 80


def test_around_it_nothing_is_drawn():
    image = draw(Design(), 9, Figure(), 2)
    assert image.size == (WIDE * 2, HIGH * 2) and all(image.getpixel(at)[3] == 0 for at in ((0, 0), (WIDE * 2 - 1, 0), (0, HIGH * 2 - 1)))


@pytest.mark.parametrize("hat", HATS)
def test_my_task_never_covers_the_hat(hat):
    top = draw(Design(hat=hat), 9, Figure(), 2).getbbox()[1]
    assert top / 2 >= TOP + 2.5 + 2 - HATS[hat]


@pytest.mark.parametrize("name", SKINS)
def test_my_task_never_covers_a_hero(name):
    top = draw(SKINS[name], 9, Figure(), 2).getbbox()[1]
    assert top / 2 >= TOP + 2.5 + 2 - headroom(SKINS[name])


@pytest.mark.parametrize("mask", MASKS)
def test_a_hero_looks_around_blinks_and_speaks(mask):
    def face(**now):
        return draw(Design(hat="none", mask=mask), 9, Figure(**now), 4).tobytes()
    still = face()
    for now in ({"look": (1, 0)}, {"lid": 0.6}, {"eyes": "shut"}, {"eyes": "happy"}, {"eyes": "dizzy"}, {"mouth": "talk", "step": 1}, {"mouth": "open"}):
        assert face(**now) != still, now
    assert face(mouth="talk", step=0) != face(mouth="talk", step=1)


@pytest.mark.parametrize("name", MOVES)
@pytest.mark.parametrize("design", [Design(hat="bunny"), Design(hat="headphones"), SKINS["Trickster"], SKINS["Claws"], SKINS["Thunder"], SKINS["Mercenary"]])
def test_no_move_leaves_the_picture(name, design):
    motion = Motion()
    motion.play(name, 100.0)
    for _, figure, _, _ in run(motion, MOVES[name][0], aim=(1, -1), level="calm")[::3]:
        left, top, right, _ = draw(design, 9, figure, 2).getbbox()
        assert left > 0 and top > 0 and right < WIDE * 2


# --- How it moves ---

def test_a_part_glides_there_without_a_jump():
    at, steps = 0.0, []
    for _ in range(12):
        before, at = at, glide(at, 1.0, FRAME, 9)
        steps.append(at - before)
    assert max(steps) < 0.5 and steps == sorted(steps, reverse=True) and at > 0.98


def test_the_eyes_follow_the_mouse_and_stay_in_the_head():
    assert aim((500, 500), (500, 500), 96) == (0, 0)
    near, far = aim((520, 500), (500, 500), 96), aim((-9000, 9000), (500, 500), 96)
    assert 0 < near[0] < 0.25 and near[1] == 0 and far == pytest.approx((-1, 1), abs=0.01)


def test_the_head_turns_with_the_eyes():
    seen = run(Motion(), 1.5, aim=(1, -1))
    last = seen[-1][1]
    assert last.look[0] > 0.95 and last.head[0] > 1 and last.head[1] < -0.3 and last.tilt > 0.03


def test_a_blink_closes_and_opens():
    assert lid_at(-1) == lid_at(BLINK_SECONDS) == 0 and lid_at(BLINK_SECONDS / 2) == 1
    assert max(f.lid for _, f, _, _ in run(Motion(), 4)) > 0.6


def test_it_jumps_up_and_lands():
    assert hop(0) == 0 and hop(0.25) > 0.15 and hop(0.5) == pytest.approx(0, abs=1e-9)
    assert max(up for _, _, up, _ in run(Motion(), 1, pet.HAPPY)) > 0.15


@pytest.mark.parametrize("name", MOVES)
def test_every_move_moves_smoothly_and_ends_at_rest(name):
    motion = Motion()
    run(motion, 1, level="calm")
    motion.play(name, 101.0)
    seen = run(motion, MOVES[name][0] + 1.5, start=101.0, level="calm")
    poses = [steady(f, 5) for _, f, _, _ in seen]
    assert len(set(poses)) > 5
    assert motion.move is None and abs(motion.at["head_x"]) < 0.1 and abs(motion.at["aside"]) < 0.05 and motion.at["down"] > 1.9
    for (_, a, _, was), (_, b, _, now) in zip(seen, seen[1:]):
        assert abs(b.head[0] - a.head[0]) < 2.2 and abs(b.neck - a.neck) < 1.8 and abs(now - was) < 0.08


def test_a_stroll_goes_out_and_comes_back_on_its_feet():
    motion = Motion()
    motion.play("stroll", 100.0, side=-1)
    seen = run(motion, 8, level="calm")
    assert min(aside for *_, aside in seen) == pytest.approx(-1.6) and abs(seen[-1][3]) < 0.01
    assert all(f.legs == "walk" for (_, _, _, a), (_, f, _, b) in zip(seen, seen[1:]) if abs(a - b) > 0.03)


@pytest.mark.parametrize("level, few, many", [("calm", 0, 0), ("normal", 2, 12), ("playful", 8, 30)])
def test_how_lively_it_is_is_my_choice(level, few, many):
    motion, played = Motion(random.Random(4)), []
    play = motion.play
    motion.play = lambda name, *more: (played.append(name), play(name, *more))
    run(motion, 120, level=level)
    assert few <= len(played) <= many and set(played) <= set((LEVELS[level] or [()])[0])


def test_it_only_reads_while_i_study():
    motion, played = Motion(random.Random(4)), set()
    for now in range(100, 300):
        motion.plan(now, Act(pet.IDLE), level="playful", studying=True)
        played.add(motion.move)
    assert played - {None} == set(STUDY[0]) == {"read"}


def test_it_makes_no_moves_of_its_own_while_its_panel_is_open_or_i_watch_shorts():
    for more in ({"still": True}, {"act": pet.SHORTS}, {"act": pet.READING}):
        motion = Motion(random.Random(4))
        run(motion, 60, level="playful", **more)
        assert motion.move is None


def test_when_nothing_happens_it_needs_few_pictures():
    motion = Motion(random.Random(4))
    run(motion, 1, level="calm")
    assert not motion.plan(101.1, Act(pet.IDLE), level="calm")
    motion.figure(101.1)
    motion.blink = 999
    run(motion, 1, start=101.1, level="calm")
    assert len({steady(f, 5) for _, f, _, _ in run(motion, 5, start=102.1, level="calm")}) == 1
    assert motion.plan(107.2, Act(pet.IDLE), aim=(1, 0), level="calm")  # the mouse moved


@pytest.mark.parametrize("act, more, word, value", [
    (pet.WORKING, {}, "prop", "laptop"), (pet.TALKING, {}, "mouth", "talk"), (pet.SLEEPING, {}, "eyes", "shut"), (pet.LOCKED, {}, "legs", "walk"),
    (pet.HAPPY, {}, "eyes", "happy"), (pet.SHORTS, {}, "mouth", "flat"), (pet.TYPING, {"taps": 4}, "prop", "keys"),
    (pet.IDLE, {"purring": True}, "fx", "hearts"), (pet.HELD, {"hold": 2.0}, "legs", "dangle"), (pet.TALKING, {"hold": 2.0}, "legs", "dangle"),
    (pet.TALKING, {"legs": "walk"}, "legs", "walk"), (pet.SHORTS, {"worry": 0.8}, "mouth", "sad"), (pet.FILM, {}, "prop", "popcorn"),
    (pet.GAME, {}, "prop", "pad"), (pet.LESSON, {}, "prop", "notebook"), (pet.READING, {}, "prop", "book"), (pet.PROUD, {}, "item", "thumb"),
    (pet.PROUD, {}, "full", True), (pet.DIZZY, {}, "eyes", "dizzy"), (react(done="high"), {}, "item", "flag"), (react(night=True), {}, "item", "lamp"),
    (react(risk=True, doing="film"), {}, "prop", "watch popcorn"), (react(typing=True, focused=True), {}, "glows", True)])
def test_what_each_state_looks_like(act, more, word, value):
    assert getattr(run(Motion(), 0.6, act, **more)[-1][1], word) == value


def test_a_new_state_ends_a_move():
    motion = Motion()
    motion.play("dance", 100.0)
    run(motion, 0.5)
    run(motion, 0.2, pet.TALKING, start=100.5)
    assert motion.move is None


# --- What my mouse and keyboard do to it ---

def test_stroking_its_head_makes_it_purr():
    mouse = Mouse()
    for n in range(20):
        mouse.see(n * 0.05, 0.3 if n % 4 < 2 else -0.3, -0.6)
    assert mouse.purrs(1.0) and not mouse.purrs(3.0)


@pytest.mark.parametrize("at", [lambda n: (0.1, -0.6), lambda n: (3 - n * 0.3, -0.6), lambda n: (0.3 if n % 4 < 2 else -0.3, -3)])
def test_resting_on_it_passing_over_it_or_moving_elsewhere_is_no_stroke(at):
    mouse = Mouse()
    for n in range(20):
        mouse.see(n * 0.05, *at(n))
        assert not mouse.purrs(n * 0.05)


def test_it_hunts_only_a_fast_pointer_near_it():
    def rushes(speed, far=0):
        mouse = Mouse()
        for n in range(4):
            mouse.see(n * 0.05, far + n * 0.05 * speed, -1)
        return mouse.rushes()
    assert rushes(25) and not rushes(4) and not rushes(25, far=9)


@pytest.mark.parametrize("figure", [Figure(), Figure(legs="stand", down=0), Figure(prop="book"), Figure(prop="laptop")])
def test_its_feet_never_show_at_the_top(figure):
    assert not draw(Design(hat="none"), 9, figure, 2).crop((0, 0, WIDE * 2, TOP * 2)).getbbox()  # the dark edge went around once


def test_the_grid_has_room_for_everything():
    assert WIDE == GRID + 2 * LEFT and set(REST) >= {"head_x", "head_y", "tilt", "neck"}


# --- What it does because of me ---

ACTS = [(does, way) for does, (_, ways) in POSES.items() for way in range(ways)]


class Same:
    """Always this variation."""

    def __init__(self, way):
        self.way = way

    def choice(self, options):
        return self.way if self.way in options else options[0]

    def uniform(self, low, _):
        return low


@pytest.mark.parametrize("does, way", ACTS)
def test_every_reaction_stays_in_the_picture_and_never_jumps(does, way):
    motion = Motion(Same(way))
    act = Act(does, ("cap", "glasses", "low", "phones"), HOLDS.get(does, ""))
    seen = run(motion, 1, level="calm") + run(motion, 6, act, start=101.0, aim=(1, -1), taps=5, worry=0.8, still=True) + run(motion, 1.5, start=107.0, level="calm")
    for (_, a, _, _), (_, b, _, _) in zip(seen, seen[1:]):
        assert abs(b.head[0] - a.head[0]) < 2.2 and abs(b.head[1] - a.head[1]) < 1.5 and abs(b.neck - a.neck) < 1.8 and abs(b.tilt - a.tilt) < 0.12
        if a.prop != b.prop:
            assert (not a.prop or a.drop > 6) and (not b.prop or b.drop > 4)  # one goes down before the next comes up
        for name, up in b.worn:
            assert up - dict(a.worn).get(name, 5) > -3
    for design in (Design(), SKINS["Trickster"], SKINS["Mercenary"]):
        for _, figure, _, _ in seen[::6]:
            left, top, right, _ = draw(design, 9, figure, 2).getbbox()
            assert left > 0 and top > 0 and right <= WIDE * 2


def test_the_variations_look_different_and_never_come_twice_in_a_row():
    for does, (_, ways) in POSES.items():
        looks = [tuple(steady(f, 5) for _, f, _, _ in run(Motion(Same(way)), 6, does, taps=4, worry=0.8, still=True)) for way in range(ways)]
        assert len(set(looks)) == ways, does
        motion, used = Motion(random.Random(2)), []
        for n in range(12):
            run(motion, 0.1, does, start=100.0 + n)
            used.append(motion.way)
            run(motion, 0.1, start=100.5 + n)
        assert ways == 1 or all(a != b for a, b in zip(used, used[1:])) and len(set(used)) == ways


def test_a_reaction_that_goes_on_changes_now_and_then():
    motion = Motion(random.Random(1))
    ways = []
    for n in range(100):
        motion.plan(100.0 + n, Act(pet.TYPING, holds="keys"), taps=3)
        ways += [motion.way] if ways[-1:] != [motion.way] else []
    assert 4 <= len(ways) <= 9


def taps_of(motion, seconds, taps, start, **more):
    steps = [f.step for _, f, _, _ in run(motion, seconds, pet.TYPING, start=start, taps=taps, **more)]
    return sum(a != b for a, b in zip(steps, steps[1:]))


def test_its_hands_follow_my_rhythm():
    motion = Motion()
    run(motion, 1, pet.TYPING, taps=2)
    slow, fast, pause = taps_of(motion, 3, 2, 101.0), taps_of(motion, 3, 6, 104.0), taps_of(motion, 2, 0, 107.0)
    assert 10 <= slow <= 14 and fast > 2 * slow and pause == 0
    assert taps_of(motion, 3, 6, 109.0, studying=True) < fast * 0.7


def test_everything_is_small_and_slow_while_i_study():
    def travel(act, **more):
        seen = [f for _, f, _, _ in run(Motion(Same(0)), 5, act, still=True, taps=5, **more)]
        return sum(abs(b.head[0] - a.head[0]) + abs(b.head[1] - a.head[1]) + 10 * abs(b.tilt - a.tilt) for a, b in zip(seen, seen[1:]))
    for act in (pet.TYPING, pet.MUSIC, pet.READING, pet.HAPPY, pet.DIZZY):
        assert travel(act, studying=True) < 0.6 * travel(act)


@pytest.mark.parametrize("does", POSES)
def test_still_means_that_nothing_moves_by_itself(does):
    motion = Motion(Same(0))
    act = Act(does, ("phones",), HOLDS.get(does, ""))
    run(motion, 2.5, act, level="calm", taps=7)
    motion.blink = 999
    pictures = {steady(f, 5) for _, f, _, _ in run(motion, 4, act, start=102.5, level="calm", taps=7)}
    assert len(pictures) <= (4 if does in (pet.SLEEPING, pet.WORKING, pet.TALKING, pet.LOCKED) else 2)  # 2: the end of its glide


def test_headphones_come_from_above_and_stay_on():
    motion = Motion()
    ups = [dict(f.worn)["phones"] for _, f, _, _ in run(motion, 1, react(music=True))]
    assert ups[0] > 2 and ups == sorted(ups, reverse=True) and ups[-1] < 0.1
    for signals in ({"typing": True}, {"line": "Hi"}, {"done": "task"}):
        assert dict(run(motion, 0.5, react(music=True, **signals), start=102.0)[0][1].worn)["phones"] < 0.1
    assert run(motion, 1.5, start=104.0)[-1][1].worn == ()


def test_accessories_are_layers_that_combine():
    plain, seen = dots(draw(Design(), 9, Figure(), 2)), set()
    for worn in ((), ("phones",), ("glasses",), ("cap",), ("low",), ("plug",), ("phones", "glasses"), ("phones", "glasses", "cap", "low")):
        seen.add(tuple(dots(draw(Design(), 9, Figure(worn=tuple((name, 0) for name in worn)), 2))))
    assert len(seen) == 8 and tuple(plain) in seen


def test_worry_shows_a_little_more_each_time():
    faces = [dots(draw(Design(), 9, Figure(worry=worry), 4)) for worry in (0, 0.25, 0.5, 0.75, 1)]
    changed = [sum(a != b for a, b in zip(faces[0], face)) for face in faces]
    assert changed == sorted(changed) and len(set(changed)) == 5


def test_a_low_battery_makes_it_tired():
    assert run(Motion(Same(0)), 1, react(power="low"), aim=(0, 0))[-1][1].lid >= 0.35


def test_the_nightcap_takes_the_place_of_the_hat():
    capped = headroom(Design(hat="none"), (("cap", 0),))
    assert capped >= 4 and draw(Design(hat="bunny"), 9, Figure(worn=(("cap", 0),)), 2) == draw(Design(hat="none"), 9, Figure(worn=(("cap", 0),)), 2)
