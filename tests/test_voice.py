from backend.voice import Voice, line, nudge_line


def test_line_uses_my_name_and_task():
    assert line({"name": "Yash", "language": "english"}, "Micrograd") == ("Yash, ADA here. Micrograd is waiting.", "en-IN")


def test_line_without_name_or_task_still_makes_sense():
    assert line({"name": "", "language": "english"}, "")[0] == "ADA here. The feed is locked."


def test_hinglish_line_uses_hindi():
    text, code = line({"name": "Yash", "language": "hinglish"}, "Micrograd")
    assert code == "hi-IN" and "Yash" in text and "Micrograd" in text


def test_nudge_says_what_i_paused_and_where():
    yash = {"name": "Yash", "language": "english"}
    assert nudge_line(yash, "Micrograd", "12:40")[0] == "Yash, you paused Micrograd at 12:40. Continue?"
    assert nudge_line(yash, "", "")[0] == "Yash, you paused your study video. Continue?"
    assert nudge_line({**yash, "name": ""}, "Micrograd", "")[0] == "You paused Micrograd. Continue?"
    text, code = nudge_line({"name": "Yash", "language": "hinglish"}, "Micrograd", "12:40")
    assert code == "hi-IN" and "Micrograd" in text and "12:40" in text


def voice(folder, make):
    played = []
    return Voice(folder, make=make, play=played.append, run=lambda job, *a: job(*a)), played


def test_same_line_is_made_once_and_played_each_time(tmp_path):
    made = []
    v, played = voice(tmp_path, lambda text, code: made.append(text) or b"RIFF")
    v.say("Hi", "en-IN")
    v.say("Hi", "en-IN")
    assert made == ["Hi"] and len(played) == 2 and played[0].read_bytes() == b"RIFF"


def test_preparing_makes_no_sound(tmp_path):
    v, played = voice(tmp_path, lambda text, code: b"RIFF")
    v.prepare("Hi", "en-IN")
    assert played == [] and len(list(tmp_path.glob("*.wav"))) == 1


def test_failure_is_silent_and_leaves_no_file(tmp_path):
    def fail(text, code):
        raise TimeoutError
    v, played = voice(tmp_path, fail)
    v.say("Hi", "en-IN")
    assert played == [] and list(tmp_path.iterdir()) == []
