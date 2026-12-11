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

    hits: list[Hit] = []

    if not types:
        return hits

    longest = longest_magic(types)
    tail = b""
    pos = 0  

    with open(path, "rb") as fh:
        while True:
            raw = fh.read(chunk_size)
            if not raw:
                break

            buf = tail + raw
            base = pos - len(tail)

            for ftype in types:
                magic = ftype.magic
                i = 0
                while True:
                    i = buf.find(magic, i)
                    if i == -1:
                        break

                    if i + len(magic) <= len(tail):
                        i += 1
                        continue

                    start = base + i - ftype.magic_offset
                    if start < 0:
                        i += 1
                        continue

                    if sector_aligned and start % 512 != 0:
                        i += 1
                        continue

                    hits.append(Hit(ftype.id, start))
                    i += 1

            pos += len(raw)

            if progress is not None:
                progress(pos)

            if longest - 1 == 0:
                tail = b""
            else:
                tail = buf[-(longest - 1):]

    hits.sort(key=lambda h: h.offset)
    return hits
