import threading
import time
import winreg

import pytest

from backend import voice as voice_module
from backend.voice import Voice, change_line, line, mic_in_use, nudge_line, reminder_line


def test_line_uses_my_name_and_task():
    assert line({"name": "Yash", "language": "english"}, "Micrograd")[:2] == ("Yash, ADA here. Micrograd is waiting.", "en-IN")


def test_ada_speaks_with_the_name_of_my_robot():
    me = {"name": "Yash", "robot": "Bolt"}
    assert line({**me, "language": "english"}, "")[0] == "Yash, Bolt here. The feed is locked."
    assert "Bolt बोल रही हूँ" in line({**me, "language": "hinglish"}, "")[0]


def test_line_without_name_or_task_still_makes_sense():
    assert line({"name": "", "language": "english"}, "")[0] == "ADA here. The feed is locked."


def test_hinglish_line_uses_hindi():
    text, code, _ = line({"name": "Yash", "language": "hinglish"}, "Micrograd")
    assert code == "hi-IN" and "Yash" in text and "Micrograd" in text


def test_nudge_says_what_i_paused_and_where():
    yash = {"name": "Yash", "language": "english"}
    assert nudge_line(yash, "Micrograd", "12:40")[0] == "Yash, you paused Micrograd at 12:40. Continue?"
    assert nudge_line(yash, "", "")[0] == "Yash, you paused your study video. Continue?"
    assert nudge_line({**yash, "name": ""}, "Micrograd", "")[0] == "You paused Micrograd. Continue?"
    text, code, _ = nudge_line({"name": "Yash", "language": "hinglish"}, "Micrograd", "12:40")
    assert code == "hi-IN" and "Micrograd" in text and "12:40" in text


def voice(folder, make, in_call=False):
    played = []
    return Voice(folder, make=make, play=played.append, run=lambda job, *a: job(*a), in_call=lambda: in_call), played


def test_same_line_is_made_once_and_played_each_time(tmp_path):
    made = []
    v, played = voice(tmp_path, lambda text, code, speaker: made.append(text) or b"RIFF")
    v.say("Hi", "en-IN")
    v.say("Hi", "en-IN")
    assert made == ["Hi"] and len(played) == 2 and played[0].read_bytes() == b"RIFF"


def test_preparing_makes_no_sound(tmp_path):
    v, played = voice(tmp_path, lambda text, code, speaker: b"RIFF")
    v.prepare("Hi", "en-IN")
    assert played == [] and len(list(tmp_path.glob("*.wav"))) == 1


def test_failure_is_silent_and_leaves_no_file(tmp_path):
    def fail(text, code, speaker):
        raise TimeoutError
    v, played = voice(tmp_path, fail)
    v.say("Hi", "en-IN")
    assert played == [] and list(tmp_path.iterdir()) == []


def test_reminders_and_changes_in_both_languages():
    english, hinglish = {"name": "Yash", "language": "english"}, {"name": "Yash", "language": "hinglish"}
    assert reminder_line(english, "DSA")[:2] == ("Yash, it's time for DSA.", "en-IN")
    assert reminder_line(hinglish, "DSA")[:2] == ("Yash, DSA का time हो गया है।", "hi-IN")
    assert change_line(english, ("moved", "DSA", "8 PM"))[:2] == ("Yash, DSA moved to 8 PM.", "en-IN")
    assert change_line(hinglish, ("moved", "DSA", "tomorrow 8 PM"))[:2] == ("Yash, DSA अब कल 8 PM पर है।", "hi-IN")
    for kind in ("shortened", "dropped"):
        assert "DSA" in change_line(english, (kind, "DSA", ""))[0] and "DSA" in change_line(hinglish, (kind, "DSA", ""))[0]


def test_a_long_title_is_cut_between_words():
    title = "Micrograd " * 12
    assert reminder_line({"name": "", "language": "english"}, title)[0] == "it's time for " + ("Micrograd " * 6).strip() + "."


def test_ada_is_quiet_during_a_call(tmp_path):
    v, played = voice(tmp_path, lambda text, code, speaker: b"RIFF", in_call=True)
    v.say("Hi", "en-IN")
    assert played == []


def test_two_lines_are_never_spoken_at_once(tmp_path):
    speaking, most = [], []

    def play(path):
        speaking.append(path)
        most.append(len(speaking))
        time.sleep(0.05)
        speaking.remove(path)
    v = Voice(tmp_path, make=lambda text, code, speaker: b"RIFF", play=play, in_call=lambda: False)
    before = set(threading.enumerate())
    v.say("One", "en-IN")
    v.say("Two", "en-IN")
    for thread in set(threading.enumerate()) - before:
        thread.join()
    assert most == [1, 1]


