import hashlib
import os
from pathlib import Path

API = "/api/v1"


def upload(client, data, name="img.dd"):
    return client.post(f"{API}/images", files={"file": (name, data, "application/octet-stream")})


def test_upload_returns_hash_and_metadata(client):
    data = os.urandom(5000)
    body = upload(client, data).json()
    assert body["sha256_before"] == hashlib.sha256(data).hexdigest()
    assert body["size_bytes"] == 5000 and body["sha256_after"] is None and body["filename"] == "img.dd"


def test_stored_file_equals_the_upload(client, settings):
    data = os.urandom(3000)
    upload(client, data)
    stored = list((Path(settings.storage_dir) / "uploads").glob("*"))
    assert len(stored) == 1 and stored[0].read_bytes() == data and len(stored[0].name) == 32


def test_empty_upload_is_400(client):
    assert upload(client, b"").status_code == 400


def test_oversized_upload_is_413_and_leaves_nothing_behind(client, settings):
    r = upload(client, bytes(1_000_001))
    assert r.status_code == 413
    assert list((Path(settings.storage_dir) / "uploads").glob("*")) == []


def test_content_length_guard_rejects_early(client):
    assert upload(client, bytes(3_000_000)).status_code == 413


def test_invalid_content_length_is_400(client):
    r = client.post(
        f"{API}/images",
        headers={"content-length": "not-a-number"},
        files={"file": ("img.dd", b"abc", "application/octet-stream")},
    )
    assert r.status_code == 400


def test_uploaded_file_is_read_only(client, settings):
    import stat

    upload(client, b"evidence bytes")
    stored = list((Path(settings.storage_dir) / "uploads").glob("*"))
    assert len(stored) == 1
    mode = stat.S_IMODE(stored[0].stat().st_mode)
    assert (mode & 0o222) == 0


def test_dangerous_filename_is_only_a_label(client, settings):
    r = upload(client, b"x"*10, name="../../etc/<script>alert(1)</script>.dd")
    fn = r.json()["filename"]
    assert "/" not in fn and chr(92) not in fn
    assert all(len(p.name) == 32 for p in (Path(settings.storage_dir) / "uploads").glob("*"))


def test_missing_file_field_is_422(client):
    r = client.post(f"{API}/images")
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_get_image_and_unknown_image(client):
    img = upload(client, b"abc").json()
    assert client.get(f"{API}/images/{img['id']}").json()["sha256_before"] == hashlib.sha256(b"abc").hexdigest()
    assert client.get(f"{API}/images/99999").status_code == 404
