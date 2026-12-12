"""Tests for engine.walk_rtf — TDD: written before implementation."""

from engine.walk_rtf import walk_rtf
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_rtf, magic_only


def test_valid_rtf_end_is_closing_brace():
    data = tiny_rtf()
    w = walk_rtf(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_rtf_nested_and_escaped_braces():
    data = rb"{\rtf1 a \{ literal \} brace {\b nested} end}"
    w = walk_rtf(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_rtf_cut_short_is_truncated():
    w = walk_rtf(tiny_rtf()[:-1])
    assert w.status == TRUNCATED
    assert w.end is None


def test_rtf_magic_only_is_rejected():
    assert walk_rtf(magic_only("rtf")).status == REJECTED


def test_rtf_embedded_nul_is_corrupt():
    data = tiny_rtf().replace(b"Hello", b"Hel\x00lo")
    w = walk_rtf(data)
    assert w.status == CORRUPT


def test_rtf_stops_at_the_first_balanced_close():
    w = walk_rtf(b"{\\rtf1 } extra }")
    assert w.status == VALID
    assert w.end == 8
