from pathlib import Path
from starlette.testclient import TestClient

from app.models import Scan
from tests.helpers import tiny_png

API = "/api/v1"


def signup(client, username, email, password="Password1"):
    r = client.post(
        f"{API}/auth/signup",
        json={"username": username, "email": email, "password": password},
    )
    assert r.status_code == 201, r.text
    return r.json()


def upload_png(client, name="sample.dd"):
    data = bytes(1024) + tiny_png() + bytes(1024)
    r = client.post(f"{API}/images", files={"file": (name, data, "application/octet-stream")})
    assert r.status_code == 201, r.text
    return r.json()


def test_list_images_and_scans_are_isolated_per_user(anon_client):
    app = anon_client.app
    with TestClient(app) as alice, TestClient(app) as bob:
        signup(alice, "alice", "alice@example.com")
        signup(bob, "bob", "bob@example.com")

        img_a = upload_png(alice, "alice.dd")
        scan_a = alice.post(f"{API}/images/{img_a['id']}/scans", json={"types": ["png"]}).json()["scan_id"]

        img_b = upload_png(bob, "bob.dd")
        scan_b = bob.post(f"{API}/images/{img_b['id']}/scans", json={"types": ["png"]}).json()["scan_id"]

        alice_imgs = alice.get(f"{API}/images").json()
        bob_imgs = bob.get(f"{API}/images").json()
        assert [i["filename"] for i in alice_imgs] == ["alice.dd"]
        assert [i["filename"] for i in bob_imgs] == ["bob.dd"]

        alice_scans = alice.get(f"{API}/scans").json()
        bob_scans = bob.get(f"{API}/scans").json()
        assert [s["id"] for s in alice_scans] == [scan_a]
        assert [s["id"] for s in bob_scans] == [scan_b]
        assert alice_scans[0]["counts"]["valid"] == 1
        assert alice_scans[0]["integrity"] == "match"
        assert alice_scans[0]["bytes_scanned"] == alice_scans[0]["image_size_bytes"]


def test_delete_scan_and_image_clean_up_disk_and_enforce_owner(anon_client, settings):
    app = anon_client.app
    with TestClient(app) as alice, TestClient(app) as bob:
        signup(alice, "alice", "alice@example.com")
        signup(bob, "bob", "bob@example.com")

        img = upload_png(alice, "evidence.dd")
        scan_id = alice.post(f"{API}/images/{img['id']}/scans", json={"types": ["png"]}).json()["scan_id"]
        cand = alice.get(f"{API}/scans/{scan_id}/candidates").json()[0]
        rec = alice.post(f"{API}/candidates/{cand['id']}/recover").json()
        assert rec["recovered_id"] is not None

        recovered_dir = Path(settings.storage_dir) / "recovered"
        uploads_dir = Path(settings.storage_dir) / "uploads"
        assert len(list(recovered_dir.glob("*.bin"))) == 1
        assert len(list(uploads_dir.glob("*"))) == 1

        # Bob cannot delete Alice's scan or image.
        assert bob.delete(f"{API}/scans/{scan_id}").status_code == 404
        assert bob.delete(f"{API}/images/{img['id']}").status_code == 404

        # Alice deletes scan -> recovered file on disk is cleaned up.
        assert alice.delete(f"{API}/scans/{scan_id}").status_code == 200
        assert alice.get(f"{API}/scans").json() == []
        assert list(recovered_dir.glob("*.bin")) == []

        # Alice deletes image (read-only 0444) -> upload file cleaned up too.
        assert alice.delete(f"{API}/images/{img['id']}").status_code == 200
        assert alice.get(f"{API}/images").json() == []
        assert list(uploads_dir.glob("*")) == []


def test_delete_running_scan_or_image_is_409(client):
    img = upload_png(client)
    with client.session_factory() as db:
        s = Scan(
            image_id=img["id"],
            status="running",
            types=["png"],
            sector_aligned=True,
            max_file_size=1024,
            total_bytes=1024,
        )
        db.add(s)
        db.commit()
        scan_id = s.id

    assert client.delete(f"{API}/scans/{scan_id}").status_code == 409
    assert client.delete(f"{API}/images/{img['id']}").status_code == 409


def test_activity_log_is_scoped_per_user(anon_client):
    app = anon_client.app
    with TestClient(app) as alice, TestClient(app) as bob:
        signup(alice, "alice", "alice@example.com")
        signup(bob, "bob", "bob@example.com")
        upload_png(alice, "a.dd")

        alice_events = [e["event"] for e in alice.get(f"{API}/auth/activity").json()]
        bob_events = [e["event"] for e in bob.get(f"{API}/auth/activity").json()]
        assert "upload" in alice_events and "signup" in alice_events
        assert "upload" not in bob_events and "signup" in bob_events


def test_change_password_and_logout_all(anon_client):
    app = anon_client.app
    with TestClient(app) as s1, TestClient(app) as s2:
        signup(s1, "alice", "alice@example.com", "Password1")
        assert s2.post(f"{API}/auth/login", json={"identifier": "alice", "password": "Password1"}).status_code == 200

        # Wrong current password rejected
        bad = s1.post(f"{API}/auth/change-password", json={"current_password": "Wrong1", "new_password": "NewPassword2"})
        assert bad.status_code == 401

        # Valid password change keeps s1 alive and revokes s2
        ok = s1.post(f"{API}/auth/change-password", json={"current_password": "Password1", "new_password": "NewPassword2"})
        assert ok.status_code == 200 and ok.json()["revoked_other_sessions"] == 1
        assert s1.get(f"{API}/auth/me").status_code == 200
        assert s2.get(f"{API}/auth/me").status_code == 401

        # Old password fails, new password succeeds
        assert s2.post(f"{API}/auth/login", json={"identifier": "alice", "password": "Password1"}).status_code == 401
        assert s2.post(f"{API}/auth/login", json={"identifier": "alice", "password": "NewPassword2"}).status_code == 200

        # Logout all revokes both s1 and s2
        r = s1.post(f"{API}/auth/logout-all")
        assert r.status_code == 200 and r.json()["revoked"] == 2
        assert s1.get(f"{API}/auth/me").status_code == 401
        assert s2.get(f"{API}/auth/me").status_code == 401
