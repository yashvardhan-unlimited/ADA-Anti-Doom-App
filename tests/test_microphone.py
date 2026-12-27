"""The microphone, with a pretend Windows. No test turns the real one on."""
import array
import ctypes
import io
import threading
import wave

import pytest

from backend import microphone


class Windows:
    """Fills the buffer with `samples` when the recording ends, as waveInReset does."""
    def __init__(self, samples=(), fail=""):
        self.samples, self.fail, self.calls, self.head = array.array("h", samples), fail, [], None

    def __getattr__(self, name):
        def call(*args):
            self.calls.append(name)
            if name == "waveInAddBuffer":
                self.head = args[1]
            if name == "waveInReset" and self.head:
                data = self.samples.tobytes()
                ctypes.memmove(self.head.data, data, len(data))
                self.head.recorded = len(data)
            return 2 if name == self.fail else 0
        return call


def said():
    event = threading.Event()
    event.set()
    return event


def test_what_i_said_is_a_wav_in_memory():
    windows = Windows([0, 5000, -5000] * 100)
    with wave.open(io.BytesIO(microphone.record(said(), audio=windows))) as file:
        assert (file.getframerate(), file.getnchannels(), file.getsampwidth(), file.getnframes()) == (16000, 1, 2, 300)
    assert windows.calls[-3:] == ["waveInReset", "waveInUnprepareHeader", "waveInClose"]


@pytest.mark.parametrize("samples", [[], [0] * 500, [40, -40] * 500])
def test_silence_is_nothing(samples):
    assert microphone.record(said(), audio=Windows(samples)) == b""


def test_a_voice_can_have_more_detail():
    with wave.open(io.BytesIO(microphone.record(said(), audio=Windows([5000] * 48), rate=24000))) as file:
        assert file.getframerate() == 24000 and file.getnframes() == 48


def test_it_ends_by_itself():
    windows = Windows([9000] * 10)
    assert microphone.record(threading.Event(), seconds=1, audio=windows)
    assert windows.calls[-1] == "waveInClose"


@pytest.mark.parametrize("fail", ["waveInOpen", "waveInPrepareHeader", "waveInAddBuffer", "waveInStart"])
def test_without_a_microphone_nothing_stays_open(fail):
    windows = Windows(fail=fail)
    with pytest.raises(microphone.NoMicrophone):
        microphone.record(said(), audio=windows)
    assert ("waveInClose" in windows.calls) == (fail != "waveInOpen")


def test_the_structures_have_the_size_that_windows_expects():
    assert ctypes.sizeof(microphone.Header) == 48 and microphone.Format.extra.offset == 16
