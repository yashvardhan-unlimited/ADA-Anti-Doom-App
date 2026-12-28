"""The only place that knows the Sarvam key. Each product has one small file next to this one."""
import contextlib
import functools
import os
import threading
import time
from functools import lru_cache
from pathlib import Path

from .. import credentials
from .meter import Meter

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


class LimitReached(NoKey):
    """Today's limit is used up. For the rest of ADA that is the same as having no key."""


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
DELETING = "Voice deletion"  # allowed at the limit too: I must always be able to take my voice back
EXTRAS = ("Voice cloning", DELETING)  # a key that can't do these is still a good key
last = {"trouble": "", "worked": 0.0}  # why Sarvam refuses my key, for the dashboard, and when it last answered
meter = Meter()  # ADA replaces it by one that remembers


def time_limit(seconds, product=""):
    """Give up after this long in all. The SDK's own timeout starts again with every byte that arrives.

    With a product, the call is counted, and not made if today's limit is reached."""
    def limited(call):
        @functools.wraps(call)
        def answer(*args, **more):
            if product and not meter.spend(product) and product != DELETING:
                raise LimitReached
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
                if product and isinstance(error[0], NoKey):
                    meter.refund(product)
                if getattr(error[0], "status_code", None) in REFUSED and product not in EXTRAS:
                    last["trouble"] = refusal(error[0])
                raise error[0]
            if product not in EXTRAS:
                last.update(trouble="", worked=time.time())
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


class Answer(list):
    """What a model answered, and by: which model it was."""

    def __init__(self, found, by):
        super().__init__(found)
        self.by = by


def who(found):
    return getattr(found, "by", "Sarvam 105B")


def refusal(error):
    """What to tell me when a call failed."""
    if isinstance(error, LimitReached):
        return "Today's limit for Sarvam calls is reached. You can change it in Settings."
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
