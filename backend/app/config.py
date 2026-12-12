from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Settings:
    database_url: str = "postgresql+psycopg://carve:carve@localhost:5432/carverecover"
    storage_dir: str = "storage"
    max_upload_bytes: int = 104857600          # 100 MB
    scan_timeout_seconds: int = 600
    max_running_scans: int = 2
    cors_origin: str = "http://localhost:5173"
    max_rejected_samples: int = 50

def load_settings() -> Settings:
    return Settings(
        database_url=os.environ.get("CARVE_DATABASE_URL", Settings.database_url),
        storage_dir=os.environ.get("CARVE_STORAGE_DIR", Settings.storage_dir),
        max_upload_bytes=int(os.environ.get("CARVE_MAX_UPLOAD_BYTES", Settings.max_upload_bytes)),
        scan_timeout_seconds=int(os.environ.get("CARVE_SCAN_TIMEOUT", Settings.scan_timeout_seconds)),
        max_running_scans=int(os.environ.get("CARVE_MAX_RUNNING_SCANS", Settings.max_running_scans)),
        cors_origin=os.environ.get("CARVE_CORS_ORIGIN", Settings.cors_origin),
        max_rejected_samples=int(os.environ.get("CARVE_MAX_REJECTED", Settings.max_rejected_samples)),
    )
