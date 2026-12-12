"""Tests for engine.walk_7z — TDD: written before implementation."""

import struct
import zlib

from engine.walk_7z import walk_7z
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import magic_only


def tiny_7z():
    nh = bytes(range(16))
    tail = struct.pack("<QQI", 0, len(nh), zlib.crc32(nh) & 0xFFFFFFFF)
    start_crc = zlib.crc32(tail) & 0xFFFFFFFF
    return bytes.fromhex("377abcaf271c") + bytes([0, 4]) + struct.pack("<I", start_crc) + tail + nh


def test_7z_end():
    w = walk_7z(tiny_7z())
    assert w.status == VALID
    assert w.end == 48


def test_magic_only_is_rejected():
    assert walk_7z(magic_only("7z")).status == REJECTED


def test_damaged_next_header_is_corrupt():
    data = bytearray(tiny_7z())
    data[40] ^= 0xFF
    w = walk_7z(bytes(data))
    assert w.status == CORRUPT
    assert w.end == 48


def test_damaged_start_header_is_rejected():
    data = bytearray(tiny_7z())
    data[14] ^= 0xFF
    w = walk_7z(bytes(data))
    assert w.status == REJECTED


def test_7z_cut_short_is_truncated():
    data = tiny_7z()
    w = walk_7z(data[:20])
    assert w.status == TRUNCATED
    assert w.end is None


def test_absurd_end_is_rejected():
    data = bytearray(tiny_7z())
    struct.pack_into("<Q", data, 12, 2 ** 50)
    w = walk_7z(bytes(data))
    assert w.status == REJECTED
