"""Walker for ELF executables and shared objects.
The file ends after the section-header table: e_shoff + e_shentsize * e_shnum.
Class (32/64-bit) and byte order select the offsets that hold those fields.
section contents are not checksummed; only the header and table bounds are checked.
"""

import struct

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_MAGIC = b"\x7fELF"


def walk_elf(data: bytes) -> Walk:

    if len(data) < 4 or data[:4] != _MAGIC:
        return Walk(None, REJECTED, "bad ELF magic")

    if len(data) < 16:
        return Walk(None, TRUNCATED, "ELF identification cut off")

    elf_class = data[4]
    byte_order = data[5]
    version = data[6]

    if elf_class not in (1, 2):
        return Walk(None, REJECTED, f"unknown ELF class {elf_class}")
    if byte_order not in (1, 2):
        return Walk(None, REJECTED, f"unknown ELF byte order {byte_order}")
    if version != 1:
        return Walk(None, REJECTED, f"unknown ELF version {version}")

    endian = "<" if byte_order == 1 else ">"

    if elf_class == 1:
        ehsize_off, shoff_off, shentsize_off, shnum_off = 0x28, 0x20, 0x2E, 0x30
        header_size, expected_ehsize, expected_shentsize = 52, 52, 40
        shoff_fmt = endian + "I"
    else:
        ehsize_off, shoff_off, shentsize_off, shnum_off = 0x34, 0x28, 0x3A, 0x3C
        header_size, expected_ehsize, expected_shentsize = 64, 64, 64
        shoff_fmt = endian + "Q"

    if len(data) < header_size:
        return Walk(None, TRUNCATED, "ELF header cut off")

    e_ehsize = struct.unpack_from(endian + "H", data, ehsize_off)[0]
    if e_ehsize != expected_ehsize:
        return Walk(None, CORRUPT, f"e_ehsize is {e_ehsize}, expected {expected_ehsize}")

    e_shoff = struct.unpack_from(shoff_fmt, data, shoff_off)[0]
    e_shentsize = struct.unpack_from(endian + "H", data, shentsize_off)[0]
    e_shnum = struct.unpack_from(endian + "H", data, shnum_off)[0]

    if e_shoff == 0 or e_shnum == 0:
        return Walk(None, CORRUPT, "no section header table; size unknown")

    if e_shentsize != expected_shentsize or e_shoff < header_size:
        return Walk(None, CORRUPT, "invalid section header table geometry")

    end = e_shoff + e_shentsize * e_shnum
    if len(data) < end:
        return Walk(None, TRUNCATED, f"section table ends at {end}, data is {len(data)} bytes")

    return Walk(end, VALID)


END_FINDERS["elf"] = finder_from_walker(walk_elf)
VALIDATORS["elf"] = validator_from_walker(walk_elf)
