#!/usr/bin/env python3
"""Create a realistic synthetic raw disk image (.dd) for CarveRecover demos.

Plants real, openable files (PNG, JPEG, GIF, BMP, PDF, ZIP, SQLite, WAV, RTF, Gzip)
plus realistic damaged/false-positive samples (corrupt PNG, fragmented PNG,
PDF without %%EOF, fake magic headers) at 512-byte sector-aligned offsets.

Usage:
    python3 backend/tools/make_demo_image.py
"""

import gzip
import hashlib
import io
import json
import math
import os
import random
import sqlite3
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

_BACKEND = Path(__file__).resolve().parent.parent
_OUT_IMAGE = _BACKEND / "samples" / "demo_evidence.dd"
_OUT_MANIFEST = _BACKEND / "samples" / "demo_manifest.json"
IMAGE_SIZE = 2 * 1024 * 1024  # 2 MiB (fast to upload, clean disk map)


def _png_chunk(kind: bytes, body: bytes) -> bytes:
    crc = zlib.crc32(kind + body) & 0xFFFFFFFF
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", crc)


def make_png(width: int = 240, height: int = 160, variant: str = "gradient") -> bytes:
    """Pure-Python valid RGB PNG with distinct visual patterns."""
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter byte: None
        for x in range(width):
            if variant == "gradient":
                r = int(45 + 160 * x / width)
                g = int(110 + 95 * y / height)
                b = int(145 - 60 * x / width)
            else:
                cell = ((x // 20) + (y // 20)) % 2
                if cell:
                    r, g, b = 47, 111, 78   # CarveRecover green
                else:
                    r, g, b = 240, 240, 236 # warm paper
            raw.extend((r, g, b))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    return (
        bytes.fromhex("89504e470d0a1a0a")
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def make_bmp(width: int = 160, height: int = 120) -> bytes:
    """Pure-Python valid 24-bit BMP with color bars."""
    bars = [
        (59, 91, 122),   # blue
        (47, 111, 78),   # green
        (154, 107, 18),  # amber
        (163, 58, 47),   # red
    ]
    row_bytes = width * 3
    pad = (4 - (row_bytes % 4)) % 4
    pixels = bytearray()
    for _y in range(height):
        for x in range(width):
            r, g, b = bars[(x * len(bars)) // width]
            pixels.extend((b, g, r))  # BMP stores BGR
        pixels.extend(bytes(pad))
    dib = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    header = struct.pack("<2sIHHI", b"BM", 54 + len(pixels), 0, 0, 54)
    return header + dib + bytes(pixels)


def make_jpeg_via_magick(png_bytes: bytes) -> bytes:
    """Convert PNG -> real JPEG via ImageMagick if available, else PIL, else minimal JPEG."""
    try:
        proc = subprocess.run(
            ["magick", "png:-", "-quality", "88", "jpg:-"],
            input=png_bytes,
            capture_output=True,
            check=True,
        )
        if proc.stdout.startswith(b"\xff\xd8\xff"):
            return proc.stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass

    try:
        from PIL import Image

        img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=88)
        return buf.getvalue()
    except ImportError:
        pass

    return bytes.fromhex(
        "ffd8ffe000104a46494600010100000100010000"
        "ffc0000b080001000101011100"
        "ffda0008010100003f001234ff0056ffd9"
    )


def make_gif_via_magick(png_bytes: bytes) -> bytes:
    """Convert PNG -> real GIF via ImageMagick or PIL."""
    try:
        proc = subprocess.run(
            ["magick", "png:-", "-colors", "32", "gif:-"],
            input=png_bytes,
            capture_output=True,
            check=True,
        )
        if proc.stdout.startswith(b"GIF8"):
            return proc.stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass

    try:
        from PIL import Image

        img = Image.open(io.BytesIO(png_bytes)).convert("P")
        buf = io.BytesIO()
        img.save(buf, format="GIF")
        return buf.getvalue()
    except ImportError:
        pass

    return (
        b"GIF89a"
        + bytes.fromhex("01000100000000")
        + bytes.fromhex("2c000000000100010000")
        + bytes.fromhex("02024401003b")
    )


def make_pdf(title: str = "CarveRecover Synthetic Evidence Report") -> bytes:
    """Create a real, readable single-page PDF with valid xref table."""
    text = f"BT /F1 16 Tf 56 720 Td ({title}) Tj 0 -28 Td /F1 11 Tf (CSC-252 Digital Forensics Lab - Synthetic Sample) Tj 0 -18 Td (This PDF is valid and openable in any PDF reader.) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(text)} >>\nstream\n{text}\nendstream".encode("ascii"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for idx, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF".encode("ascii")
    )
    return bytes(out)


def make_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("readme.txt", "CarveRecover demo archive\nAll files inside are synthetic.\n")
        zf.writestr("case_notes.txt", "Case #252\nSector size: 512 bytes\nStatus: verified\n")
        zf.comment = b"CarveRecover synthetic ZIP"
    return buf.getvalue()


def make_docx_stub() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/></Types>',
        )
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>CarveRecover Demo DOCX</w:t></w:r></w:p></w:body></w:document>',
        )
    return buf.getvalue()


def make_rtf() -> bytes:
    return rb"{\rtf1\ansi{\fonttbl\f0 Helvetica;}\f0\fs24 CarveRecover Demo RTF\par Synthetic forensic sample document.\par}"


def make_gzip() -> bytes:
    payload = (b"CarveRecover synthetic log entry: sector scan completed.\n" * 40)
    return gzip.compress(payload, mtime=0)


def make_sqlite() -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "evidence.db")
        con = sqlite3.connect(db_path)
        con.execute("CREATE TABLE evidence (id INTEGER PRIMARY KEY, label TEXT, status TEXT)")
        con.executemany(
            "INSERT INTO evidence (label, status) VALUES (?, ?)",
            [("sector_001", "intact"), ("sector_002", "deleted"), ("sector_003", "intact")],
        )
        con.commit()
        con.close()
        return Path(db_path).read_bytes()


