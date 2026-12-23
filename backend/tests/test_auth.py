from datetime import datetime, timedelta, timezone

from starlette.testclient import TestClient

from app.models import AuditLog, User, UserSession
from app.security import hash_session_token, verify_password
from tests.helpers import tiny_png

API = "/api/v1"


def signup(client, username="alice", email="alice@example.com", password="Password1"):
    return client.post(
        f"{API}/auth/signup",
        json={"username": username, "email": email, "password": password},
    )


def login(client, identifier="alice", password="Password1"):
    return client.post(
        f"{API}/auth/login",
        json={"identifier": identifier, "password": password},
    )


def test_signup_hashes_password_and_sets_httponly_cookie(anon_client):
    r = signup(anon_client)
    assert r.status_code == 201
    body = r.json()
    assert body["username"] == "alice"
    assert "password" not in body and "password_hash" not in body

    set_cookie = r.headers.get("set-cookie", "").lower()
    assert "carve_session=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie

    raw_cookie = anon_client.cookies.get("carve_session")
    assert raw_cookie

    with anon_client.session_factory() as db:
        u = db.query(User).filter(User.username == "alice").one()
        assert u.password_hash.startswith("scrypt$")
        assert u.password_hash != "Password1"
        assert verify_password("Password1", u.password_hash)

        sess = db.query(UserSession).one()
        # Only SHA-256 hash of session token is stored in DB.
        assert sess.token_hash != raw_cookie
        assert sess.token_hash == hash_session_token(raw_cookie)

        events = {a.event for a in db.query(AuditLog).all()}
        assert "signup" in events


def test_signup_validation_and_duplicates(anon_client):
    assert signup(anon_client, username="ab").status_code == 422
    assert signup(anon_client, email="not-an-email").status_code == 422
    assert signup(anon_client, password="onlyletters").status_code == 422
    assert signup(anon_client, password="12345678").status_code == 422

    assert signup(anon_client).status_code == 201
    # Duplicate username or email (case-insensitive)
    assert signup(anon_client, username="ALICE", email="other@example.com").status_code == 409
    assert signup(anon_client, username="other", email="ALICE@example.com").status_code == 409


def test_login_logout_and_me_flow(anon_client):
    assert anon_client.get(f"{API}/auth/me").status_code == 401
    signup(anon_client)
    assert anon_client.get(f"{API}/auth/me").status_code == 200

    assert anon_client.post(f"{API}/auth/logout").status_code == 200
    assert anon_client.get(f"{API}/auth/me").status_code == 401

    # Login by email
    r = login(anon_client, identifier="alice@example.com", password="Password1")
    assert r.status_code == 200 and r.json()["username"] == "alice"

    # Generic error for wrong password and unknown account
    anon_client.post(f"{API}/auth/logout")
    r_bad_pw = login(anon_client, identifier="alice", password="WrongPassword1")
    r_unknown = login(anon_client, identifier="nobody", password="WrongPassword1")
    assert r_bad_pw.status_code == 401 and r_unknown.status_code == 401
    assert r_bad_pw.json()["detail"] == r_unknown.json()["detail"] == "invalid credentials"


def test_protected_endpoints_require_auth(anon_client):
    assert anon_client.get(f"{API}/health").status_code == 200
    assert anon_client.get(f"{API}/file-types").status_code == 200

    assert anon_client.post(f"{API}/images", files={"file": ("a.dd", b"123", "application/octet-stream")}).status_code == 401
    assert anon_client.get(f"{API}/images/1").status_code == 401
    assert anon_client.get(f"{API}/images/1/hex").status_code == 401
    assert anon_client.post(f"{API}/images/1/scans", json={"types": ["png"]}).status_code == 401
    assert anon_client.get(f"{API}/scans/1").status_code == 401
    assert anon_client.get(f"{API}/scans/1/candidates").status_code == 401
    assert anon_client.get(f"{API}/scans/1/entropy").status_code == 401
    assert anon_client.get(f"{API}/scans/1/report").status_code == 401
    assert anon_client.post(f"{API}/candidates/1/recover").status_code == 401
    assert anon_client.get(f"{API}/recovered/1/download").status_code == 401


def test_cross_user_idor_isolation(anon_client):
    app = anon_client.app
    with TestClient(app) as alice, TestClient(app) as bob:
        assert signup(alice, "alice", "alice@example.com", "Password1").status_code == 201
        assert signup(bob, "bob", "bob@example.com", "Password1").status_code == 201

        img = alice.post(
            f"{API}/images",
            files={"file": ("evidence.dd", bytes(1024) + tiny_png() + bytes(1024), "application/octet-stream")},
        ).json()
        scan_id = alice.post(f"{API}/images/{img['id']}/scans", json={"types": ["png"]}).json()["scan_id"]
        cands = alice.get(f"{API}/scans/{scan_id}/candidates").json()
        rec = alice.post(f"{API}/candidates/{cands[0]['id']}/recover").json()

        # Bob cannot read or operate on Alice's resources.
        assert bob.get(f"{API}/images/{img['id']}").status_code == 404
        assert bob.get(f"{API}/images/{img['id']}/hex").status_code == 404
        assert bob.post(f"{API}/images/{img['id']}/scans", json={"types": ["png"]}).status_code == 404
        assert bob.get(f"{API}/scans/{scan_id}").status_code == 404
        assert bob.get(f"{API}/scans/{scan_id}/candidates").status_code == 404
        assert bob.get(f"{API}/scans/{scan_id}/entropy").status_code == 404
        assert bob.get(f"{API}/scans/{scan_id}/report").status_code == 404
        assert bob.post(f"{API}/candidates/{cands[0]['id']}/recover").status_code == 404
        assert bob.get(f"{API}/recovered/{rec['recovered_id']}/download").status_code == 404


def test_expired_session_rejected_and_deleted(anon_client):
    signup(anon_client)
    with anon_client.session_factory() as db:
        sess = db.query(UserSession).one()
        sess.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
        db.commit()

    assert anon_client.get(f"{API}/auth/me").status_code == 401
    with anon_client.session_factory() as db:
        assert db.query(UserSession).count() == 0


def test_login_rate_limiting(anon_client):
    signup(anon_client)
    anon_client.post(f"{API}/auth/logout")
    for _ in range(10):
        assert login(anon_client, "alice", "WrongPass1").status_code == 401
    assert login(anon_client, "alice", "WrongPass1").status_code == 429


def test_security_headers_present(anon_client):
    r = anon_client.get(f"{API}/health")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("referrer-policy") == "strict-origin-when-cross-origin"


def test_bearer_token_auth_supported(anon_client):
    signup(anon_client)
    token = anon_client.cookies.get("carve_session")
    anon_client.cookies.clear()
    assert anon_client.get(f"{API}/auth/me").status_code == 401
    r = anon_client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200 and r.json()["username"] == "alice"
