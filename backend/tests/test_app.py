import dataclasses

from sqlalchemy.orm import sessionmaker
from starlette.testclient import TestClient

from app.main import create_app
from app.models import Scan
from tests.conftest import make_scan

API = "/api/v1"


def test_health(client):
    assert client.get(f"{API}/health").json() == {"status": "ok"}


def test_unknown_route_uses_the_error_shape(client):
    r = client.get(f"{API}/nope")
    assert r.status_code == 404 and "detail" in r.json()


def test_cors_allows_only_the_configured_origin(client):
    ok  = client.get(f"{API}/health", headers={"Origin": "http://localhost:5173"})
    bad = client.get(f"{API}/health", headers={"Origin": "http://evil.example"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers


def test_stale_running_scans_are_failed_at_startup(settings, db_engine):
    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    with factory() as db:
        scan = make_scan(db); scan_id = scan.id
    with TestClient(create_app(settings, factory)):
        pass
    with factory() as db:
        assert db.get(Scan, scan_id).status == "failed"


def test_static_spa_serving_and_api_404_isolation(settings, db_engine, tmp_path):
    static = tmp_path / "static"
    assets = static / "assets"
    assets.mkdir(parents=True)
    (static / "index.html").write_text("<html><body>SPA</body></html>", encoding="utf-8")
    (assets / "app.js").write_text("console.log(1);", encoding="utf-8")

    cfg = dataclasses.replace(settings, static_dir=str(static))
    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    with TestClient(create_app(cfg, factory)) as c:
        assert c.get("/").text == "<html><body>SPA</body></html>"
        assert c.get("/scan").text == "<html><body>SPA</body></html>"
        assert c.get("/assets/app.js").text == "console.log(1);"
        assert c.get("/api/v1/health").json() == {"status": "ok"}
        api_404 = c.get("/api/v1/does-not-exist")
        assert api_404.status_code == 404 and "detail" in api_404.json()
