"""Tests for engine.walk_midi — TDD: written before implementation."""

import struct

from engine.walk_midi import walk_midi
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import tiny_midi, magic_only


def test_valid_midi_end_is_after_last_track():
    data = tiny_midi()
    w = walk_midi(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_cut_short_is_truncated():
    w = walk_midi(tiny_midi()[:13])
    assert w.status == TRUNCATED
    assert w.end is None


def test_magic_only_is_rejected():
    assert walk_midi(magic_only("midi")).status == REJECTED


def test_track_without_end_of_track_event_is_corrupt():
    data = bytearray(tiny_midi())
    data[-3:] = b"\x00\x00\x00"
    w = walk_midi(bytes(data))
    assert w.status == CORRUPT


def test_format_zero_with_two_tracks_is_corrupt():
    data = bytearray(tiny_midi())
    struct.pack_into(">H", data, 10, 2)
    w = walk_midi(bytes(data))
    assert w.status == CORRUPT
