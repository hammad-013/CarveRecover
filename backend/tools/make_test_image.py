#!/usr/bin/env python3
"""Builds synthetic disk images for testing — plants known files at sector-aligned offsets.

Usage:
    python tools/make_test_image.py [--size MB] [--seed N] [--out PATH]

Writes the image to --out (default tests/test_image.bin) and a
ground_truth.json next to it.

Layout (all offsets 512-aligned, 0x4000-byte slots unless noted):

  Valid files (expected_status = valid):
    0x004000  jpeg1–jpeg3   three valid JPEGs
    0x008000  jpeg2
    0x00C000  jpeg3
    0x010000  png1–png2     two valid PNGs
    0x014000  png2
    0x018000  pdf1
    0x01C000  zip1
    0x020000  gif1
    0x024000  bmp1

  T2 chunk-boundary test:
    0x100000  jpeg_t2       magic straddles chunk boundary when chunk_size=1048578

  Damaged files:
    0x028000  corrupt_png   flip one IDAT byte          → corrupt
    0x02C000  corrupt_zip   flip one file-data byte     → corrupt
    0x030000  frag_png      first-half + 8 KB gap + second-half → corrupt
    0x034000  jpeg_thumb    JPEG with embedded thumbnail → valid (after end_jpeg improvement)

  Isolated near end of image so the 10 MB search window is clamped to < 1 MB.
  A deterministic FF-free tail guarantees no-footer files stay size_guessed:
    0x1380000  pdf_no_eof   strip %%EOF  → size_guessed
    0x13E0000  jpeg_no_eoi  strip FF D9  → size_guessed (no-FF tail reaches image end)

  Fake headers (expected_status = rejected):
    0x040000–0x054000  one per core type: magic + 100 zero bytes

  Tier 1–3 valid files (0x200000+, one 0x4000 slot each):
    wav, avi, webp, sqlite, 7z, rtf, docx, xlsx, pptx, odt, jar, apk,
    mp4, mov, gzip, elf, ogg, midi, doc, xls, tiff_le, tiff_be,
    mp3_id3, mp3_sync, exe

  Tier 1–3 damage:
    0x280000  corrupt sqlite (bad version byte)
    0x290000  corrupt gzip (middle deflate byte flipped after the first output)
    0x2D0000  corrupt ogg (flipped payload byte → CRC mismatch)
    0x2D4000  corrupt 7z (flipped next-header byte)
    0x2D8000  corrupt tiff (width tag overwritten)
    0x2DC000  OLE2 container that is neither DOC nor XLS → rejected
    0x300000–0x33C000  fake tier headers: magic + 100 zero bytes
    image end  truncated PNG → size_guessed
"""

import argparse
import gzip
import hashlib
import json
import random
import struct
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_root))

from engine.registry import REGISTRY
from engine.types import CARVER_DEFAULT
from tests.helpers import (
    SAMPLES, zip_with, tiny_jpeg, tiny_png, tiny_bmp, tiny_gif, tiny_pdf, tiny_zip,
    tiny_7z, tiny_avi, tiny_elf, tiny_gzip, tiny_midi, tiny_mp3, tiny_mp4, tiny_mov,
    tiny_ogg, tiny_ole2, tiny_pe, tiny_rtf, tiny_sqlite, tiny_tiff, tiny_wav, tiny_webp,
)


def _fill_background(data: bytearray, rng: random.Random):
    size = len(data)
    pos = 0
    while pos < size:
        region_type = rng.randint(0, 2)
        region_len = min(rng.randint(4096, 65536), size - pos)
        if region_type == 0:
            pass  
        elif region_type == 1:
            for i in range(pos, pos + region_len):
                data[i] = rng.randint(0, 255)
        else:
            text = b"The quick brown fox jumps over the lazy dog. "
            for i in range(region_len):
                data[pos + i] = text[i % len(text)]
        pos += region_len



def _build_corrupt_png():
    data = bytearray(tiny_png())
    data[42] ^= 0xFF   
    return bytes(data)


def _build_corrupt_zip():
    data = bytearray(tiny_zip())
    fname_len = struct.unpack("<H", data[26:28])[0]
    extra_len = struct.unpack("<H", data[28:30])[0]
    data_start = 30 + fname_len + extra_len
    data[data_start + 2] ^= 0xFF
    return bytes(data)


def _build_jpeg_no_eoi():
    return tiny_jpeg()[:-2]


def _build_pdf_no_eof():
    return tiny_pdf()[:-8]


def _build_fragmented_png():
    png = tiny_png()
    half = len(png) // 2
    return png[:half] + bytes(8192) + png[half:]


def _build_corrupt_sqlite():
    data = bytearray(tiny_sqlite())
    data[18] = 9
    return bytes(data)


