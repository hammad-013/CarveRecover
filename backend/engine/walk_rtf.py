"""Walker for Rich Text Format documents.
RTF is a brace-delimited text format; backslash escapes the next byte, so
``\\{`` and ``\\}`` are literal braces rather than group delimiters.
"""

from .models import Walk, VALID, CORRUPT, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

_MAGIC = b"{\\rtf1"
_HEADER_FOLLOW = b"\\ \r\n{"


def walk_rtf(data: bytes) -> Walk:
    if not data.startswith(_MAGIC):
        return Walk(None, REJECTED, "bad RTF header")

    if len(data) > len(_MAGIC) and data[len(_MAGIC)] not in _HEADER_FOLLOW:
        return Walk(None, REJECTED, "RTF header is not followed by a control word, whitespace or group")

    depth = 0
    i = 0
    while i < len(data):
        byte = data[i]

        if byte == 0:
            return Walk(i, CORRUPT, "NUL byte inside RTF text")

        if byte == 0x5C:  # backslash escapes the next byte
            if i + 1 >= len(data):
                return Walk(None, TRUNCATED, "escape at end of data")
            i += 2
            continue

        if byte == 0x7B:  # {
            depth += 1
        elif byte == 0x7D:  # }
            depth -= 1
            if depth < 0:
                return Walk(i, CORRUPT, "unbalanced closing brace")
            if depth == 0:
                return Walk(i + 1, VALID)

        i += 1

    return Walk(None, TRUNCATED, "closing brace not found")


END_FINDERS["rtf"] = finder_from_walker(walk_rtf)
VALIDATORS["rtf"] = validator_from_walker(walk_rtf)
