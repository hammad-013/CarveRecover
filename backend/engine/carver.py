"""Carver: extracts byte ranges from the image and writes them as RecoveredFiles."""

import hashlib
import uuid
from pathlib import Path

from .models import (
    Candidate, FileType, Hit, RecoveredFile, ScanConfig,
    REJECTED, SIZE_GUESSED,
)
from .endfinders import END_FINDERS
from .validators import VALIDATORS



def _read_range(f, start: int, end: int) -> bytes:
    """Seek to *start* and read exactly end-start bytes."""
    f.seek(start)
    return f.read(end - start)


def build_candidate(f, hit: Hit, ftype: FileType, file_size: int, config: ScanConfig) -> Candidate:
    """Build a Candidate by running the end-finder and validator for *hit*.

    Steps:
    1. Compute limit = min(hit.offset + config.max_file_size, file_size).
    2. Call END_FINDERS[ftype.id] to locate the end of the file.
    3. Read the byte range from the image.
    4. Call VALIDATORS[ftype.id] to get (status, note).
    5. Combine status and end-found flag per the resolution table.
    """
    # Step 1
    limit = min(hit.offset + config.max_file_size, file_size)

    # Step 2
    result = END_FINDERS[ftype.id](f, hit.offset, limit)

    # Step 3
    data = _read_range(f, hit.offset, result.end)

    # Step 4
    status, note = VALIDATORS[ftype.id](data)

    # Step 5 
    if status == REJECTED:
        pass  
    elif not result.found:
        status = SIZE_GUESSED

    return Candidate(
        file_type=ftype.id,
        start_offset=hit.offset,
        end_offset=result.end,
        status=status,
        note=note,
        header_length=ftype.header_length,
    )


# ---------------------------------------------------------------------------
# carve_candidate
# ---------------------------------------------------------------------------

# Never trust a filename from the image. Use a random name and open with 'xb'
# so an existing file cannot be overwritten.
def carve_candidate(image_path, candidate: Candidate, out_dir) -> RecoveredFile:
    """Extract the candidate's byte range from *image_path* into *out_dir*.

    - Opens the image read-only.
    - Generates a random UUID hex name; never uses anything from the image.
    - Opens the destination with 'xb' (exclusive create) — raises if it exists.
    - Copies in 1 MiB pieces, updating sha256 and sha512 hashers per piece.
    - Raises ValueError if size_bytes <= 0 or the range extends past the image.
    """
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
    chunk = 1 << 20  # 1 MiB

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
