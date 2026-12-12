"""Walker for Ogg container streams.
Every page has a 27-byte header plus a lacing table that says how many bytes
the page carries. Pages are chained until the end-of-stream flag (0x04) is set.
Each page has an Ogg CRC-32 over the page with its checksum field zeroed.
"""

import struct

from .crc import ogg_crc
from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_MAGIC = b"OggS"
_BOS = 0x02
_EOS = 0x04


def walk_ogg(data: bytes) -> Walk:
    pos = 0
    first = True
    bad_crc = False

    while pos < len(data):
        if pos + 27 > len(data):
            return Walk(None, TRUNCATED, "Ogg page header cut off")

        header_bad = data[pos:pos + 4] != _MAGIC or data[pos + 4] != 0
        if first:
            if header_bad or not (data[pos + 5] & _BOS):
                return Walk(None, REJECTED, "first Ogg page is not a valid beginning-of-stream page")
        elif header_bad:
            return Walk(None, CORRUPT, f"bad Ogg page header at offset {pos}")

        segment_count = data[pos + 26]
        header_end = pos + 27 + segment_count
        if header_end > len(data):
            return Walk(None, TRUNCATED, "Ogg lacing table cut off")

        page_end = header_end + sum(data[pos + 27:header_end])
        if page_end > len(data):
            return Walk(None, TRUNCATED, "Ogg page body cut off")

        page = bytearray(data[pos:page_end])
        stored_crc = struct.unpack_from("<I", page, 22)[0]
        page[22:26] = b"\x00\x00\x00\x00"
        if ogg_crc(bytes(page)) != stored_crc:
            bad_crc = True

        if data[pos + 5] & _EOS:
            if bad_crc:
                return Walk(page_end, CORRUPT, "Ogg page CRC mismatch")
            return Walk(page_end, VALID)

        pos = page_end
        first = False

    return Walk(None, TRUNCATED, "end-of-stream Ogg page not found")


END_FINDERS["ogg"] = finder_from_walker(walk_ogg)
VALIDATORS["ogg"] = validator_from_walker(walk_ogg)