def _build_corrupt_gzip():
    payload = random.Random(7).randbytes(200_000)
    data = bytearray(gzip.compress(payload, mtime=0))
    data[len(data) // 2] ^= 0xFF
    return bytes(data)


def _build_corrupt_ogg():
    data = bytearray(tiny_ogg())
    data[-1] ^= 0xFF
    return bytes(data)


def _build_corrupt_7z():
    data = bytearray(tiny_7z())
    data[40] ^= 0xFF
    return bytes(data)


def _build_corrupt_tiff():
    data = bytearray(tiny_tiff())
    struct.pack_into("<H", data, 10, 999)
    return bytes(data)


def _build_jpeg_with_thumbnail():
    thumb = tiny_jpeg()
    app1_data = b"Exif\x00\x00" + thumb
    app1_len = 2 + len(app1_data)
    app1_seg = bytes([0xFF, 0xE1]) + struct.pack(">H", app1_len) + app1_data
    soi  = bytes.fromhex("ffd8")
    app0 = bytes.fromhex("ffe000104a46494600010100000100010000")
    sof0 = bytes.fromhex("ffc0000b080001000101011100")
    sos  = bytes.fromhex("ffda0008010100003f00") + bytes.fromhex("1234ff0056")
    eoi  = bytes.fromhex("ffd9")
    return soi + app0 + app1_seg + sof0 + sos + eoi


_MAGICS = {
    "jpeg": bytes.fromhex("ffd8ff"),
    "png":  bytes.fromhex("89504e470d0a1a0a"),
    "pdf":  bytes.fromhex("255044462d"),
    "zip":  bytes.fromhex("504b0304"),
    "gif":  bytes.fromhex("47494638"),
    "bmp":  bytes.fromhex("424d"),
}


def build_image(size_bytes: int, seed: int, out_path: Path) -> list:
    rng = random.Random(seed)
    data = bytearray(size_bytes)
    _fill_background(data, rng)

    truth = []

    def plant(offset: int, blob: bytes, entry_id: str, type_id: str,
              kind: str, expected_status: str, note: str = ""):
        data[offset:offset + len(blob)] = blob
        sha256 = hashlib.sha256(blob).hexdigest()
        truth.append({
            "id": entry_id,
            "type": type_id,
            "offset": offset,
            "size": len(blob),
            "sha256": sha256,
            "expected_status": expected_status,
            "kind": kind,
            "note": note,
        })
    plant(0x004000, tiny_jpeg(), "jpeg1",  "jpeg", "valid", "valid")
    plant(0x008000, tiny_jpeg(), "jpeg2",  "jpeg", "valid", "valid")
    plant(0x00C000, tiny_jpeg(), "jpeg3",  "jpeg", "valid", "valid")
    plant(0x010000, tiny_png(),  "png1",   "png",  "valid", "valid")
    plant(0x014000, tiny_png(),  "png2",   "png",  "valid", "valid")
    plant(0x018000, tiny_pdf(),  "pdf1",   "pdf",  "valid", "valid")
    plant(0x01C000, tiny_zip(),  "zip1",   "zip",  "valid", "valid")
    plant(0x020000, tiny_gif(),  "gif1",   "gif",  "valid", "valid")
    plant(0x024000, tiny_bmp(),  "bmp1",   "bmp",  "valid", "valid")

    tier_valid = [
        ("wav1", "wav", tiny_wav()),
        ("avi1", "avi", tiny_avi()),
        ("webp1", "webp", tiny_webp()),
        ("sqlite1", "sqlite", tiny_sqlite()),
        ("7z1", "7z", tiny_7z()),
        ("rtf1", "rtf", tiny_rtf()),
        ("docx1", "docx", zip_with(SAMPLES["docx"])),
        ("xlsx1", "xlsx", zip_with(SAMPLES["xlsx"])),
        ("pptx1", "pptx", zip_with(SAMPLES["pptx"])),
        ("odt1", "odt", zip_with(SAMPLES["odt"])),
        ("jar1", "jar", zip_with(SAMPLES["jar"])),
        ("apk1", "apk", zip_with(SAMPLES["apk"])),
        ("mp4_1", "mp4", tiny_mp4()),
        ("mov1", "mov", tiny_mov()),
        ("gzip1", "gzip", tiny_gzip()),
        ("elf1", "elf", tiny_elf()),
        ("ogg1", "ogg", tiny_ogg()),
        ("midi1", "midi", tiny_midi()),
        ("doc1", "doc", tiny_ole2("WordDocument")),
        ("xls1", "xls", tiny_ole2("Workbook")),
        ("tiff_le1", "tiff", tiny_tiff()),
        ("tiff_be1", "tiff", tiny_tiff(big=True)),
        ("mp3_id3_1", "mp3", tiny_mp3(id3=True)),
        ("mp3_sync_1", "mp3", tiny_mp3()),
        ("exe1", "exe", tiny_pe()),
    ]
    for index, (entry_id, type_id, blob) in enumerate(tier_valid):
        plant(0x200000 + index * 0x4000, blob, entry_id, type_id, "valid", "valid")

    plant(0x100000, tiny_jpeg(), "jpeg_t2", "jpeg", "chunk_boundary", "valid",
          "magic bytes straddle the chunk boundary when chunk_size=1048578")

    plant(0x028000, _build_corrupt_png(),         "corrupt_png",  "png",  "corrupt",   "corrupt")
    plant(0x02C000, _build_corrupt_zip(),         "corrupt_zip",  "zip",  "corrupt",   "corrupt")
    plant(0x030000, _build_fragmented_png(),      "frag_png",     "png",  "fragmented","corrupt",
          "first half + 8 KB gap + second half; CRC mismatch in gap chunk")
    plant(0x034000, _build_jpeg_with_thumbnail(), "jpeg_thumb",   "jpeg", "thumbnail", "valid",
          "valid after end_jpeg marker-walk improvement (was truncated before)")

    jpeg_no_eoi = _build_jpeg_no_eoi()
    pdf_no_eof = _build_pdf_no_eof()
    plant(0x1380000, pdf_no_eof,  "pdf_no_eof",  "pdf",  "no_footer", "size_guessed",
          "stripped %%EOF; end_pdf cannot find %%EOF within search window")
    plant(0x13E0000, jpeg_no_eoi, "jpeg_no_eoi", "jpeg", "no_footer", "size_guessed",
          "stripped EOI; a no-FF tail lets the walker reach the image boundary")

    plant(0x280000, _build_corrupt_sqlite(), "corrupt_sqlite", "sqlite", "corrupt", "corrupt")
    plant(0x290000, _build_corrupt_gzip(),   "corrupt_gzip",   "gzip",   "corrupt", "corrupt")
    plant(0x2D0000, _build_corrupt_ogg(),    "corrupt_ogg",    "ogg",    "corrupt", "corrupt")
    plant(0x2D4000, _build_corrupt_7z(),     "corrupt_7z",     "7z",     "corrupt", "corrupt")
    plant(0x2D8000, _build_corrupt_tiff(),   "corrupt_tiff",   "tiff",   "corrupt", "corrupt")
    plant(0x2DC000, tiny_ole2("Props"),      "ole2_other",     "doc",    "other_ole2", "rejected")

    fake_base = 0x040000
    for i, (type_id, magic) in enumerate(_MAGICS.items()):
        plant(fake_base + i * 0x4000, magic + bytes(100),
              f"fake_{type_id}", type_id, "fake", "rejected")

    tier_fake_base = 0x300000
    tier_carvers = [cid for cid in REGISTRY if cid not in _MAGICS]
    for i, carver_id in enumerate(tier_carvers):
        ft = REGISTRY[carver_id]
        blob = bytes(ft.magic_offset) + ft.magic + bytes(100)
        plant(tier_fake_base + i * 0x4000, blob,
              f"fake_{carver_id}", CARVER_DEFAULT.get(carver_id, carver_id),
              "fake", "rejected")

    cut = tiny_png()[:len(tiny_png()) // 2]
    plant(size_bytes - 1024, cut, "png_cut_at_end", "png", "cut_at_image_end", "size_guessed")

    # Keep the tail deterministic and FF-free: the truncated JPEG and PDF walk
    # to the image boundary and must be reported size_guessed, not corrupt.
    for start, end in (
        (0x13E0000 + len(jpeg_no_eoi), size_bytes - 1024),
        (size_bytes - 1024 + len(cut), size_bytes),
    ):
        data[start:end] = b" " * (end - start)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(data))

    truth_path = out_path.with_name("ground_truth.json")
    truth_path.write_text(json.dumps(truth, indent=2))

    _print_summary(truth, out_path, truth_path)
    return truth


def _print_summary(truth: list, image_path: Path, truth_path: Path):
    print(f"\nImage:        {image_path}  ({image_path.stat().st_size:,} bytes)")
    print(f"Ground truth: {truth_path}\n")
    hdr = "{:<16} {:<6} {:>12} {:>7}  {}"
    print(hdr.format("id", "type", "offset", "size", "expected_status"))
    print("-" * 68)
    for e in truth:
        print(hdr.format(
            e["id"], e["type"],
            f"0x{e['offset']:08x}", e["size"],
            e["expected_status"],
        ))
    counts: dict = {}
    for e in truth:
        counts[e["expected_status"]] = counts.get(e["expected_status"], 0) + 1
    print("-" * 68)
    print("  ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    print()


def main():
    ap = argparse.ArgumentParser(description="Generate a synthetic disk image for testing.")
    ap.add_argument("--size", type=int, default=20, help="Image size in MiB (default 20)")
    ap.add_argument("--seed", type=int, default=1,  help="Random seed (default 1)")
    ap.add_argument("--out",  default="tests/test_image.bin",
                    help="Output path (default tests/test_image.bin)")
    args = ap.parse_args()
    build_image(args.size * 1024 * 1024, args.seed, Path(args.out))


if __name__ == "__main__":
    main()
