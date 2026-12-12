import pytest

from app.config import Settings, load_settings


def test_defaults():
    assert Settings().max_upload_bytes == 100 * 1024 * 1024

def test_environment_overrides(monkeypatch):
    monkeypatch.setenv("CARVE_MAX_UPLOAD_BYTES", "5000")
    assert load_settings().max_upload_bytes == 5000

def test_bad_number_is_an_error(monkeypatch):
    monkeypatch.setenv("CARVE_SCAN_TIMEOUT", "abc")
    with pytest.raises(ValueError):
        load_settings()
