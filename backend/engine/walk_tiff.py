"""Walker for TIFF images, both byte orders.
An IFD holds a count, fixed-size entries, and a pointer to the next IFD. Entry
values longer than 4 bytes live at an offset elsewhere in the file. The end is
the furthest of: every IFD, every out-of-line value, and every strip/tile
offset+byte-count pair.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

TYPE_SIZE = {
    1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4,
    10: 8, 11: 4, 12: 8, 13: 4, 16: 8, 17: 8, 18: 8,
}

_STRIP_PAIRS = ((273, 279), (324, 325))
_VALUE_FORMATS = {1: "B", 3: "H", 4: "I"}


def _tag_values(data, endian, typ, count, total, entry, value_offset):
    fmt = _VALUE_FORMATS.get(typ)
    if fmt is None or count == 0:
        return []

    if total <= 4:
        raw = data[entry + 8:entry + 8 + total]
    else:
        raw = data[value_offset:value_offset + total]

    size = struct.calcsize(fmt)
    if len(raw) < count * size:
        return []
    return list(struct.unpack(endian + fmt * count, raw[:count * size]))


def walk_tiff(data: bytes) -> Walk:
    if len(data) < 2 or data[:2] not in (b"II", b"MM"):
        return Walk(None, REJECTED, "bad TIFF byte-order magic")

    endian = "<" if data[:2] == b"II" else ">"

    if len(data) < 4 or struct.unpack_from(endian + "H", data, 2)[0] != 42:
        return Walk(None, REJECTED, "TIFF magic number is not 42")

    if len(data) < 8:
        return Walk(None, TRUNCATED, "TIFF header cut off")

    ifd = struct.unpack_from(endian + "I", data, 4)[0]
    if ifd < 8:
        return Walk(None, REJECTED, f"first IFD offset {ifd} is below 8")

    end = 0
    visited: set[int] = set()
    first_ifd = True

    while ifd:
        if ifd in visited:
            return Walk(end, CORRUPT, f"IFD loop at offset {ifd}")
        if len(visited) >= 16:
            return Walk(end, CORRUPT, "more than 16 IFDs")
        visited.add(ifd)

        if ifd + 2 > len(data):
            return Walk(None, TRUNCATED, "IFD count cut off")

        count = struct.unpack_from(endian + "H", data, ifd)[0]
        if count == 0 or count > 4096:
            return Walk(ifd, CORRUPT, f"IFD entry count {count} outside [1, 4096]")

        ifd_end = ifd + 2 + 12 * count + 4
        if ifd_end > len(data):
            return Walk(None, TRUNCATED, "IFD entries cut off")
        end = max(end, ifd_end)

        tags: set[int] = set()
        strip_offsets = {}
        strip_counts = {}

        for i in range(count):
            entry = ifd + 2 + 12 * i
            tag, typ, value_count = struct.unpack_from(endian + "HHI", data, entry)
            tags.add(tag)

            type_size = TYPE_SIZE.get(typ)
            if type_size is None:
                return Walk(end, CORRUPT, f"unknown TIFF field type {typ}")

            total = type_size * value_count
            value_offset = struct.unpack_from(endian + "I", data, entry + 8)[0]

            if total > 4:
                if value_offset + total > len(data):
                    return Walk(None, TRUNCATED, f"value for tag {tag} runs past the data")
                end = max(end, value_offset + total)

            for tag_offset, tag_count in _STRIP_PAIRS:
                if tag == tag_offset:
                    strip_offsets[tag] = _tag_values(
                        data, endian, typ, value_count, total, entry, value_offset)
                elif tag == tag_count:
                    strip_counts[tag] = _tag_values(
                        data, endian, typ, value_count, total, entry, value_offset)

        if first_ifd and not {256, 257}.issubset(tags):
            return Walk(end, CORRUPT, "first IFD is missing width or height")
        first_ifd = False

        for offset_tag, count_tag in _STRIP_PAIRS:
            offsets = strip_offsets.get(offset_tag, [])
            counts = strip_counts.get(count_tag, [])
            for offset, size in zip(offsets, counts):
                end = max(end, offset + size)

        ifd = struct.unpack_from(endian + "I", data, ifd + 2 + 12 * count)[0]

    if end > len(data):
        return Walk(None, TRUNCATED, f"TIFF ends at {end}, data is {len(data)} bytes")

    return Walk(end, VALID)


END_FINDERS["tiff_le"] = finder_from_walker(walk_tiff)
VALIDATORS["tiff_le"] = validator_from_walker(walk_tiff)
END_FINDERS["tiff_be"] = finder_from_walker(walk_tiff)
VALIDATORS["tiff_be"] = validator_from_walker(walk_tiff)
