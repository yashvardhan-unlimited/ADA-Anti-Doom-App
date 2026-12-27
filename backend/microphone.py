"""Records what I say after I press "Talk", into memory only. Windows' own waveIn functions, so nothing new to install."""
import array
import ctypes
import io
import wave
from ctypes import wintypes

RATE = 16000        # samples per second. Speech needs no more
SECONDS = 20        # then the microphone goes off by itself
QUIET = 100         # of 32767. A microphone that is off gives less than this
ANY_MICROPHONE = 0xFFFFFFFF


class Format(ctypes.Structure):
    _fields_ = [("tag", wintypes.WORD), ("channels", wintypes.WORD), ("rate", wintypes.DWORD), ("bytes_per_second", wintypes.DWORD),
                ("block", wintypes.WORD), ("bits", wintypes.WORD), ("extra", wintypes.WORD)]


class Header(ctypes.Structure):
    _fields_ = [("data", ctypes.c_void_p), ("length", wintypes.DWORD), ("recorded", wintypes.DWORD), ("user", ctypes.c_void_p),
                ("flags", wintypes.DWORD), ("loops", wintypes.DWORD), ("next", ctypes.c_void_p), ("reserved", ctypes.c_void_p)]


winmm = ctypes.WinDLL("winmm")
winmm.waveInOpen.argtypes = [ctypes.POINTER(ctypes.c_void_p), wintypes.UINT, ctypes.POINTER(Format), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
for _name in ("waveInPrepareHeader", "waveInAddBuffer", "waveInUnprepareHeader"):
    getattr(winmm, _name).argtypes = [ctypes.c_void_p, ctypes.POINTER(Header), wintypes.UINT]
for _name in ("waveInStart", "waveInReset", "waveInClose"):
    getattr(winmm, _name).argtypes = [ctypes.c_void_p]


class NoMicrophone(Exception):
    """There is none, or Windows doesn't let ADA use it."""


def _must(result):
    if result:
        raise NoMicrophone(result)


def record(stop, seconds=SECONDS, audio=winmm, rate=RATE):
    """What I said as a WAV file in memory, or b"" if there was only silence. Ends when `stop` is set, or after `seconds`."""
    sound = ctypes.create_string_buffer(rate * 2 * seconds)
    handle, size = ctypes.c_void_p(), ctypes.sizeof(Header)
    head = Header(data=ctypes.addressof(sound), length=len(sound))
    _must(audio.waveInOpen(ctypes.byref(handle), ANY_MICROPHONE, Format(1, 1, rate, rate * 2, 2, 16, 0), None, None, 0))
    try:
        _must(audio.waveInPrepareHeader(handle, head, size))
        try:
            _must(audio.waveInAddBuffer(handle, head, size))
            _must(audio.waveInStart(handle))
            stop.wait(seconds)
        finally:
            audio.waveInReset(handle)  # the microphone stops, and Windows gives the buffer back
            audio.waveInUnprepareHeader(handle, head, size)
    finally:
        audio.waveInClose(handle)
    samples = array.array("h", sound.raw[:head.recorded // 2 * 2])
    if not samples or max(max(samples), -min(samples)) < QUIET:
        return b""
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", None))
        out.writeframes(samples.tobytes())
    return file.getvalue()
