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


def finished_scan(client, name="img.dd"):
    img = upload(client, sample_image(), name=name).json()
    return img, start_scan(client, img["id"]).json()["scan_id"]


def test_json_report(client):
    img, scan_id = finished_scan(client)
    r = client.get(f"{API}/scans/{scan_id}/report", params={"format": "json"})
    rep = r.json()
    assert r.headers["content-disposition"].startswith("attachment")
    assert rep["image"]["integrity"] == "match" and rep["image"]["sha256_before"] == img["sha256_before"]
    assert rep["summary"]["valid"] == 4 and len(rep["candidates"]) == 4
    assert len(rep["limitations"]) >= 7


def test_html_report_escapes_untrusted_text(client):
    _, scan_id = finished_scan(client, name="<img src=x onerror=alert(1)>.dd")
    html = client.get(f"{API}/scans/{scan_id}/report", params={"format": "html"}).text
    assert "&lt;img src=x onerror=alert(1)&gt;" in html and "<img src=x" not in html
    assert "Content-Security-Policy" in html


def test_report_says_how_many_rejected_were_listed(client, settings):
    client.app.state.settings = dataclasses.replace(settings, max_rejected_samples=2)
    data = bytearray(16384)
    for i in range(1, 6):
        data[1024 * i:1024 * i + 103] = bytes.fromhex("ffd8ff") + bytes(100)
    img = upload(client, bytes(data)).json()
    scan_id = start_scan(client, img["id"], types=["jpeg"]).json()["scan_id"]
    rep = client.get(f"{API}/scans/{scan_id}/report").json()
    assert rep["summary"]["rejected_total"] == 5 and rep["summary"]["rejected"] == 2
    assert "showing 2 of 5" in client.get(f"{API}/scans/{scan_id}/report", params={"format": "html"}).text


def test_report_errors(client):
    img, scan_id = finished_scan(client)
    assert client.get(f"{API}/scans/{scan_id}/report", params={"format": "pdf"}).status_code == 422
    assert client.get(f"{API}/scans/99999/report").status_code == 404
    with client.session_factory() as db:
        running = Scan(image_id=img["id"], status="running", types=["png"], sector_aligned=True,
                       max_file_size=1024, total_bytes=1)
        db.add(running); db.commit(); running_id = running.id
    assert client.get(f"{API}/scans/{running_id}/report").status_code == 409
