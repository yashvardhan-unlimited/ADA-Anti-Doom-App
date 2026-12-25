import pytest

from backend.focus.groups import group_of, site_of


@pytest.mark.parametrize("key, group", [
    ("code.exe", "practice"), ("windowsterminal.exe", "practice"), ("winword.exe", "practice"),
    ("spotify.exe", "break"), ("whatsapp.exe", "break"), ("explorer.exe", "neutral"),
    ("github.com", "study"), ("en.wikipedia.org", "study"), ("cse.iitb.ac.in", "study"),
    ("instagram.com", "distraction"), ("youtube.com", "break"), ("local file", "practice"),
    ("mystery.exe", None), ("notgithub.com", None), ("", "neutral"),
])
def test_known_groups(key, group):
    assert group_of(key, {}) == group


def test_my_choice_beats_the_built_in_group():
    assert group_of("instagram.com", {"instagram.com": "study"}) == "study"


@pytest.mark.parametrize("url, site", [
    ("https://www.github.com/x/y?token=secret", "github.com"), ("youtube.com/watch?v=x", "youtube.com"),
    ("localhost:8888/lab", "localhost"), ("file:///C:/Users/me/notes.pdf", "local file"),
    ("chrome://settings", ""), ("edge://newtab", ""), ("", ""), ("127.0.0.1:8765", "ada"),
    ("some words i typed", ""), ("chrome-extension://abc/viewer.html", ""),
])
def test_site_keeps_only_the_domain(url, site):
    assert site_of(url) == site
