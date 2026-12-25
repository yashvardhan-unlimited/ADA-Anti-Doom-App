import pytest
from fastapi.testclient import TestClient

from backend.server import create_app
from backend.store import Store

ADA = {"X-ADA-Client": "dashboard"}


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path)


@pytest.fixture
def client(store):
    return TestClient(create_app(store), base_url="http://127.0.0.1:8765")


def test_status_starts_unlocked(client):
    assert client.get("/api/status", headers=ADA).json() == {
        "scrolls_left": 3, "locked_until": None, "task": {"title": "", "link": ""}}


def test_task_is_saved_with_a_safe_link(client, store):
    assert client.put("/api/task", headers=ADA, json={"title": " Micrograd ", "link": "github.com/x"}).status_code == 200
    assert store.get("task") == {"title": "Micrograd", "link": "https://github.com/x"}


def test_unsafe_link_is_refused_and_nothing_is_saved(client, store):
    assert client.put("/api/task", headers=ADA, json={"title": "x", "link": "file:///C:/x"}).status_code == 422
    assert store.get("task") is None


def test_api_needs_the_ada_header(client):
    assert client.get("/api/status").status_code == 403
    assert client.put("/api/task", json={"title": "x"}).status_code == 403


def test_other_host_names_are_refused(client):
    # stops a website from pointing its own domain at 127.0.0.1
    assert client.get("/api/status", headers={**ADA, "Host": "evil.example"}).status_code == 400


def test_other_websites_get_no_permission_to_call(client):
    r = client.options("/api/status", headers={"Origin": "https://evil.example",
                                               "Access-Control-Request-Method": "GET",
                                               "Access-Control-Request-Headers": "x-ada-client"})
    assert "access-control-allow-origin" not in r.headers


def test_dashboard_page_opens(client):
    assert "ADA" in client.get("/").text
