from backend import sarvam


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
