"""Tests for engine.walk_pe — TDD: written before implementation."""

import struct

from engine.walk_pe import walk_pe
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_pe, magic_only


def test_valid_pe_end_is_last_raw_section_byte():
    data = tiny_pe()
    w = walk_pe(data)
    assert w.status == VALID
    assert w.end == len(data) == 176


def test_cut_short_is_truncated():
    w = walk_pe(tiny_pe()[:88])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_pe(magic_only("pe")).status == REJECTED


def test_bad_pe_signature_is_rejected():
    data = bytearray(tiny_pe())
    data[64:68] = b"NOPE"
    assert walk_pe(bytes(data)).status == REJECTED


def test_no_usable_section_is_corrupt():
    data = bytearray(tiny_pe())
    struct.pack_into("<I", data, 88 + 16, 0)
    w = walk_pe(bytes(data))
    assert w.status == CORRUPT


def test_section_data_past_end_is_truncated():
    data = bytearray(tiny_pe())
    struct.pack_into("<I", data, 88 + 20, 4000)
    w = walk_pe(bytes(data))
    assert w.status == TRUNCATED
    assert w.end is None