def test_a_line_that_took_too_long_to_make_is_not_spoken(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(voice_module.time, "monotonic", lambda: clock[0])

    def slow(text, code, speaker):
        clock[0] += 16
        return b"RIFF"
    v, played = voice(tmp_path, slow)
    v.say("Hi", "en-IN")
    assert played == []
    v.say("Hi", "en-IN")  # it is ready now
    assert len(played) == 1


def test_a_call_that_ended_with_a_power_cut_does_not_silence_ada_for_good():
    root = r"Software\ADA automated test microphone"
    since_1601 = lambda moment: int((moment + 11644473600) * 10**7)

    def used(start, stop):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{root}\NonPackaged\C:#meet.exe") as key:
            winreg.SetValueEx(key, "LastUsedTimeStart", 0, winreg.REG_QWORD, start)
            winreg.SetValueEx(key, "LastUsedTimeStop", 0, winreg.REG_QWORD, stop)
        return mic_in_use(root)
    try:
        now = time.time()
        assert used(since_1601(now - 1), 0) is True
        assert used(since_1601(now - 1), since_1601(now)) is False
        assert used(since_1601(now - 400 * 86400), 0) is False  # before Windows started
    finally:
        for name in (rf"{root}\NonPackaged\C:#meet.exe", rf"{root}\NonPackaged", root):
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, name)


def test_the_line_is_known_only_while_it_really_plays(tmp_path):
    v, seen = voice(tmp_path, lambda text, code, speaker: seen.append(("made", v.playing)) or b"RIFF")
    v.play = lambda path: seen.append(("played", v.playing))
    v.prepare("Hi", "en-IN")
    v.say("Hi", "en-IN")
    assert seen == [("made", ""), ("played", "Hi")] and v.playing == ""


def test_the_line_is_cleared_after_an_error(tmp_path):
    v, _ = voice(tmp_path, lambda text, code, speaker: b"RIFF")

    def broken(path):
        raise RuntimeError("no speakers")
    v.play = broken
    with pytest.raises(RuntimeError):
        v.say("Hi", "en-IN")
    assert v.playing == ""


def test_a_line_that_is_not_spoken_is_never_shown(tmp_path):
    v, played = voice(tmp_path, lambda text, code, speaker: b"RIFF", in_call=True)
    v.play = lambda path: played.append(v.playing)
    v.say("Hi", "en-IN")
    assert played == [] and v.playing == ""


@pytest.mark.parametrize("app, call", [("C:#Program Files#obs-studio#bin#64bit#obs64.exe", False), ("C:#Zoom.exe", True)])
def test_recording_my_screen_is_no_call(app, call):
    """Or ADA would be silent, and her robot gone, in every video about her."""
    root = r"Software\ADA automated test recorder"
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{root}\NonPackaged\{app}") as key:
            winreg.SetValueEx(key, "LastUsedTimeStart", 0, winreg.REG_QWORD, int((time.time() - 1 + 11644473600) * 10**7))
            winreg.SetValueEx(key, "LastUsedTimeStop", 0, winreg.REG_QWORD, 0)
        assert mic_in_use(root) is call
    finally:
        for name in (rf"{root}\NonPackaged\{app}", rf"{root}\NonPackaged", root):
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, name)


# --- An answer in a talk ---

def talking(folder, make=lambda *a: b"RIFF", in_call=False, play=None):
    played = []

    def play_until(path, hushed):
        played.append((path.read_bytes(), v.playing))
        if play:
            play(hushed)
    v = Voice(folder / "audio", make=make, play=None, in_call=lambda: in_call, play_until=play_until)
    return v, played


def test_an_answer_is_spoken_and_not_kept(tmp_path):
    v, played = talking(tmp_path)
    v.tell("Hi", "en-IN")
    assert played == [(b"RIFF", "Hi")] and v.playing == "" and not list((tmp_path / "audio").iterdir())


def test_i_can_interrupt_an_answer(tmp_path):
    heard = threading.Event()
    v, played = talking(tmp_path, play=lambda hushed: heard.set() or hushed.wait(5))
    speaking = threading.Thread(target=v.tell, args=("A long story", "en-IN"))
    begin = time.monotonic()
    speaking.start()
    assert heard.wait(3)
    v.hush()
    speaking.join(3)
    assert not speaking.is_alive() and time.monotonic() - begin < 3


def test_an_answer_that_i_stopped_while_it_was_made_is_never_heard(tmp_path):
    v, played = talking(tmp_path, make=lambda *a: v.hush() or b"RIFF")
    v.tell("Hi", "en-IN")
    assert played == []


def test_no_answer_into_a_call_and_none_without_sarvam(tmp_path):
    v, played = talking(tmp_path, in_call=True)
    v.tell("Hi", "en-IN")

    def broken(*args):
        raise ConnectionError
    silent, too = talking(tmp_path, make=broken)
    silent.tell("Hi", "en-IN")
    assert played == too == [] and silent.trouble


def test_ada_listening_to_me_is_no_call(monkeypatch):
    root = r"Software\ADA-test-own"
    try:
        for name in (voice_module.OWN, r"C:#Zoom#zoom.exe"):
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{root}\{name}") as key:
                winreg.SetValueEx(key, "LastUsedTimeStart", 0, winreg.REG_QWORD, int((time.time() + 11644473600) * 10**7))
                winreg.SetValueEx(key, "LastUsedTimeStop", 0, winreg.REG_QWORD, 0)
            assert mic_in_use(root) == ("Zoom" in name)
    finally:
        for name in (voice_module.OWN, r"C:#Zoom#zoom.exe"):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, rf"{root}\{name}")
            except OSError:
                pass
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, root)
