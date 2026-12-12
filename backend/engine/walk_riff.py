"""Walker for RIFF-based files: WAV, AVI, WebP.
Chunks are followed by their declared sizes so the container's own size field
bounds the file.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS
from .carver import IDENTIFIERS


_VALID_FORMS = {b"WAVE", b"WEBP", b"AVI "}
_VP8_CHUNKS  = {b"VP8 ", b"VP8L", b"VP8X"}


def walk_riff(data: bytes) -> Walk:
    if len(data) < 4 or data[:4] != b"RIFF":
        return Walk(None, REJECTED, "not a RIFF file")

    if len(data) < 12:
        return Walk(None, TRUNCATED, "RIFF header cut off")

    form = data[8:12]
    if form not in _VALID_FORMS:
        return Walk(None, REJECTED, f"unknown RIFF form type {form!r}")

    riff_size = struct.unpack("<I", data[4:8])[0]
    total = 8 + riff_size

    if total < 20:
        return Walk(None, REJECTED, "RIFF total size too small")

    if len(data) < total:
        return Walk(None, TRUNCATED, "data shorter than declared RIFF size")

    pos = 12
    found_fmt  = False
    first_chunk_id   = None
    first_chunk_body = None

    while pos < total:
        if pos + 8 > total:
            return Walk(total, CORRUPT, "chunk header overruns container")

        cid  = data[pos:pos + 4]
        csz  = struct.unpack("<I", data[pos + 4:pos + 8])[0]
        padded = csz + (csz % 2)
        chunk_end = pos + 8 + padded

        if chunk_end > total:
            return Walk(total, CORRUPT, f"chunk {cid!r} overruns container")

        if chunk_end > len(data):
            return Walk(None, TRUNCATED, f"chunk {cid!r} body cut off")

        body = data[pos + 8:pos + 8 + csz]

        if first_chunk_id is None:
            first_chunk_id   = cid
            first_chunk_body = body

        if form == b"WAVE" and cid == b"fmt ":
            found_fmt = True

        pos = chunk_end

    if form == b"WAVE" and not found_fmt:
        return Walk(total, CORRUPT, "WAVE missing fmt chunk")

    if form == b"WEBP":
        if first_chunk_id not in _VP8_CHUNKS:
            return Walk(total, CORRUPT, f"WebP first chunk must be VP8/VP8L/VP8X, got {first_chunk_id!r}")

    if form == b"AVI ":
        if first_chunk_id != b"LIST" or first_chunk_body[:4] != b"hdrl":
            return Walk(total, CORRUPT, "AVI first chunk must be LIST with hdrl")

    return Walk(total, VALID)


def identify_riff(data: bytes) -> str | None:
    if len(data) < 12:
        return None
    form = data[8:12]
    return {b"WAVE": "wav", b"AVI ": "avi", b"WEBP": "webp"}.get(form)


END_FINDERS["riff"]  = finder_from_walker(walk_riff)
VALIDATORS["riff"]   = validator_from_walker(walk_riff)
IDENTIFIERS["riff"]  = identify_riff
