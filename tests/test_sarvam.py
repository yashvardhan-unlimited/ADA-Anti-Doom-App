import pytest

from backend import credentials, sarvam


@pytest.fixture(autouse=True)
def test_credential(monkeypatch):
    """Use the real Credential Manager under another name, so my own key is never read or changed."""
    monkeypatch.setattr(credentials, "NAME", "ADA automated test")
    credentials.delete()
    yield
    credentials.delete()


def test_key_is_kept_in_credential_manager():
    assert credentials.read() == ""
    credentials.write("first-key")
    credentials.write("second-key")
    assert credentials.read() == "second-key"
    credentials.delete()
    assert credentials.read() == ""


def test_saved_key_comes_first_then_environment_then_env_file(tmp_path, monkeypatch):
    file = tmp_path / ".env"
    file.write_text("SARVAM_API_KEY=from-file")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    assert sarvam.read_key(file) == "from-file"
    monkeypatch.setenv("SARVAM_API_KEY", "from-environment")
    assert sarvam.read_key(file) == "from-environment"
    credentials.write("from-manager")
    assert sarvam.read_key(file) == "from-manager"


def test_a_new_key_gets_a_new_client():
    credentials.write("first-key")
    first = sarvam.client()
    assert sarvam.client() is first
    credentials.write("second-key")
    assert sarvam.client() is not first


def test_key_is_read_from_env_file_without_spaces_or_quotes(tmp_path, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    file = tmp_path / ".env"
    assert sarvam.read_key(file) == ""
    file.write_text('SARVAM_API_KEY= "abc123" \n')
    assert sarvam.read_key(file) == "abc123"


def test_error_description_leaves_out_the_message():
    error = RuntimeError("secret text")
    error.status_code = 401
    assert sarvam.describe(error) == "RuntimeError 401"
