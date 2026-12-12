"""Walker for Standard MIDI files.
MThd declares the number of MTrk chunks; each track's length is in its own
header and each track ends with FF 2F 00 (end-of-track). The file ends after
the last declared track.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_MAGIC = b"MThd"
_TRACK = b"MTrk"
_END_OF_TRACK = b"\xff\x2f\x00"


def walk_midi(data: bytes) -> Walk:
    if len(data) < 4 or data[:4] != _MAGIC:
        return Walk(None, REJECTED, "bad MIDI header magic")

    if len(data) < 14:
        return Walk(None, TRUNCATED, "MIDI header cut off")

    header_len = struct.unpack_from(">I", data, 4)[0]
    fmt = struct.unpack_from(">H", data, 8)[0]
    track_count = struct.unpack_from(">H", data, 10)[0]
    division = struct.unpack_from(">H", data, 12)[0]

    if header_len != 6 or fmt not in (0, 1, 2) or track_count == 0 or track_count > 256:
        return Walk(None, REJECTED, "invalid MIDI header fields")

    if fmt == 0 and track_count > 1:
        return Walk(None, CORRUPT, "format 0 MIDI must contain exactly one track")
    if division == 0:
        return Walk(None, CORRUPT, "MIDI division is 0")

    pos = 14
    for _ in range(track_count):
        if pos + 8 > len(data):
            return Walk(None, TRUNCATED, "track header cut off")

        if data[pos:pos + 4] != _TRACK:
            return Walk(None, CORRUPT, f"expected MTrk at offset {pos}")

        length = struct.unpack_from(">I", data, pos + 4)[0]
        track_end = pos + 8 + length
        if track_end > len(data):
            return Walk(None, TRUNCATED, "track body cut off")

        if data[track_end - 3:track_end] != _END_OF_TRACK:
            return Walk(track_end, CORRUPT, "track does not end with FF 2F 00")

        pos = track_end

    return Walk(pos, VALID)


END_FINDERS["midi"] = finder_from_walker(walk_midi)
VALIDATORS["midi"] = validator_from_walker(walk_midi)
