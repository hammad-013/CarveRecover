"""End-of-file finders: given a file handle and a start offset, return an EndResult."""

import struct
from .models import EndResult


def _skip_sub_blocks(f, pos: int, limit: int) -> int:
    while pos < limit:
        f.seek(pos)
        raw = f.read(1)
        if not raw:
            return -1
        length = raw[0]
        pos += 1
        if length == 0:
            return pos
        pos += length
    return -1


def walk_gif_blocks(f, pos: int, limit: int):
    while pos < limit:
        f.seek(pos)
        byte = f.read(1)
        if not byte:
            return pos, "truncated"
        b = byte[0]

        if b == 0x3b:
            return pos + 1, "ok"

        elif b == 0x21:
            pos += 1
            label = f.read(1)
            if not label:
                return pos, "truncated"
            pos += 1
            pos = _skip_sub_blocks(f, pos, limit)
            if pos < 0:
                return pos, "truncated"

        elif b == 0x2c:
            pos += 1
            desc = f.read(9)
            if len(desc) < 9:
                return pos, "truncated"
            pos += 9
            local_flags = desc[8]
            if local_flags & 0x80:
                lct_entries = 2 ** ((local_flags & 7) + 1)
                pos += 3 * lct_entries
            pos += 1
            pos = _skip_sub_blocks(f, pos, limit)
            if pos < 0:
                return pos, "truncated"

        else:
            return pos, "corrupt"

    return pos, "truncated"


def find_forward(f, start: int, pattern: bytes, limit: int, chunk: int = 1 << 20) -> int:
    pat_len = len(pattern)
    tail = b""
    pos = start

    f.seek(start)
    while pos < limit:
        to_read = min(chunk, limit - pos)
        raw = f.read(to_read)
        if not raw:
            break

        buf = tail + raw
        base = pos - len(tail)

        idx = buf.find(pattern)
        while idx != -1:
            abs_idx = base + idx
            if abs_idx + pat_len <= limit:
                return abs_idx
            break
            idx = buf.find(pattern, idx + 1)

        pos += len(raw)

        if pat_len - 1 == 0:
            tail = b""
        else:
            tail = buf[-(pat_len - 1):]

    return -1


def end_jpeg(f, start: int, limit: int) -> EndResult:
    f.seek(start)
    sig = f.read(3)
    if len(sig) < 3 or sig[:2] != b"\xff\xd8":
        return EndResult(limit, False, "max_size")

    pos = start + 2

    while pos < limit:
        f.seek(pos)
        raw = f.read(1)
        if not raw or raw[0] != 0xFF:
            return EndResult(limit, False, "max_size")

        while True:
            b = f.read(1)
            if not b:
                return EndResult(limit, False, "max_size")
            if b[0] != 0xFF:
                break

        marker = b[0]
        pos = f.tell()

        if marker == 0xD9:
            return EndResult(pos, True, "footer")

        if marker == 0x01 or 0xD0 <= marker <= 0xD8:
            continue

        raw_len = f.read(2)
        if len(raw_len) < 2:
            return EndResult(limit, False, "max_size")
        length = struct.unpack(">H", raw_len)[0]
        if length < 2:
            return EndResult(limit, False, "max_size")

        segment_end = pos + length
        if segment_end > limit:
            return EndResult(limit, False, "max_size")

        if marker == 0xDA:
            f.seek(segment_end)
            pos = segment_end
            while pos < limit:
                to_read = min(1 << 16, limit - pos)
                chunk = f.read(to_read)
                if not chunk:
                    return EndResult(limit, False, "max_size")
                i = 0
                found_marker = False
                while i < len(chunk):
                    if chunk[i] == 0xFF:
                        if i + 1 >= len(chunk):
                            pos += i
                            break
                        nxt = chunk[i + 1]
                        if nxt == 0x00 or 0xD0 <= nxt <= 0xD7:
                            i += 2
                        else:
                            pos += i
                            found_marker = True
                            break
                    else:
                        i += 1
                else:
                    pos += len(chunk)
                if found_marker:
                    break
        else:
            pos = segment_end

    return EndResult(limit, False, "max_size")


def end_png(f, start: int, limit: int) -> EndResult:
    marker = bytes.fromhex("49454e44ae426082")
    idx = find_forward(f, start, marker, limit)
    if idx == -1:
        return EndResult(limit, False, "max_size")
    return EndResult(idx + 8, True, "footer")


def end_pdf(f, start: int, limit: int) -> EndResult:
    next_pdf = find_forward(f, start + 5, b"%PDF-", limit)
    search_limit = next_pdf if next_pdf != -1 else limit

    idx_sx = find_forward(f, start, b"startxref", search_limit)
    if idx_sx == -1:
        return EndResult(limit, False, "max_size")

    last_eof = -1
    pos = idx_sx
    while pos < search_limit:
        idx_eof = find_forward(f, pos, b"%%EOF", search_limit)
        if idx_eof == -1:
            break
        last_eof = idx_eof
        pos = idx_eof + 5

    if last_eof == -1:
        return EndResult(limit, False, "max_size")
    return EndResult(last_eof + 5, True, "footer")


def end_zip(f, start: int, limit: int) -> EndResult:
    eocd_sig = b"\x50\x4b\x05\x06"
    idx = find_forward(f, start, eocd_sig, limit)
    if idx == -1:
        return EndResult(limit, False, "max_size")
    f.seek(idx + 20)
    raw = f.read(2)
    if len(raw) < 2:
        return EndResult(limit, False, "max_size")
    comment_len = struct.unpack("<H", raw)[0]
    end = idx + 22 + comment_len
    if end > limit:
        return EndResult(limit, False, "max_size")
    return EndResult(end, True, "footer")


def end_bmp(f, start: int, limit: int) -> EndResult:
    f.seek(start + 2)
    raw = f.read(4)
    if len(raw) < 4:
        return EndResult(limit, False, "max_size")
    size = struct.unpack("<I", raw)[0]
    if size < 26 or size > limit - start:
        return EndResult(limit, False, "max_size")
    return EndResult(start + size, True, "size_field")


def end_gif(f, start: int, limit: int) -> EndResult:
    f.seek(start)
    header = f.read(6)
    if len(header) < 6:
        return EndResult(limit, False, "max_size")

    lsd = f.read(7)
    if len(lsd) < 7:
        return EndResult(limit, False, "max_size")
    flags = lsd[4]
    pos = start + 13

    if flags & 0x80:
        gct_entries = 2 ** ((flags & 7) + 1)
        pos += 3 * gct_entries

    end_pos, result = walk_gif_blocks(f, pos, limit)
    if result == "ok":
        return EndResult(end_pos, True, "footer")
    return EndResult(limit, False, "max_size")


END_FINDERS: dict[str, object] = {
    "jpeg": end_jpeg,
    "png":  end_png,
    "pdf":  end_pdf,
    "zip":  end_zip,
    "bmp":  end_bmp,
    "gif":  end_gif,
}
