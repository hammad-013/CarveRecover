"""Scans a binary image for magic-byte signatures and returns a list of Hits."""

from pathlib import Path
from typing import Callable

from .models import FileType, Hit
from .registry import longest_magic


def find_headers(
    path: str | Path,
    types: list[FileType],
    chunk_size: int,
    sector_aligned: bool,
    progress: Callable[[int], None] | None = None,
) -> list[Hit]:
    """Scan *path* for all magic-byte signatures in *types*, returning sorted Hits.

    Algorithm (7 steps):
    1. Initialise longest-magic length, tail carry-over buffer, and file position.
    2. Each iteration: prepend tail to the new chunk; compute absolute base offset.
    3. Slide through buf with buf.find(magic, i), advancing i by 1 each miss.
    4. Skip hits whose absolute position falls entirely inside the previous tail
       (they were already reported last iteration).
    5. Compute start = base + i - magic_offset; discard if start < 0.
    6. If sector_aligned, keep only hits where start % 512 == 0.
    7. Advance tail; guard: when longest == 1, -(longest-1) == -0 returns the
       whole buffer, so we explicitly set tail to b"" in that case.
    """
    hits: list[Hit] = []

    if not types:
        return hits

    # Step 1 — setup
    longest = longest_magic(types)
    tail = b""
    pos = 0  # file position of the first byte NOT yet read (i.e. next read starts here)

    with open(path, "rb") as fh:
        while True:
            raw = fh.read(chunk_size)
            if not raw:
                break

            # Step 2 — prepend tail; compute base offset
            buf = tail + raw
            base = pos - len(tail)

            for ftype in types:
                magic = ftype.magic
                i = 0
                while True:
                    i = buf.find(magic, i)
                    if i == -1:
                        break

                    # Step 4 — skip if the match is fully inside the previous tail
                    # (already reported in the previous iteration)
                    if i + len(magic) <= len(tail):
                        i += 1
                        continue

                    # Step 5 — absolute start offset
                    start = base + i - ftype.magic_offset
                    if start < 0:
                        i += 1
                        continue

                    # Step 6 — sector-alignment filter
                    if sector_aligned and start % 512 != 0:
                        i += 1
                        continue

                    hits.append(Hit(ftype.id, start))
                    i += 1

            pos += len(raw)

            if progress is not None:
                progress(pos)

            # Step 7 — keep tail for next iteration; guard against -(0) == whole buffer
            # slice with -(longest-1): when longest==1, -(0) returns the whole buffer,
            # which would cause duplicates. Guarded below.
            if longest - 1 == 0:
                tail = b""
            else:
                tail = buf[-(longest - 1):]

    hits.sort(key=lambda h: h.offset)
    return hits
