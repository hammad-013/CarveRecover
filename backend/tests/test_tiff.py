"""Tests for engine.walk_tiff — TDD: written before implementation."""

import struct

from engine.walk_tiff import walk_tiff
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_tiff, magic_only


def test_valid_little_endian_tiff():
    data = tiny_tiff()
    w = walk_tiff(data)
    assert w.status == VALID
    assert w.end == len(data) == 65


def test_valid_big_endian_tiff():
    data = tiny_tiff(big=True)
    w = walk_tiff(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_cut_short_is_truncated():
    w = walk_tiff(tiny_tiff()[:-1])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_tiff(magic_only("tiff_le")).status == REJECTED
    assert walk_tiff(magic_only("tiff_be")).status == REJECTED


def test_missing_width_tag_is_corrupt():
    data = bytearray(tiny_tiff())
    struct.pack_into("<H", data, 10, 999)
    w = walk_tiff(bytes(data))
    assert w.status == CORRUPT


def test_ifd_loop_is_corrupt():
    data = bytearray(tiny_tiff())
    struct.pack_into("<I", data, 8 + 2 + 4 * 12, 8)
    w = walk_tiff(bytes(data))
    assert w.status == CORRUPT


def test_strip_data_extends_the_end():
    data = bytearray(tiny_tiff() + bytes(20))
    struct.pack_into("<I", data, 8 + 2 + 2 * 12 + 8, 60)
    struct.pack_into("<I", data, 8 + 2 + 3 * 12 + 8, 20)
    w = walk_tiff(bytes(data))
    assert w.status == VALID
    assert w.end == 80
