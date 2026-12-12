"""Tests for engine.walk_gzip — TDD: written before implementation."""

import gzip
import random

from engine.walk_gzip import walk_gzip
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_gzip, magic_only


def test_valid_gzip_end():
    data = tiny_gzip()
    w = walk_gzip(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_cut_short_is_truncated():
    w = walk_gzip(tiny_gzip()[:-2])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_gzip(magic_only("gzip")).status == REJECTED


def test_corrupt_deflate_is_corrupt_once_output_started():
    payload = random.Random(0).randbytes(200_000)
    data = bytearray(gzip.compress(payload, mtime=0))
    data[len(data) // 2] ^= 0xFF
    w = walk_gzip(bytes(data))
    assert w.status == CORRUPT
    assert w.end is None


def test_decompression_bomb_is_corrupt_with_note():
    bomb = gzip.compress(bytes(5_000_000), mtime=0)
    w = walk_gzip(bomb, max_output=1_000_000)
    assert w.status == CORRUPT
    assert "large" in w.note
    assert w.end is None


def test_trailing_junk_is_not_part_of_the_stream():
    data = tiny_gzip()
    w = walk_gzip(data + bytes(100))
    assert w.status == VALID
    assert w.end == len(data)
