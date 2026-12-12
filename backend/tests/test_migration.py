from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_migration_creates_all_tables(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'm.db'}"
    monkeypatch.setenv("CARVE_DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    names = set(inspect(create_engine(url)).get_table_names())
    assert {"evidence_images", "scans", "candidates", "recovered_files", "audit_log"} <= names
