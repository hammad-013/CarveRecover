import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.main import create_app
from app.models import EvidenceImage, Scan


@pytest.fixture
def settings(tmp_path):
    return Settings(database_url="sqlite://", storage_dir=str(tmp_path / "storage"),
                    max_upload_bytes=1_000_000, scan_timeout_seconds=30,
                    max_running_scans=2, cors_origin="http://localhost:5173")


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def db(db_engine):
    with sessionmaker(bind=db_engine, expire_on_commit=False)() as session:
        yield session


def make_scan(db):
    img = EvidenceImage(filename="a.dd", stored_name="a"*32, size_bytes=10, sha256_before="0"*64)
    db.add(img); db.commit()
    scan = Scan(image_id=img.id, status="running", types=["jpeg"], sector_aligned=True,
                max_file_size=1024, total_bytes=10)
    db.add(scan); db.commit()
    return scan


@pytest.fixture
def anon_client(settings, db_engine):
    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    app = create_app(settings, factory)
    with TestClient(app) as c:
        c.session_factory = factory
        yield c


@pytest.fixture
def client(settings, db_engine):
    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    app = create_app(settings, factory)
    with TestClient(app) as c:
        c.session_factory = factory
        r = c.post(
            "/api/v1/auth/signup",
            json={
                "username": "tester",
                "email": "tester@example.com",
                "password": "Password123",
            },
        )
        assert r.status_code == 201, r.text
        c.test_user = r.json()
        yield c
