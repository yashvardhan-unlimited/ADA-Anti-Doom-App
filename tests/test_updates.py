"""Updates: only from ADA's own releases, only the right file, and never by itself. Nothing here reaches GitHub."""
import hashlib
import io
import json
from urllib.error import HTTPError, URLError

import pytest

from backend import updates
from backend.store import Store
from backend.updates import FILES, HOME, Unsafe, Updates

GOOD = b"the installer" * 1000
SHA = hashlib.sha256(GOOD).hexdigest()


def release(tag="v9.0", **more):
    file = {"name": "ADA-Setup.exe", "browser_download_url": FILES + "v9.0/ADA-Setup.exe", "digest": "sha256:" + SHA, "size": len(GOOD), **more}
    return {"tag_name": tag, "body": "What is new", "html_url": "https://evil.example", "assets": [file]}


@pytest.fixture
def github(monkeypatch):
    """answer[0] is what GitHub says."""
    answer = [release()]

    def urlopen(request, timeout):
        assert request.full_url == updates.LATEST and timeout <= 10
        assert request.headers == {"User-agent": "ADA", "Accept": "application/vnd.github+json"}
        if isinstance(answer[0], Exception):
            raise answer[0]
        return io.BytesIO(json.dumps(answer[0]).encode())
    monkeypatch.setattr(updates.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(updates, "__version__", "1.0.0")
    return answer


@pytest.fixture
def ada(github, tmp_path):
    now, opened, sent = [1000.0], [], [GOOD]

    def fetch(url):
        ada.fetched.append(url)
        return io.BytesIO(sent[0])
    ada = Updates(Store(tmp_path), tmp_path, fetch=fetch, run=lambda job: job(), clock=lambda: now[0], open_file=opened.append)
    ada.now, ada.opened, ada.sent, ada.fetched = now, opened, sent, []
    return ada


@pytest.mark.parametrize("tag, text, newer", [("v1.0.0", "newest", False), ("v0.9", "newest", False), ("v1.0.1", "ADA 1.0.1 is here", True), ("v10.0", "ADA 10.0", True)])
def test_which_version(ada, github, tag, text, newer):
    github[0] = release(tag)
    assert text in ada.look() and bool(ada.available()) == newer
    if newer:
        assert ada.available()["link"] == HOME + "/releases/latest" and ada.available()["news"] == "What is new"


@pytest.mark.parametrize("error, text", [(HTTPError("", 404, "", {}, None), "No release"), (HTTPError("", 403, "", {}, None), "couldn't"), (URLError("off"), "couldn't"), (TimeoutError(), "couldn't"), ([], "couldn't")])
def test_no_answer(ada, github, error, text):
    github[0] = error
    assert text in ada.look() and ada.available() is None


def test_asks_once_a_day(ada):
    asked = []
    ada.ask = lambda: asked.append(1) or {}
    ada.now[0] = 1e9
    ada.daily(), ada.daily()
    ada.now[0] += 23 * 3600
    ada.daily()
    assert len(asked) == 1
    ada.now[0] += 2 * 3600
    ada.daily()
    assert len(asked) == 2


def test_nothing_is_downloaded_or_opened_by_itself(ada):
    ada.now[0] = 1e9
    ada.daily()
    assert ada.available()["safe"] and not ada.fetched and not ada.opened


def test_the_right_file(ada):
    ada.look()
    ada.download()
    assert ada.available()["ready"] and ada.fetched == [FILES + "v9.0/ADA-Setup.exe"] and not ada.opened
    ada.open()
    assert ada.opened[0].read_bytes() == GOOD


@pytest.mark.parametrize("sent", [b"another file", GOOD + b"x", GOOD[:-1], b"X" + GOOD[1:], b""])
def test_a_wrong_file_is_thrown_away(ada, sent):
    ada.look()
    ada.sent[0] = sent
    with pytest.raises(Unsafe):
        ada.download()
    assert not ada.folder.exists()
    with pytest.raises(Unsafe):
        ada.open()
    assert not ada.opened


def test_a_file_that_changed_since_isnt_opened(ada):
    ada.look()
    ada.download()
    next(ada.folder.iterdir()).write_bytes(b"virus")
    with pytest.raises(Unsafe):
        ada.open()
    assert not ada.opened and not ada.folder.exists()


@pytest.mark.parametrize("more", [{"digest": None}, {"digest": "md5:1"}, {"browser_download_url": "http://github.com/x"}, {"browser_download_url": "https://github.com/somebody/ADA/releases/download/v9/ADA-Setup.exe"},
                                  {"name": "Other.exe"}, {"size": 10**10}])
def test_without_a_safe_file_there_is_only_the_page(ada, github, more):
    github[0] = release(**more)
    ada.look()
    assert ada.available() and not ada.available()["safe"]
    with pytest.raises(Unsafe):
        ada.download()
    assert not ada.fetched


@pytest.mark.parametrize("url, fine", [("https://release-assets.githubusercontent.com/a", True), ("https://github.com/a", True), ("http://github.com/a", False),
                                       ("https://githubusercontent.com.evil.example/a", False), ("https://evil.example/a", False), ("https://evilgithubusercontent.com/a", False), ("file:///c:/a", False)])
def test_where_a_download_may_lead(url, fine):
    handler, request = updates._OnlyGitHub(), updates.urllib.request.Request(FILES + "x")
    if fine:
        assert handler.redirect_request(request, None, 302, "", {}, url).full_url == url
    else:
        with pytest.raises(Unsafe):
            handler.redirect_request(request, None, 302, "", {}, url)


def test_after_the_update_the_installer_is_deleted(ada, monkeypatch, tmp_path):
    ada.look()
    ada.download()
    monkeypatch.setattr(updates, "__version__", "9.0")
    assert Updates(ada.store, tmp_path).available() is None and not ada.folder.exists()
