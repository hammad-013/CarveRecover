"""Tests for engine.walk_ogg and engine.crc — TDD: written before implementation."""

from engine.crc import ogg_crc
from engine.walk_ogg import walk_ogg
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_ogg, ogg_page, magic_only


def test_ogg_crc_of_nothing_is_zero():
    assert ogg_crc(b"") == 0


def test_valid_ogg_ends_at_eos_page():
    data = tiny_ogg()
    w = walk_ogg(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_cut_short_is_truncated():
    w = walk_ogg(tiny_ogg()[:-2])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_ogg(magic_only("ogg")).status == REJECTED


def test_bad_crc_is_corrupt_but_the_end_is_known():
    data = bytearray(tiny_ogg())
    data[-1] ^= 0xFF
    w = walk_ogg(bytes(data))
    assert w.status == CORRUPT
    assert w.end == len(data)


def test_missing_eos_flag_is_truncated():
    data = ogg_page(2, 0, b"vorb")
    w = walk_ogg(data)
    assert w.status == TRUNCATED


def test_bad_second_page_is_corrupt():
    data = bytearray(tiny_ogg())
    data[32:36] = b"JUNK"
    w = walk_ogg(bytes(data))
    assert w.status == CORRUPT
