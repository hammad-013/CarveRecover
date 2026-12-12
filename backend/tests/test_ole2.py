"""Tests for engine.walk_ole2 — TDD: written before implementation."""

import struct

from engine.walk_ole2 import walk_ole2, ole2_parse, identify_ole2
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_ole2, magic_only


def test_valid_doc_end_is_last_sector():
    data = tiny_ole2("WordDocument")
    w = walk_ole2(data)
    assert w.status == VALID
    assert w.end == len(data) == 1536


def test_valid_xls_is_recognised():
    data = tiny_ole2("Workbook")
    assert walk_ole2(data).status == VALID
    assert identify_ole2(data) == "xls"


def test_identify_doc():
    assert identify_ole2(tiny_ole2("WordDocument")) == "doc"


def test_ole2_with_other_stream_is_rejected_but_end_known():
    data = tiny_ole2("Props")
    w = walk_ole2(data)
    assert w.status == REJECTED
    assert w.end == len(data)
    assert identify_ole2(data) is None


def test_cut_short_is_truncated():
    w = walk_ole2(tiny_ole2()[:768])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_ole2(magic_only("ole2")).status == REJECTED


def test_corrupt_directory_root_is_corrupt_with_end():
    data = bytearray(tiny_ole2())
    data[1024 + 66] = 0
    w = walk_ole2(bytes(data))
    assert w.status == CORRUPT
    assert w.end == len(data)


def test_difat_chain_too_long_is_corrupt():
    data = bytearray(tiny_ole2())
    struct.pack_into("<I", data, 44, 200)
    w = walk_ole2(bytes(data))
    assert w.status == CORRUPT
    assert w.end is None
    assert "DIFAT" in w.note


def test_parse_returns_stream_names():
    status, end, streams = ole2_parse(tiny_ole2("WordDocument"))
    assert status == VALID
    assert end == 1536
    assert "WordDocument" in streams
