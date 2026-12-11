"""Shared test helpers: in-memory image builders, byte-sequence factories."""

import io
import struct
import zlib
import zipfile


def write_image(path, size, pieces):
    data = bytearray(size)
    for offset, blob in pieces:
        data[offset:offset + len(blob)] = blob
    path.write_bytes(bytes(data))
    return path


def _png_chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)


def tiny_png():
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes([0, 255, 0, 0]))
    return (bytes.fromhex("89504e470d0a1a0a")
            + _png_chunk(b"IHDR", ihdr)
            + _png_chunk(b"IDAT", idat)
            + _png_chunk(b"IEND", b""))


def tiny_bmp():
    pixels = bytes([0, 0, 255, 0])
    dib = struct.pack("<IiiHHIIiiII", 40, 1, 1, 1, 24, 0, len(pixels), 0, 0, 0, 0)
    return struct.pack("<2sIHHI", b"BM", 54 + len(pixels), 0, 0, 54) + dib + pixels


def tiny_gif():
    return (b"GIF89a"
            + bytes.fromhex("01000100000000")
            + bytes.fromhex("2c000000000100010000")
            + bytes.fromhex("02024401003b"))


def tiny_jpeg():
    parts = [
        "ffd8",
        "ffe000104a46494600010100000100010000",
        "ffc0000b080001000101011100",
        "ffda0008010100003f00",
        "1234ff0056",
        "ffd9",
    ]
    return bytes.fromhex("".join(parts))


def tiny_pdf():
    lines = ["%PDF-1.4", "1 0 obj", "<< /Type /Catalog >>", "endobj", "startxref", "9", "%%EOF"]
    return "\n".join(lines).encode()


def tiny_zip(comment=b""):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("a.txt", "hello")
        z.writestr("b.txt", "world")
        z.writestr("c.txt", "again")
        z.comment = comment
    return buf.getvalue()
