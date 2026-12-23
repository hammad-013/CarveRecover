from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_migration_creates_all_tables(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'm.db'}"
    monkeypatch.setenv("CARVE_DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    insp = inspect(create_engine(url))
    names = set(insp.get_table_names())
    assert {
        "evidence_images",
        "scans",
        "candidates",
        "recovered_files",
        "audit_log",
        "users",
        "sessions",
    } <= names
    img_cols = {c["name"] for c in insp.get_columns("evidence_images")}
    audit_cols = {c["name"] for c in insp.get_columns("audit_log")}
    assert "owner_id" in img_cols
    assert "user_id" in audit_cols
