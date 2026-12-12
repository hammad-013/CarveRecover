"""Tests for engine.walk_elf — TDD: written before implementation."""

import struct

from engine.walk_elf import walk_elf
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_elf, magic_only


def test_valid_elf_end_is_section_table_end():
    data = tiny_elf()
    w = walk_elf(data)
    assert w.status == VALID
    assert w.end == len(data) == 128


def test_cut_short_is_truncated():
    w = walk_elf(tiny_elf()[:72])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_elf(magic_only("elf")).status == REJECTED


def test_wrong_ehsize_is_corrupt():
    data = bytearray(tiny_elf())
    struct.pack_into("<H", data, 0x34, 99)
    w = walk_elf(bytes(data))
    assert w.status == CORRUPT


def test_no_section_header_table_has_unknown_end():
    data = bytearray(tiny_elf())
    struct.pack_into("<Q", data, 0x28, 0)
    w = walk_elf(bytes(data))
    assert w.status == CORRUPT
    assert w.end is None


def test_data_cut_inside_section_table_is_truncated():
    w = walk_elf(tiny_elf()[:-1])
    assert w.status == TRUNCATED
    assert w.end is None
