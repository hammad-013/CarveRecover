"""Walker for SQLite database files.
The page size and page count in the header give the exact file size. Header
versions, text encoding and the first b-tree page type are sanity checked.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_MAGIC = b"SQLite format 3\x00"


def walk_sqlite(data: bytes) -> Walk:
    if len(data) < 16 or data[:16] != _MAGIC:
        return Walk(None, REJECTED, "bad SQLite magic")

    if len(data) < 100:
        return Walk(None, TRUNCATED, "SQLite header cut off")

    page_size_raw = struct.unpack(">H", data[16:18])[0]
    page_size = 65536 if page_size_raw == 1 else page_size_raw

    if page_size < 512 or page_size > 65536 or (page_size & (page_size - 1)) != 0:
        return Walk(None, REJECTED, f"page size {page_size} is not a power of two in [512, 65536]")

    write_version = data[18]
    read_version  = data[19]
    if write_version not in (1, 2) or read_version not in (1, 2):
        return Walk(None, CORRUPT, f"unsupported file versions write={write_version} read={read_version}")

    text_enc = struct.unpack(">I", data[56:60])[0]
    if text_enc not in (1, 2, 3):
        return Walk(None, CORRUPT, f"invalid text encoding {text_enc}")

    if len(data) > 100 and data[100] not in (2, 5, 10, 13):
        return Walk(None, CORRUPT, f"unexpected b-tree type byte {data[100]}")

    change_counter = struct.unpack(">I", data[24:28])[0]
    page_count     = struct.unpack(">I", data[28:32])[0]
    version_valid  = struct.unpack(">I", data[92:96])[0]

    if page_count == 0:
        return Walk(None, CORRUPT, "page count is 0")

    if change_counter != version_valid:
        return Walk(None, CORRUPT, "change counter != version-valid-for; page count is stale")

    end = page_size * page_count

    if len(data) < end:
        return Walk(None, TRUNCATED, f"data shorter than declared size ({len(data)} < {end})")

    return Walk(end, VALID)


END_FINDERS["sqlite"] = finder_from_walker(walk_sqlite)
VALIDATORS["sqlite"]  = validator_from_walker(walk_sqlite)
