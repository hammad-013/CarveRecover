"""Walker for 7-Zip archive files.

Start header layout (32 bytes total):
  bytes  0– 5  magic (37 7a bc af 27 1c)
  bytes  6– 7  version
  bytes  8–11  StartHeaderCRC  — LE CRC-32 of bytes 12–31
  bytes 12–19  NextHeaderOffset  — LE uint64, offset from byte 32
  bytes 20–27  NextHeaderSize    — LE uint64
  bytes 28–31  NextHeaderCRC     — LE CRC-32 of the next-header block
only headers are CRC-checked. Packed data streams are not validated.
"""

import struct
import zlib

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_MAGIC = bytes.fromhex("377abcaf271c")


def walk_7z(data: bytes) -> Walk:

    if len(data) < 6 or data[:6] != _MAGIC:
        return Walk(None, REJECTED, "bad 7z magic")

    if len(data) < 32:
        return Walk(None, TRUNCATED, "7z start header cut off")

    stored_start_crc = struct.unpack("<I", data[8:12])[0]
    computed_start_crc = zlib.crc32(data[12:32]) & 0xFFFFFFFF
    if stored_start_crc != computed_start_crc:
        return Walk(None, REJECTED, "StartHeaderCRC mismatch")

    offset = struct.unpack("<Q", data[12:20])[0]
    size   = struct.unpack("<Q", data[20:28])[0]
    next_crc = struct.unpack("<I", data[28:32])[0]

    end = 32 + offset + size
    if end > 2 ** 40:
        return Walk(None, REJECTED, f"declared end {end} exceeds 1 TiB sanity limit")

    if len(data) < end:
        return Walk(None, TRUNCATED, f"data shorter than declared end ({len(data)} < {end})")

    computed_next_crc = zlib.crc32(data[32 + offset:end]) & 0xFFFFFFFF
    if next_crc != computed_next_crc:
        return Walk(end, CORRUPT, "NextHeaderCRC mismatch")

    return Walk(end, VALID)


END_FINDERS["7z"] = finder_from_walker(walk_7z)
VALIDATORS["7z"]  = validator_from_walker(walk_7z)
