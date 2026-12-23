import dataclasses

from app.audit import audit
from app.models import AuditLog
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


def recovered_scan(client):
    png = tiny_png()
    data = bytearray(8192); data[1024:1024 + len(png)] = png
    img = upload(client, bytes(data)).json()
    scan_id = start_scan(client, img["id"], types=["png"]).json()["scan_id"]
    cand = client.get(f"{API}/scans/{scan_id}/candidates").json()[0]
    return img, scan_id, cand, png


def test_audit_trail_for_a_full_flow(client):
    _, _, cand, _ = recovered_scan(client)
    rid = client.post(f"{API}/candidates/{cand['id']}/recover").json()["recovered_id"]
    client.get(f"{API}/recovered/{rid}/download")
    with client.session_factory() as db:
        events = [e.event for e in db.query(AuditLog).order_by(AuditLog.id)]
    assert events == ["signup", "upload", "scan_start", "scan_finish", "recover", "download"]


def test_failed_scan_is_audited(client, settings):
    client.app.state.settings = dataclasses.replace(settings, scan_timeout_seconds=0)
    img = upload(client, sample_image()).json()
    start_scan(client, img["id"])
    with client.session_factory() as db:
        assert "scan_fail" in [e.event for e in db.query(AuditLog)]


def test_audit_detail_is_truncated(db):
    audit(db, "x", "y", detail="a" * 1000)
    assert len(db.query(AuditLog).one().detail) <= 255


def test_audit_never_contains_the_file_name(client):
    upload(client, b"x" * 10, name="secret-case-file.dd")
    with client.session_factory() as db:
        assert all("secret-case-file" not in e.detail for e in db.query(AuditLog))
