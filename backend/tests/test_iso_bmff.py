"""Tests for engine.walk_iso_bmff — TDD: written before implementation."""

import struct

from engine.walk_iso_bmff import walk_iso_bmff, identify_iso_bmff
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from engine.pipeline import scan_image
from engine.models import ScanConfig
from tests.helpers import box, tiny_mp4, tiny_mov, tiny_png, magic_only, write_image


def test_valid_mp4():
    data = tiny_mp4()
    w = walk_iso_bmff(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_valid_mov_and_brand_identification():
    data = tiny_mov()
    w = walk_iso_bmff(data)
    assert w.status == VALID
    assert identify_iso_bmff(data) == "mov"
    assert identify_iso_bmff(tiny_mp4()) == "mp4"


def test_cut_short_is_truncated():
    w = walk_iso_bmff(tiny_mp4()[:-2])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_iso_bmff(magic_only("iso_bmff")).status == REJECTED


def test_no_moov_is_truncated():
    data = box(b"ftyp", b"isom" + bytes(4) + b"isom") + box(b"mdat", bytes(8))
    w = walk_iso_bmff(data)
    assert w.status == TRUNCATED


def test_box_size_smaller_than_header_is_corrupt():
    data = bytearray(tiny_mp4())
    struct.pack_into(">I", data, 20, 4)
    w = walk_iso_bmff(bytes(data))
    assert w.status == CORRUPT
    assert w.end == 20


def test_64bit_box_size():
    body = b"isom" + bytes(4) + b"isom"
    ftyp = struct.pack(">I", 1) + b"ftyp" + struct.pack(">Q", 16 + len(body)) + body
    data = ftyp + box(b"moov", box(b"mvhd", bytes(20)))
    assert walk_iso_bmff(data).status == VALID


def test_magic_offset_means_start_is_four_bytes_before_ftyp(tmp_path):
    data = tiny_mp4()
    img = tmp_path / "img.bin"
    write_image(img, 8192, [(2044, data)])
    result = scan_image(img, ScanConfig(types=["mp4"], sector_aligned=False, chunk_size=4096))
    assert len(result.candidates) == 1
    assert result.candidates[0].start_offset == 2044
