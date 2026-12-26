"""The only place that knows the Sarvam key. Each product has one small file next to this one."""
import contextlib
import functools
import os
import threading
from functools import lru_cache
from pathlib import Path

from .. import credentials

ENV_FILE = Path(__file__).parents[2] / ".env"


def clean_key(text):
    """Without the spaces and quotes that come along when a key is pasted."""
    return text.strip().strip("\"'").strip()


def read_key(env_file=ENV_FILE):
    """The key from Credential Manager, or else from the environment, or else from .env."""
    key = credentials.read() or os.environ.get("SARVAM_API_KEY", "")
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "SARVAM_API_KEY":
                key = value
    return clean_key(key)


class NoKey(Exception):
    """ADA has no Sarvam key, so nothing may be sent."""


def client():
    key = read_key()
    if not key:
        raise NoKey
    return _client_for(key)


@lru_cache(maxsize=1)  # a new key gets a new client
def _client_for(key):
    from sarvamai import SarvamAI  # slow to import, so only when it is needed
    return SarvamAI(api_subscription_key=key)


def options(seconds):
    return {"timeout_in_seconds": seconds, "max_retries": 0}


REFUSED = (401, 402, 403, 429)
last = {"trouble": ""}  # why Sarvam refuses my key, for the dashboard. Otherwise ADA would just be silent.


def time_limit(seconds):
    """Give up after this long in all. The SDK's own timeout starts again with every byte that arrives."""
    def limited(call):
        @functools.wraps(call)
        def answer(*args, **more):
            done, result, error = threading.Event(), [], []

            def work():
                try:
                    result.append(call(*args, **more))
                except Exception as why:
                    error.append(why)
                done.set()
            threading.Thread(target=work, daemon=True).start()
            if not done.wait(seconds):
                raise TimeoutError
            if error:
                if getattr(error[0], "status_code", None) in REFUSED:
                    last["trouble"] = refusal(error[0])
                raise error[0]
            last["trouble"] = ""
            return result[0]
        return answer
    return limited


_calls, _counting = 0, threading.Lock()


@contextlib.contextmanager
def busy():
    """Around a call that the robot shows as work. It ends with an error too, and when ADA gives up waiting."""
    global _calls
    with _counting:
        _calls += 1
    try:
        yield
    finally:
        with _counting:
            _calls -= 1


def working():
    """Is Sarvam 105B or Saaras thinking right now?"""
    return _calls > 0


def refusal(error):
    """What to tell me when a call failed."""
    status = getattr(error, "status_code", None)
    if status in (401, 403):
        return "Sarvam didn't accept your key. Check it in Settings."
    if status in (402, 429):
        return "Sarvam says no for now. Your credits may be used up."
    return "Sarvam couldn't help just now."


def describe(error):
    """What went wrong, for the log. Leaves out the request, which holds the key and my text."""
    status = getattr(error, "status_code", None)
    return type(error).__name__ + (f" {status}" if status else "")
