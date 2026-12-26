"""Is there a newer ADA? ADA asks GitHub once a day, unless I turn that off, or when I press the button.

GitHub learns nothing but that somebody asked. Nothing is downloaded until I press a button, only from this
project's own releases, and it is opened only if it is exactly the file that GitHub describes. ADA never installs it herself.
"""
import hashlib
import json
import os
import re
import shutil
import time
import urllib.request
from urllib.error import HTTPError
from urllib.parse import urlsplit

from . import __version__, background

HOME = "https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App"
LATEST = "https://api.github.com/repos/yashvardhan-unlimited/ADA-Anti-Doom-App/releases/latest"
FILES = HOME + "/releases/download/"
INSTALLER = "ADA-Setup.exe"
MOST_BYTES, MOST_SECONDS = 400_000_000, 1800
ASK_EVERY = 24 * 60 * 60


class Unsafe(Exception):
    """This isn't the file that GitHub describes, or it doesn't come from there."""


def numbers(version):
    return tuple(int(n) for n in re.findall(r"\d+", version)[:3])


def newest():
    """The latest release: {version, news, url, sha, size}. {} if there is none yet. Without a safe file, url is ""."""
    request = urllib.request.Request(LATEST, headers={"User-Agent": "ADA", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=8) as reply:
            release = json.load(reply)
    except HTTPError as error:
        if error.code == 404:
            return {}
        raise
    found = {"version": str(release["tag_name"])[:20].lstrip("v"), "news": str(release.get("body") or "")[:5000], "url": "", "sha": "", "size": 0}
    for file in release.get("assets") or []:
        url, sha = str(file.get("browser_download_url")), re.fullmatch(r"sha256:([0-9a-f]{64})", str(file.get("digest")))
        if file.get("name") == INSTALLER and url.startswith(FILES) and sha and 0 < file.get("size", 0) <= MOST_BYTES:
            found.update(url=url, sha=sha[1], size=file["size"])
    return found


class _OnlyGitHub(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, reply, code, message, headers, url):
        to = urlsplit(url)
        if to.scheme != "https" or not (to.hostname == "github.com" or (to.hostname or "").endswith(".githubusercontent.com")):
            raise Unsafe
        return super().redirect_request(request, reply, code, message, headers, url)


def fetch(url):
    return urllib.request.build_opener(_OnlyGitHub).open(urllib.request.Request(url, headers={"User-Agent": "ADA"}), timeout=30)


def sha_of(file):
    with open(file, "rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


class Updates:
    def __init__(self, store, folder, ask=lambda: newest(), fetch=fetch, run=background.run, clock=time.time, open_file=lambda path: os.startfile(path)):
        self.store, self.folder, self.ask, self.fetch, self.run, self.clock, self.open_file = store, folder / "update", ask, fetch, run, clock, open_file
        if not self.available():
            self.forget()  # the installer of the version that runs now

    def daily(self):
        if self.clock() - self.store.get("update_asked", 0) >= ASK_EVERY:
            self.store.set("update_asked", self.clock())  # also if it fails: once a day is enough
            self.run(self.look)

    def look(self):
        """Ask GitHub. Returns what to tell me."""
        try:
            found = self.ask()
        except (OSError, ValueError, KeyError, TypeError):
            return "ADA couldn't ask GitHub. Check your internet and try again."
        self.store.set("update", found)
        if not found:
            return "No release is published yet."
        return f"ADA {found['version']} is here." if self.available() else "You have the newest version."

    def available(self):
        """{version, news, link, safe, ready} of a newer ADA, or None."""
        found = self.store.get("update") or {}
        if not found or numbers(found["version"]) <= numbers(__version__):
            return None
        return {"version": found["version"], "news": found["news"], "link": HOME + "/releases/latest",
                "safe": bool(found["url"]), "ready": self._file(found).exists()}

    def _file(self, found):
        return self.folder / f"ADA-Setup-{'.'.join(map(str, numbers(found['version'])))}.exe"

    def download(self):
        """Get the installer, and keep it only if it is the right one."""
        found, end = self.store.get("update") or {}, time.monotonic() + MOST_SECONDS
        if not self.available() or not found["url"].startswith(FILES):
            raise Unsafe
        self.forget()
        self.folder.mkdir(parents=True)
        part, left = self.folder / "unfinished", found["size"]
        with self.fetch(found["url"]) as reply, open(part, "wb") as file:
            while data := reply.read(1 << 20):
                left -= len(data)
                if left < 0 or time.monotonic() > end:
                    break
                file.write(data)
        if left or sha_of(part) != found["sha"]:
            self.forget()
            raise Unsafe
        part.replace(self._file(found))

    def open(self):
        """Start the installer, which then asks me. It is checked again, because it may have waited here for days."""
        found = self.store.get("update") or {}
        if not self.available() or not self._file(found).exists() or sha_of(self._file(found)) != found["sha"]:
            self.forget()
            raise Unsafe
        self.open_file(self._file(found))

    def forget(self):
        shutil.rmtree(self.folder, ignore_errors=True)