def make_wav(duration_s: float = 0.5, freq_hz: float = 440.0, sample_rate: int = 8000) -> bytes:
    """Real playable 16-bit mono PCM WAV tone."""
    n = int(duration_s * sample_rate)
    samples = bytearray()
    for i in range(n):
        val = int(12000 * math.sin(2 * math.pi * freq_hz * i / sample_rate))
        samples.extend(struct.pack("<h", val))
    data_size = len(samples)
    fmt_chunk = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16)
    data_chunk = b"data" + struct.pack("<I", data_size) + bytes(samples)
    body = b"WAVE" + fmt_chunk + data_chunk
    return b"RIFF" + struct.pack("<I", len(body)) + body


def build_demo_image(out_image: Path = _OUT_IMAGE, out_manifest: Path = _OUT_MANIFEST) -> list[dict]:
    rng = random.Random(252)
    disk = bytearray(IMAGE_SIZE)

    # Mix of zeroed sectors and realistic non-zero background noise.
    for start in range(0, IMAGE_SIZE, 65536):
        if rng.random() < 0.35:
            chunk = bytes(rng.randint(0, 255) for _ in range(min(32768, IMAGE_SIZE - start)))
            disk[start:start + len(chunk)] = chunk

    # Keep a clean zeroed region near the end so the PDF without %%EOF stays size_guessed.
    png_grad = make_png(240, 160, "gradient")
    png_check = make_png(200, 140, "checker")
    jpeg_real = make_jpeg_via_magick(png_grad)
    gif_real = make_gif_via_magick(png_check)
    bmp_real = make_bmp(160, 120)
    pdf_real = make_pdf()
    zip_real = make_zip()
    docx_real = make_docx_stub()
    rtf_real = make_rtf()
    gzip_real = make_gzip()
    sqlite_real = make_sqlite()
    wav_real = make_wav()

    # Damaged & false-positive specimens for status diversity.
    corrupt_png = bytearray(png_check)
    corrupt_png[len(corrupt_png) // 2] ^= 0xFF
    corrupt_png_bytes = bytes(corrupt_png)

    half = len(png_check) // 2
    frag_png = png_check[:half] + bytes(8192) + png_check[half:]

    pdf_no_eof = pdf_real.rsplit(b"%%EOF", 1)[0]

    fake_jpeg = bytes.fromhex("ffd8ff") + b"\x00\x41\x9e\x2b" + bytes(120)
    fake_png = bytes.fromhex("89504e470d0a1a0a") + b"BADCHUNKS" + bytes(120)

    items = [
        (0x004000, png_grad,          "png_gradient",  "png",    "valid",        "Valid 240x160 gradient PNG"),
        (0x020000, jpeg_real,         "jpeg_photo",    "jpeg",   "valid",        "Valid 240x160 JPEG"),
        (0x040000, bmp_real,          "bmp_bars",      "bmp",    "valid",        "Valid 160x120 color-bar BMP"),
        (0x060000, gif_real,          "gif_checker",   "gif",    "valid",        "Valid 200x140 GIF"),
        (0x080000, pdf_real,          "pdf_report",    "pdf",    "valid",        "Valid readable PDF document"),
        (0x090000, zip_real,          "zip_archive",   "zip",    "valid",        "Valid ZIP with readme.txt & case_notes.txt"),
        (0x0A0000, docx_real,         "docx_sample",   "docx",   "valid",        "Valid OOXML DOCX stub"),
        (0x0B0000, rtf_real,          "rtf_note",      "rtf",    "valid",        "Valid RTF document"),
        (0x0C0000, gzip_real,         "gzip_log",      "gzip",   "valid",        "Valid Gzip compressed log"),
        (0x0D0000, sqlite_real,       "sqlite_db",     "sqlite", "valid",        "Valid SQLite database with 3 rows"),
        (0x0E0000, wav_real,          "wav_tone",      "wav",    "valid",        "Valid playable 440Hz WAV audio"),
        (0x110000, corrupt_png_bytes, "corrupt_png",   "png",    "corrupt",      "Flipped byte inside IDAT (CRC mismatch)"),
        (0x120000, frag_png,          "frag_png",      "png",    "corrupt",      "Fragmented PNG with 8 KB zero gap"),
        (0x140000, fake_jpeg,         "fake_jpeg",     "jpeg",   "rejected",     "False positive JPEG magic"),
        (0x148000, fake_png,          "fake_png",      "png",    "rejected",     "False positive PNG magic"),
        (0x1C0000, pdf_no_eof,        "pdf_no_eof",    "pdf",    "size_guessed", "Stripped %%EOF footer"),
    ]

    manifest = []
    for offset, blob, name, file_type, expected_status, description in items:
        assert offset % 512 == 0, f"Offset {offset:#x} is not 512-byte aligned"
        assert offset + len(blob) <= IMAGE_SIZE, f"{name} overflows image"
        disk[offset:offset + len(blob)] = blob
        manifest.append({
            "name": name,
            "type": file_type,
            "offset": offset,
            "offset_hex": f"0x{offset:08x}",
            "size_bytes": len(blob),
            "expected_status": expected_status,
            "sha256": hashlib.sha256(blob).hexdigest(),
            "description": description,
        })

    out_image.parent.mkdir(parents=True, exist_ok=True)
    out_image.write_bytes(bytes(disk))
    out_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"Image:    {out_image} ({out_image.stat().st_size:,} bytes)")
    print(f"Manifest: {out_manifest}\n")
    print(f"{'name':<16} {'type':<7} {'offset':<12} {'size':>8}  {'expected':<13} sha256 (first 16)")
    print("-" * 82)
    for row in manifest:
        print(
            f"{row['name']:<16} {row['type']:<7} {row['offset_hex']:<12} "
            f"{row['size_bytes']:>8}  {row['expected_status']:<13} {row['sha256'][:16]}…"
        )
    return manifest


if __name__ == "__main__":
    build_demo_image()
