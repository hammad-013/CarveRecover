"""Tests for engine.walk_mp3 — TDD: written before implementation."""

import struct

from engine.walk_mp3 import walk_mp3, mp3_frame_length
from engine.models import VALID, TRUNCATED, REJECTED
from tests.helpers import tiny_mp3, mp3_frame, magic_only


def test_frame_length_matches_helper():
    assert mp3_frame_length(bytes([0xFF, 0xFB, 0x90, 0x00])) == 417


def test_invalid_bitrate_has_no_frame_length():
    assert mp3_frame_length(bytes([0xFF, 0xFB, 0x00, 0x00])) is None


def test_valid_sync_mp3():
    data = tiny_mp3()
    w = walk_mp3(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_valid_id3_mp3():
    data = tiny_mp3(id3=True)
    w = walk_mp3(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_cut_short_is_truncated():
    w = walk_mp3(tiny_mp3()[:-2])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_mp3(magic_only("mp3_id3")).status == REJECTED
    assert walk_mp3(magic_only("mp3_sync")).status == REJECTED


def test_bad_id3_version_is_rejected():
    data = bytearray(tiny_mp3(id3=True))
    data[3] = 9
    assert walk_mp3(bytes(data)).status == REJECTED


def test_id3_size_with_high_bit_is_rejected():
    data = bytearray(tiny_mp3(id3=True))
    data[6] = 0x80
    assert walk_mp3(bytes(data)).status == REJECTED


def test_non_frame_before_three_frames_is_rejected():
    data = tiny_mp3()[:417 * 2] + b"JUNK" + bytes(100)
    assert walk_mp3(data).status == REJECTED


def test_id3v4_extended_header_is_skipped():
    frames = mp3_frame() * 5
    size = 10
    tag = b"ID3" + bytes([4, 0, 0x10]) + bytes([0, 0, 0, 0]) + bytes(10)
    data = tag + frames
    w = walk_mp3(data)
    assert w.status == VALID
    assert w.end == len(data)
