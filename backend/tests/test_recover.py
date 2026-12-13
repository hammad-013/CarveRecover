import hashlib
from pathlib import Path

from app.routers.recover import download_name
from tests.helpers import tiny_png

API = "/api/v1"
ALL = ["jpeg", "png", "pdf", "zip", "gif", "bmp"]


def upload(client, data, name="img.dd"):
    return client.post(f"{API}/images", files={"file": (name, data, "application/octet-stream")})


def start_scan(client, image_id, types=ALL):
    return client.post(f"{API}/images/{image_id}/scans", json={"types": types})


def recovered_scan(client):
    png = tiny_png()
    data = bytearray(8192); data[1024:1024 + len(png)] = png
    img = upload(client, bytes(data)).json()
    scan_id = start_scan(client, img["id"], types=["png"]).json()["scan_id"]
    cand = client.get(f"{API}/scans/{scan_id}/candidates").json()[0]
    return img, scan_id, cand, png


def test_recover_returns_hashes_and_updates_the_candidate(client):
    img, scan_id, cand, png = recovered_scan(client)
    r = client.post(f"{API}/candidates/{cand['id']}/recover")
    assert r.status_code == 201
    assert r.json()["sha256"] == hashlib.sha256(png).hexdigest()
    assert r.json()["sha512"] == hashlib.sha512(png).hexdigest()
    again = client.get(f"{API}/scans/{scan_id}/candidates").json()[0]
    assert again["recovered_id"] == r.json()["recovered_id"] and again["sha256"] == r.json()["sha256"]


def test_recovering_twice_is_409(client):
    _, _, cand, _ = recovered_scan(client)
    assert client.post(f"{API}/candidates/{cand['id']}/recover").status_code == 201
    assert client.post(f"{API}/candidates/{cand['id']}/recover").status_code == 409


def test_download_is_a_safe_attachment(client):
    _, _, cand, png = recovered_scan(client)
    rid = client.post(f"{API}/candidates/{cand['id']}/recover").json()["recovered_id"]
    r = client.get(f"{API}/recovered/{rid}/download")
    assert r.content == png
    assert r.headers["content-type"] == "application/octet-stream"
    assert r.headers["content-disposition"].startswith("attachment") and f"recovered_{rid}.png" in r.headers["content-disposition"]
    assert r.headers["x-content-type-options"] == "nosniff"


def test_rejected_candidate_cannot_be_recovered(client):
    data = bytearray(4096); data[1024:1127] = bytes.fromhex("ffd8ff") + bytes(100)
    img = upload(client, bytes(data)).json()
    scan_id = start_scan(client, img["id"], types=["jpeg"]).json()["scan_id"]
    cand = client.get(f"{API}/scans/{scan_id}/candidates").json()[0]
    assert cand["status"] == "rejected"
    assert client.post(f"{API}/candidates/{cand['id']}/recover").status_code == 400


def test_recovery_does_not_modify_the_image(client, settings):
    img, _, cand, _ = recovered_scan(client)
    client.post(f"{API}/candidates/{cand['id']}/recover")
    stored = next((Path(settings.storage_dir) / "uploads").glob("*"))
    assert hashlib.sha256(stored.read_bytes()).hexdigest() == img["sha256_before"]


def test_missing_ids_and_missing_files_are_404(client, settings):
    assert client.post(f"{API}/candidates/99999/recover").status_code == 404
    assert client.get(f"{API}/recovered/99999/download").status_code == 404
    _, _, cand, _ = recovered_scan(client)
    rid = client.post(f"{API}/candidates/{cand['id']}/recover").json()["recovered_id"]
    for f in (Path(settings.storage_dir) / "recovered").glob("*"):
        f.unlink()
    assert client.get(f"{API}/recovered/{rid}/download").status_code == 404


def test_download_names():
    assert download_name("jpeg", 2) == "recovered_2.jpg"
    assert download_name("docx", 3) == "recovered_3.docx"
    assert all(download_name(t, 1) == "recovered_1.bin" for t in ["exe", "elf", "jar", "apk"])
