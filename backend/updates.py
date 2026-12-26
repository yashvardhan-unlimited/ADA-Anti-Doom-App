"""Is there a newer ADA? Asked only when I press the button. GitHub learns nothing but that somebody asked."""
import json
import re
import urllib.request
from urllib.error import HTTPError

from . import __version__

HOME = "https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App"
LATEST = "https://api.github.com/repos/yashvardhan-unlimited/ADA-Anti-Doom-App/releases/latest"


def numbers(version):
    return tuple(int(n) for n in re.findall(r"\d+", version)[:3])


def newest():
    """The version of the latest release, or "" if there is none yet."""
    request = urllib.request.Request(LATEST, headers={"User-Agent": "ADA", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=8) as reply:
            return str(json.load(reply)["tag_name"])[:20]
    except HTTPError as error:
        if error.code == 404:
            return ""
        raise


def look():
    """{text, link}: what to tell me."""
    try:
        found = newest()
    except (OSError, ValueError, KeyError, TypeError):
        return {"text": "ADA couldn't ask GitHub. Check your internet and try again.", "link": ""}
    if not found:
        return {"text": "No release is published yet.", "link": ""}
    if numbers(found) > numbers(__version__):
        return {"text": f"ADA {found.lstrip('v')} is here.", "link": HOME + "/releases/latest"}
    return {"text": "You have the newest version.", "link": ""}
