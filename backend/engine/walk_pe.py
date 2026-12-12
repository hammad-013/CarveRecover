"""Walker for Windows PE executables.
The DOS stub points at the PE signature with e_lfanew. The COFF header follows,
then the optional header, then the section table. The file ends at the furthest
raw section byte.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_PE_SIG = b"PE\x00\x00"


def walk_pe(data: bytes) -> Walk:
    if len(data) < 2 or data[:2] != b"MZ":
        return Walk(None, REJECTED, "bad DOS MZ magic")

    if len(data) < 64:
        return Walk(None, TRUNCATED, "DOS header cut off")

    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    if e_lfanew < 64 or e_lfanew > 4096:
        return Walk(None, REJECTED, f"e_lfanew {e_lfanew} outside [64, 4096]")

    if e_lfanew + 24 > len(data):
        return Walk(None, TRUNCATED, "PE signature or COFF header cut off")

    if data[e_lfanew:e_lfanew + 4] != _PE_SIG:
        return Walk(None, REJECTED, "missing PE signature")

    section_count = struct.unpack_from("<H", data, e_lfanew + 6)[0]
    if section_count == 0 or section_count > 96:
        return Walk(None, REJECTED, f"invalid section count {section_count}")

    optional_size = struct.unpack_from("<H", data, e_lfanew + 20)[0]
    table = e_lfanew + 24 + optional_size
    table_end = table + 40 * section_count
    if table_end > len(data):
        return Walk(None, TRUNCATED, "section table cut off")

    max_end = 0
    for i in range(section_count):
        entry = table + 40 * i
        raw_size = struct.unpack_from("<I", data, entry + 16)[0]
        raw_ptr = struct.unpack_from("<I", data, entry + 20)[0]
        if raw_size > 0:
            max_end = max(max_end, raw_ptr + raw_size)

    if max_end == 0:
        return Walk(None, CORRUPT, "no section carries raw data; size unknown")

    if max_end > len(data):
        return Walk(None, TRUNCATED, f"section data ends at {max_end}, data is {len(data)} bytes")

    return Walk(max_end, VALID)


END_FINDERS["pe"] = finder_from_walker(walk_pe)
VALIDATORS["pe"] = validator_from_walker(walk_pe)
