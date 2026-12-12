"""Walker for OLE2 compound documents (DOC, XLS).
The header points at a DIFAT array, which points at FAT sectors. The FAT maps
every sector number to its successor. The last non-free FAT entry gives the
number of sectors occupied by the container; the directory chain then names
the streams, which decide whether this is a Word document or an Excel book.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS
from .carver import IDENTIFIERS

_MAGIC = bytes.fromhex("d0cf11e0a1b11ae1")
_FREE = 0xFFFFFFFF
_EOC = 0xFFFFFFFE
_FAT_SECTOR = 0xFFFFFFFD
_DIFAT_SECTOR = 0xFFFFFFFC
_DOC_STREAM = "WordDocument"
_XLS_STREAMS = ("Workbook", "Book")


def ole2_parse(data: bytes) -> tuple[str, int | None, list[str]]:
    if len(data) < 8 or data[:8] != _MAGIC:
        return REJECTED, None, []

    if len(data) < 512:
        return TRUNCATED, None, []

    major = struct.unpack_from("<H", data, 26)[0]
    byte_order = struct.unpack_from("<H", data, 28)[0]
    sector_shift = struct.unpack_from("<H", data, 30)[0]
    fat_count = struct.unpack_from("<I", data, 44)[0]
    first_dir = struct.unpack_from("<I", data, 48)[0]

    if major not in (3, 4) or byte_order != 0xFFFE or sector_shift not in (9, 12) or fat_count == 0:
        return REJECTED, None, []

    sector_size = 1 << sector_shift

    if fat_count > 109:
        return CORRUPT, None, []

    fat_sectors = [struct.unpack_from("<I", data, 76 + 4 * i)[0] for i in range(fat_count)]
    fat_entries: list[int] = []
    entries_per_sector = sector_size // 4
    for sector in fat_sectors:
        offset = (sector + 1) * sector_size
        if offset + sector_size > len(data):
            return TRUNCATED, None, []
        fat_entries.extend(struct.unpack_from(f"<{entries_per_sector}I", data, offset))

    max_used = -1
    for index, value in enumerate(fat_entries):
        if value != _FREE:
            max_used = index

    if max_used < 0:
        return CORRUPT, None, []

    end = (max_used + 2) * sector_size
    if len(data) < end:
        return TRUNCATED, None, []

    streams: list[str] = []
    sector = first_dir
    visited: set[int] = set()
    root_seen = False
    first_block = True

    while True:
        if sector in visited or sector >= len(fat_entries):
            return CORRUPT, end, streams
        visited.add(sector)

        offset = (sector + 1) * sector_size
        if offset + sector_size > len(data):
            return TRUNCATED, None, streams

        block = data[offset:offset + sector_size]
        for index in range(sector_size // 128):
            entry = block[index * 128:(index + 1) * 128]
            name_len = struct.unpack_from("<H", entry, 64)[0]
            kind = entry[66]

            if first_block and index == 0:
                if kind != 5:
                    return CORRUPT, end, streams
                root_seen = True

            if kind == 2:
                raw_name = entry[:max(0, min(64, name_len - 2))]
                streams.append(raw_name.decode("utf-16-le", errors="ignore"))

        first_block = False
        next_sector = fat_entries[sector]
        if next_sector in (_EOC, _FREE):
            break
        sector = next_sector

    if not root_seen:
        return CORRUPT, end, streams

    return VALID, end, streams


def walk_ole2(data: bytes) -> Walk:
    status, end, streams = ole2_parse(data)

    if status == VALID and _DOC_STREAM not in streams and not any(s in streams for s in _XLS_STREAMS):
        return Walk(end, REJECTED, "OLE2 container, not DOC or XLS")

    note = ""
    if status == CORRUPT and end is None and len(data) >= 48:
        fat_count = struct.unpack_from("<I", data, 44)[0]
        if fat_count > 109:
            note = "DIFAT chain not supported"

    return Walk(end, status, note)


def identify_ole2(data: bytes) -> str | None:
    status, _end, streams = ole2_parse(data)
    if status != VALID:
        return None
    if _DOC_STREAM in streams:
        return "doc"
    if any(s in streams for s in _XLS_STREAMS):
        return "xls"
    return None


END_FINDERS["ole2"] = finder_from_walker(walk_ole2)
VALIDATORS["ole2"] = validator_from_walker(walk_ole2)
IDENTIFIERS["ole2"] = identify_ole2
