from dataclasses import dataclass
import os
from pathlib import Path


def _load_dotenv(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class Settings:
    database_url: str = "postgresql+psycopg://carve:carve@localhost:5432/carverecover"
    storage_dir: str = "storage"
    max_upload_bytes: int = 104857600          # 100 MB
    scan_timeout_seconds: int = 600
    max_running_scans: int = 2
    cors_origin: str = "http://localhost:5173"
    max_rejected_samples: int = 50
    session_ttl_seconds: int = 86400           # 24 hours
    cookie_secure: bool = False
    cookie_name: str = "carve_session"
    static_dir: str | None = None


def _parse_bool(value: str, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def load_settings() -> Settings:
    _load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    return Settings(
        database_url=os.environ.get("CARVE_DATABASE_URL", Settings.database_url),
        storage_dir=os.environ.get("CARVE_STORAGE_DIR", Settings.storage_dir),
        max_upload_bytes=int(os.environ.get("CARVE_MAX_UPLOAD_BYTES", Settings.max_upload_bytes)),
        scan_timeout_seconds=int(os.environ.get("CARVE_SCAN_TIMEOUT", Settings.scan_timeout_seconds)),
        max_running_scans=int(os.environ.get("CARVE_MAX_RUNNING_SCANS", Settings.max_running_scans)),
        cors_origin=os.environ.get("CARVE_CORS_ORIGIN", Settings.cors_origin),
        max_rejected_samples=int(os.environ.get("CARVE_MAX_REJECTED", Settings.max_rejected_samples)),
        session_ttl_seconds=int(os.environ.get("CARVE_SESSION_TTL_SECONDS", Settings.session_ttl_seconds)),
        cookie_secure=_parse_bool(os.environ.get("CARVE_COOKIE_SECURE"), Settings.cookie_secure),
        cookie_name=os.environ.get("CARVE_COOKIE_NAME", Settings.cookie_name),
        static_dir=os.environ.get("CARVE_STATIC_DIR") or None,
    )
