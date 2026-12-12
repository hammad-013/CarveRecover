"""Walker for gzip-compressed streams.
"""

import zlib

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_MAGIC = b"\x1f\x8b\x08"
_FEED = 64 * 1024
_STEP = 1 << 20


def walk_gzip(data: bytes, max_output: int = 64 * 1024 * 1024) -> Walk:

    if not data.startswith(_MAGIC):
        return Walk(None, REJECTED, "bad gzip magic")

    if len(data) < 18:
        return Walk(None, TRUNCATED, "gzip header cut off")

    flags = data[3]
    if flags & 0xE0:
        return Walk(None, REJECTED, f"reserved gzip flag bits set: {flags:#04x}")

    decompressor = zlib.decompressobj(31)
    output = 0
    fed = 0
    pos = 0

    try:
        while pos < len(data):
            piece = data[pos:pos + _FEED]
            pos += len(piece)
            fed += len(piece)

            chunk = decompressor.decompress(piece, _STEP)
            output += len(chunk)
            if output > max_output:
                return Walk(None, CORRUPT, "output too large (possible decompression bomb)")

            while decompressor.unconsumed_tail:
                chunk = decompressor.decompress(decompressor.unconsumed_tail, _STEP)
                output += len(chunk)
                if output > max_output:
                    return Walk(None, CORRUPT, "output too large (possible decompression bomb)")

            if decompressor.eof:
                break
    except zlib.error as exc:
        if output == 0:
            return Walk(None, REJECTED, f"invalid gzip stream: {exc}")
        return Walk(None, CORRUPT, f"gzip stream breaks after {output} decoded bytes: {exc}")

    if decompressor.eof:
        end = fed - len(decompressor.unused_data)
        return Walk(end, VALID)

    return Walk(None, TRUNCATED, "gzip stream ended before end-of-stream marker")


END_FINDERS["gzip"] = finder_from_walker(walk_gzip)
VALIDATORS["gzip"] = validator_from_walker(walk_gzip)
