"""Walker for ISO Base Media File Format (MP4, MOV) containers.
A file is a sequence of boxes: 4-byte big-endian size, 4-byte type, then body.
Size 1 means a 64-bit size follows the type; size 0 means the box runs to the
end of the data. A valid media file contains an ftyp box first and a
moov box somewhere before the end.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS
from .carver import IDENTIFIERS

_FTYP = b"ftyp"
_MOOV = b"moov"
_MAX_FTYP_SIZE = 1024


def _plausible_kind(kind: bytes) -> bool:
    return all(0x20 <= b <= 0x7E or b == 0xA9 for b in kind)


def walk_iso_bmff(data: bytes) -> Walk:
    pos = 0
    seen: list[bytes] = []
    stopped_at_implausible = False
    open_ended = False
    first = True

    while pos + 8 <= len(data):
        size = struct.unpack_from(">I", data, pos)[0]
        kind = data[pos + 4:pos + 8]
        header = 8

        if first and kind != _FTYP:
            return Walk(None, REJECTED, "first ISO BMFF box is not ftyp")

        if size == 1:
            if pos + 16 > len(data):
                return Walk(None, TRUNCATED, "64-bit box size cut off")
            size = struct.unpack_from(">Q", data, pos + 8)[0]
            header = 16

        if first:
            if not 16 <= size <= _MAX_FTYP_SIZE:
                return Walk(None, REJECTED, f"ftyp box size {size} outside [16, 1024]")

        if not _plausible_kind(kind):
            stopped_at_implausible = True
            break

        if size == 0:
            pos = len(data)
            open_ended = True
            break

        if size < header:
            return Walk(pos, CORRUPT, f"box size {size} is smaller than its header")

        if pos + size > len(data):
            return Walk(None, TRUNCATED, f"box {kind!r} runs past the data")

        seen.append(kind)
        first = False
        pos += size

    if _MOOV not in seen:
        return Walk(None, TRUNCATED, "no moov box")

    return Walk(pos, VALID, certain=stopped_at_implausible and not open_ended)


def identify_iso_bmff(data: bytes) -> str | None:
    if len(data) < 12:
        return None
    return "mov" if data[8:12] == b"qt  " else "mp4"


END_FINDERS["iso_bmff"] = finder_from_walker(walk_iso_bmff)
VALIDATORS["iso_bmff"] = validator_from_walker(walk_iso_bmff)
IDENTIFIERS["iso_bmff"] = identify_iso_bmff
