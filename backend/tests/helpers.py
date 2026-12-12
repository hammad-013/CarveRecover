"""Shared test helpers: in-memory image builders, byte-sequence factories."""

import gzip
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


def riff_chunk(cid, body):
    return cid + struct.pack("<I", len(body)) + body + bytes(len(body) % 2)


def riff(form, chunks):
    return b"RIFF" + struct.pack("<I", 4 + len(chunks)) + form + chunks


def tiny_wav():
    fmt = struct.pack("<HHIIHH", 1, 1, 8000, 16000, 2, 16)
    return riff(b"WAVE", riff_chunk(b"fmt ", fmt) + riff_chunk(b"data", bytes(4)))


def tiny_webp():
    return riff(b"WEBP", riff_chunk(b"VP8L", bytes(6)))


def tiny_avi():
    return riff(b"AVI ", b"LIST" + struct.pack("<I", 4) + b"hdrl")


def tiny_sqlite():
    import os
    import sqlite3
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "t.db")
        con = sqlite3.connect(path)
        con.execute("create table t (x)")
        con.execute("insert into t values (1)")
        con.commit()
        con.close()
        with open(path, "rb") as f:
            return f.read()


def tiny_7z():
    nh = bytes(range(16))
    tail = struct.pack("<QQI", 0, len(nh), zlib.crc32(nh) & 0xFFFFFFFF)
    start_crc = zlib.crc32(tail) & 0xFFFFFFFF
    return bytes.fromhex("377abcaf271c") + bytes([0, 4]) + struct.pack("<I", start_crc) + tail + nh


BS = chr(92)


def tiny_rtf():
    return ("{" + BS + "rtf1" + BS + "ansi Hello {" + BS + "b world}" + BS + "par}").encode()


def zip_with(files, comment=b""):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, body in files.items():
            z.writestr(name, body)
        z.comment = comment
    return buf.getvalue()


SAMPLES = {
    "docx": {"[Content_Types].xml": "x", "word/document.xml": "x"},
    "xlsx": {"[Content_Types].xml": "x", "xl/workbook.xml": "x"},
    "pptx": {"[Content_Types].xml": "x", "ppt/presentation.xml": "x"},
    "odt": {"mimetype": "application/vnd.oasis.opendocument.text", "content.xml": "x"},
    "jar": {"META-INF/MANIFEST.MF": "Manifest-Version: 1.0"},
    "apk": {"AndroidManifest.xml": "x", "classes.dex": "x", "META-INF/MANIFEST.MF": "x"},
    "zip": {"a.txt": "hello"},
}


def box(kind, body):
    return struct.pack(">I", 8 + len(body)) + kind + body


def tiny_mp4(brand=b"isom"):
    return (box(b"ftyp", brand + bytes(4) + brand)
            + box(b"mdat", bytes(8))
            + box(b"moov", box(b"mvhd", bytes(20))))


def tiny_mov():
    return tiny_mp4(b"qt  ")


def tiny_gzip():
    payload = bytes((i * 7 + i // 3) % 256 for i in range(5000))
    return gzip.compress(payload, mtime=0)


def tiny_elf():
    ident = bytes.fromhex("7f454c46020101") + bytes(9)
    header = struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0, 0, 64, 0, 64, 56, 0, 64, 1, 0)
    return ident + header + bytes(64)


def ogg_page(flags, seq, payload):
    from engine.crc import ogg_crc
    head = (b"OggS" + bytes([0, flags]) + struct.pack("<qIII", 0, 1, seq, 0)
            + bytes([1, len(payload)]))
    crc = ogg_crc(head + payload)
    return head[:22] + struct.pack("<I", crc) + head[26:] + payload


def tiny_ogg():
    return ogg_page(2, 0, b"vorb") + ogg_page(4, 1, b"data")


def tiny_midi():
    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, 96)
    track = b"MTrk" + struct.pack(">I", 4) + bytes.fromhex("00ff2f00")
    return header + track


def tiny_ole2(stream="WordDocument"):
    free, eoc, fat_sector = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD
    header = struct.pack("<8s16sHHHHH6sIIIIIIIII", bytes.fromhex("d0cf11e0a1b11ae1"), bytes(16),
                         0x3E, 3, 0xFFFE, 9, 6, bytes(6), 0, 1, 1, 0, 4096, eoc, 0, eoc, 0)
    difat = struct.pack("<109I", 0, *([free] * 108))
    fat = struct.pack("<128I", fat_sector, eoc, *([free] * 126))

    def entry(name, kind, child=free):
        raw = name.encode("utf-16-le")
        return struct.pack("<64sHBBIII16sIQQIQ", raw, len(raw) + 2, kind, 1, free, free, child,
                           bytes(16), 0, 0, 0, eoc if kind == 2 else 0, 0)

    directory = entry("Root Entry", 5, child=1) + entry(stream, 2) + bytes(256)
    return header + difat + fat + directory


def tiny_tiff(big=False):
    e = ">" if big else "<"

    def short(tag, v):
        return struct.pack(e + "HHIHH", tag, 3, 1, v, 0)

    def long_(tag, v):
        return struct.pack(e + "HHII", tag, 4, 1, v)

    entries = short(256, 1) + short(257, 1) + long_(273, 62) + long_(279, 3)
    ifd = struct.pack(e + "H", 4) + entries + struct.pack(e + "I", 0)
    return (b"MM" if big else b"II") + struct.pack(e + "HI", 42, 8) + ifd + bytes([255, 0, 0])


def mp3_frame():
    return bytes([0xFF, 0xFB, 0x90, 0x00]) + bytes(413)


def tiny_mp3(id3=False):
    tag = b"ID3" + bytes([3, 0, 0]) + bytes(4) if id3 else b""
    return tag + mp3_frame() * 5


def tiny_pe():
    dos = b"MZ" + bytes(58) + struct.pack("<I", 64)
    coff = bytes.fromhex("50450000") + struct.pack("<HHIIIHH", 0x14C, 1, 0, 0, 0, 0, 0x102)
    section = struct.pack("<8sIIIIIIHHI", b".text", 16, 4096, 16, 160, 0, 0, 0, 0, 0x60000020)
    head = dos + coff + section
    return head + bytes(160 - len(head)) + bytes(16)


def tiny_riff():
    return tiny_wav()


def tiny_iso_bmff():
    return tiny_mp4()


def tiny_tiff_le():
    return tiny_tiff()


def tiny_tiff_be():
    return tiny_tiff(big=True)


def tiny_mp3_id3():
    return tiny_mp3(id3=True)


def tiny_mp3_sync():
    return tiny_mp3()


def magic_only(carver_id):
    from engine.registry import REGISTRY
    ft = REGISTRY[carver_id]
    return bytes(ft.magic_offset) + ft.magic + bytes(512)


def run(finder, tmp_path, blob, start=0, limit=None):
    p = tmp_path / "x.bin"
    p.write_bytes(blob)
    with open(p, "rb") as f:
        return finder(f, start, len(blob) if limit is None else limit)
