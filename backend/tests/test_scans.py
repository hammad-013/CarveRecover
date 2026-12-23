import dataclasses

from app.models import Scan
from tests.helpers import tiny_png, tiny_bmp, tiny_gif, tiny_zip

API = "/api/v1"
ALL = ["jpeg", "png", "pdf", "zip", "gif", "bmp"]


def upload(client, data, name="img.dd"):
    return client.post(f"{API}/images", files={"file": (name, data, "application/octet-stream")})


def sample_image():
    data = bytearray(65536)
    for off, blob in [(1024, tiny_png()), (8192, tiny_bmp()), (16384, tiny_zip()), (32768, tiny_gif())]:
        data[off:off + len(blob)] = blob
    return bytes(data)


def start_scan(client, image_id, types=ALL):
    return client.post(f"{API}/images/{image_id}/scans", json={"types": types})


def test_full_scan_finds_the_planted_files(client):
    img = upload(client, sample_image()).json()
    r = start_scan(client, img["id"])
    assert r.status_code == 202 and r.json()["status"] == "running"
    scan = client.get(f"{API}/scans/{r.json()['scan_id']}").json()
    assert scan["status"] == "finished" and scan["progress"] == 1.0 and scan["error"] is None
    cands = client.get(f"{API}/scans/{scan['id']}/candidates").json()
    assert [(c["file_type"], c["start_offset"], c["status"]) for c in cands] == [
        ("png", 1024, "valid"), ("bmp", 8192, "valid"), ("zip", 16384, "valid"), ("gif", 32768, "valid")]
    assert all(c["sha256"] is None and c["recovered_id"] is None for c in cands)


def test_image_hash_is_unchanged_by_the_scan(client):
    img = upload(client, sample_image()).json()
    start_scan(client, img["id"])
    after = client.get(f"{API}/images/{img['id']}").json()
    assert after["sha256_after"] == after["sha256_before"]


def test_entropy_endpoint(client):
    img = upload(client, sample_image()).json()
    scan_id = start_scan(client, img["id"]).json()["scan_id"]
    e = client.get(f"{API}/scans/{scan_id}/entropy").json()
    assert e["block_size"] == 4096 and len(e["values"]) == 16 and all(0 <= v <= 8 for v in e["values"])


def test_scan_of_unknown_image_and_bad_types(client):
    assert start_scan(client, 99999).status_code == 404
    img = upload(client, sample_image()).json()
    assert start_scan(client, img["id"], types=["nope"]).status_code == 422
    assert client.get(f"{API}/scans/99999").status_code == 404


def test_second_scan_while_one_is_running_is_409(client):
    img = upload(client, sample_image()).json()
    with client.session_factory() as db:
        db.add(Scan(image_id=img["id"], status="running", types=["png"], sector_aligned=True,
                    max_file_size=1024, total_bytes=1)); db.commit()
    assert start_scan(client, img["id"]).status_code == 409


def test_too_many_running_scans_is_429(client):
    a, b, c = (upload(client, sample_image()).json() for _ in range(3))
    with client.session_factory() as db:
        for img in (a, b):
            db.add(Scan(image_id=img["id"], status="running", types=["png"], sector_aligned=True,
                        max_file_size=1024, total_bytes=1))
        db.commit()
    assert start_scan(client, c["id"]).status_code == 429


def test_timeout_marks_the_scan_failed(client, settings):
    client.app.state.settings = dataclasses.replace(settings, scan_timeout_seconds=0)
    img = upload(client, sample_image()).json()
    scan_id = start_scan(client, img["id"]).json()["scan_id"]
    scan = client.get(f"{API}/scans/{scan_id}").json()
    assert scan["status"] == "failed" and "timeout" in scan["error"]


def test_engine_crash_gives_a_generic_error(client, monkeypatch):
    def boom(*a, **k): raise RuntimeError("secret path /home/someone/evidence")
    monkeypatch.setattr("app.services.scans.scan_image", boom)
    img = upload(client, sample_image()).json()
    scan = client.get(f"{API}/scans/{start_scan(client, img['id']).json()['scan_id']}").json()
    assert scan["status"] == "failed" and scan["error"] == "scan failed" and "secret" not in str(scan)


def test_rejected_sample_is_stored_with_its_total(client, settings):
    client.app.state.settings = dataclasses.replace(settings, max_rejected_samples=2)
    fakes = bytearray(16384)
    for i in range(1, 6):
        fakes[1024 * i:1024 * i + 103] = bytes.fromhex("ffd8ff") + bytes(100)
    img = upload(client, bytes(fakes)).json()
    scan_id = start_scan(client, img["id"], types=["jpeg"]).json()["scan_id"]
    cands = client.get(f"{API}/scans/{scan_id}/candidates").json()
    assert [c["status"] for c in cands] == ["rejected", "rejected"]
    assert client.get(f"{API}/scans/{scan_id}").json()["rejected_total"] == 5


def test_timeout_enforced_in_candidate_loop(tmp_path):
    from engine.pipeline import scan_image
    from engine.models import ScanConfig

    data = bytearray(16384)
    blob = tiny_png()
    data[1024:1024 + len(blob)] = blob
    img = tmp_path / "img.dd"
    img.write_bytes(bytes(data))

    called = 0

    def timeout_now():
        nonlocal called
        called += 1
        raise TimeoutError("boom")

    try:
        scan_image(img, ScanConfig(types=["png"]), check_timeout=timeout_now)
        assert False, "expected TimeoutError"
    except TimeoutError:
        assert called == 1
