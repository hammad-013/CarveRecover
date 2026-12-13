import re
import uuid
from pathlib import Path

from .config import Settings

_NAME_RE = re.compile(r"^[0-9a-f]{32}$")
_FILE_RE = re.compile(r"^[0-9a-f]{32}\.bin$")


def new_storage_name() -> str:
    return uuid.uuid4().hex


def is_valid_name(name: str) -> bool:
    return bool(_NAME_RE.match(name))


def is_valid_file_name(name: str) -> bool:
    return bool(_FILE_RE.match(name))


def _safe_path(root: Path, subdir: str, name: str, validator) -> Path:
    if not validator(name):
        raise ValueError(f"invalid storage name: {name!r}")
    resolved = (root / subdir / name).resolve()
    if root.resolve() not in resolved.parents:
        raise ValueError(f"path {resolved} escapes storage root {root}")
    return resolved


def upload_path(settings: Settings, name: str) -> Path:
    return _safe_path(Path(settings.storage_dir), "uploads", name, is_valid_name)


def recovered_path(settings: Settings, name: str) -> Path:
    return _safe_path(Path(settings.storage_dir), "recovered", name, is_valid_file_name)


def ensure_dirs(settings: Settings) -> None:
    root = Path(settings.storage_dir)
    (root / "uploads").mkdir(parents=True, exist_ok=True)
    (root / "recovered").mkdir(parents=True, exist_ok=True)
