"""Dubbing the demo video costs money and sends my voice away, so it asks first. A pretend Sarvam: nothing is sent here."""
from types import SimpleNamespace as N

import pytest

from scripts import dub_video


class Dubbing:
    def __init__(self, states, exports):
        self.states, self.exports, self.calls = list(states), exports, []

    def create(self, **job):
        self.calls.append(("create", job))
        return N(data=N(job_id="dub_1", upload_url="https://storage.example/x"))

    def upload(self, url, file, **more):
        self.calls.append(("upload", url, file.name))

    def start(self, job_id, **more):
        self.calls.append(("start", job_id))

    def get_live_status(self, job_id, **more):
        state = self.states.pop(0)
        if isinstance(state, Exception):
            raise state
        return N(data=N(status=state, progress=50, current_step_label="Translating", error_message="no speech" if state == "failed" else None))

    def get_export_status(self, job_id, limit, **more):
        assert limit >= len(self.exports)
        return N(data=N(exports=self.exports))


def export(language, kind, status="completed"):
    return N(target_language=language, export_type=kind, status=status, download_url=f"https://files.example/{language}.{kind}" if status == "completed" else None)


@pytest.fixture
def video(tmp_path, monkeypatch):
    monkeypatch.setattr(dub_video.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dub_video, "download", lambda url, to: to.write_text(url))
    file = tmp_path / "ada-demo.mp4"
    file.write_bytes(b"x")
    return file


def run(monkeypatch, dubbing, *words, answer="y"):
    monkeypatch.setattr(dub_video.sarvam, "client", lambda: N(dubbing=dubbing))
    monkeypatch.setattr("builtins.input", lambda question: answer)
    return dub_video.main([str(word) for word in words])


def test_a_video_comes_back_in_two_languages_with_subtitles(video, monkeypatch):
    done = [export(language, kind) for language in ("hi-IN", "ta-IN") for kind in ("video", "srt")]
    dubbing = Dubbing(["queued", ConnectionError(), "completed"], done)  # one failed look doesn't lose a job that I paid for
    assert run(monkeypatch, dubbing, video, "hi", "ta") == 0
    assert [call[0] for call in dubbing.calls] == ["create", "upload", "start"]
    job = dubbing.calls[0][1]
    assert job["target_language_codes"] == ["hi-IN", "ta-IN"] and job["editor_flow"] is False  # True costs twice as much
    assert sorted(file.name for file in video.parent.iterdir()) == ["ada-demo.hi.mp4", "ada-demo.hi.srt", "ada-demo.mp4", "ada-demo.ta.mp4", "ada-demo.ta.srt"]


def test_nothing_is_sent_without_my_yes(video, monkeypatch, capsys):
    dubbing = Dubbing([], [])
    assert run(monkeypatch, dubbing, video, "hi", "ta", answer="") == 1 and dubbing.calls == []
    assert "₹80" in capsys.readouterr().out  # 40 a minute for each language


@pytest.mark.parametrize("words", [[], ["missing.mp4"], ["VIDEO", "fr"]])
def test_a_wrong_command_sends_nothing(video, monkeypatch, words):
    dubbing = Dubbing([], [])
    assert run(monkeypatch, dubbing, *[video if word == "VIDEO" else word for word in words]) == 2 and dubbing.calls == []


def test_it_says_what_went_wrong(video, monkeypatch, capsys):
    assert run(monkeypatch, Dubbing(["failed"], []), video) == 1
    assert "no speech" in capsys.readouterr().out
    assert run(monkeypatch, Dubbing(["partial_failure"], [export("hi-IN", "video"), export("hi-IN", "srt", "failed")]), video, "hi") == 1
    assert (video.parent / "ada-demo.hi.mp4").exists() and "dub_1" in capsys.readouterr().out
