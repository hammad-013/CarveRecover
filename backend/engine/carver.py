"""Carver: extracts byte ranges from the image and writes them as RecoveredFiles."""

import hashlib
import uuid
from pathlib import Path

from .models import (
    Candidate, FileType, Hit, RecoveredFile, ScanConfig,
    VALID, TRUNCATED, REJECTED, SIZE_GUESSED,
)
from .endfinders import END_FINDERS
from .validators import VALIDATORS
from .types import CARVER_DEFAULT

IDENTIFIERS: dict[str, object] = {}


def _read_range(f, start: int, end: int) -> bytes:
    f.seek(start)
    return f.read(end - start)


def build_candidate(f, hit: Hit, ftype: FileType, file_size: int, config: ScanConfig) -> Candidate:
    limit = min(hit.offset + config.max_file_size, file_size)
    result = END_FINDERS[ftype.id](f, hit.offset, limit)
    data = _read_range(f, hit.offset, result.end)
    status, note = VALIDATORS[ftype.id](data)

    if status == REJECTED:
        file_type = CARVER_DEFAULT.get(ftype.id, ftype.id)
    else:
        if not result.found and status in (VALID, TRUNCATED):
            status = SIZE_GUESSED

        identifier = IDENTIFIERS.get(ftype.id)
        if identifier is not None:
            identified = identifier(data)
            file_type = identified if identified is not None else CARVER_DEFAULT.get(ftype.id, ftype.id)
        else:
            file_type = CARVER_DEFAULT.get(ftype.id, ftype.id)

    return Candidate(
        file_type=file_type,
        start_offset=hit.offset,
        end_offset=result.end,
        status=status,
        note=note,
        header_length=ftype.header_length,
    )


def carve_candidate(image_path, candidate: Candidate, out_dir) -> RecoveredFile:
    image_path = Path(image_path)
    out_dir = Path(out_dir)

    if candidate.size_bytes <= 0:
        raise ValueError(f"candidate size_bytes must be > 0, got {candidate.size_bytes}")

    image_size = image_path.stat().st_size
    if candidate.end_offset > image_size:
        raise ValueError(
            f"candidate range [{candidate.start_offset}:{candidate.end_offset}] "
            f"extends past image size {image_size}"
        )

    dest = out_dir / (uuid.uuid4().hex + ".bin")

    sha256 = hashlib.sha256()
    sha512 = hashlib.sha512()
    total = 0
    chunk = 1 << 20

    with open(image_path, "rb") as src, open(dest, "xb") as dst:
        src.seek(candidate.start_offset)
        remaining = candidate.size_bytes
        while remaining > 0:
            piece = src.read(min(chunk, remaining))
            if not piece:
                break
            dst.write(piece)
            sha256.update(piece)
            sha512.update(piece)
            total += len(piece)
            remaining -= len(piece)

    return RecoveredFile(
        path=dest,
        size_bytes=total,
        sha256=sha256.hexdigest(),
        sha512=sha512.hexdigest(),
    )
