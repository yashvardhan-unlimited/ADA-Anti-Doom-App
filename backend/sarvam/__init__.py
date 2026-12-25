"""The only place that knows the Sarvam key. Each product has one small file next to this one."""
import os
from functools import lru_cache
from pathlib import Path

ENV_FILE = Path(__file__).parents[2] / ".env"


def read_key(env_file=ENV_FILE):
    """The key from the environment, or from .env. Spaces and quotes around it are ignored."""
    key = os.environ.get("SARVAM_API_KEY", "")
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "SARVAM_API_KEY":
                key = value
    return key.strip().strip("\"'").strip()


@lru_cache(maxsize=1)
def client():
    from sarvamai import SarvamAI  # slow to import, so only when it is needed
    return SarvamAI(api_subscription_key=read_key())


def options(seconds):
    return {"timeout_in_seconds": seconds, "max_retries": 0}


def describe(error):
    """What went wrong, for the log. Leaves out the request, which holds the key and my text."""
    status = getattr(error, "status_code", None)
    return type(error).__name__ + (f" {status}" if status else "")
