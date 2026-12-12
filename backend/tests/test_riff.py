"""Tests for engine.walk_riff — TDD: written before implementation."""

import struct
import pytest

from engine.walk_riff import walk_riff, identify_riff
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import riff, riff_chunk, tiny_wav, tiny_webp, tiny_avi, magic_only


def test_identify_riff():
    assert identify_riff(tiny_wav())  == "wav"
    assert identify_riff(tiny_avi())  == "avi"
    assert identify_riff(tiny_webp()) == "webp"


def test_magic_only_is_rejected():
    assert walk_riff(magic_only("riff")).status == REJECTED


def test_wav_without_fmt_is_corrupt():
    data = riff(b"WAVE", riff_chunk(b"data", bytes(4)))
    w = walk_riff(data)
    assert w.status == CORRUPT


def test_chunk_overshooting_container_is_corrupt():
    wav = bytearray(tiny_wav())
    struct.pack_into("<I", wav, 16, 1000)
    w = walk_riff(bytes(wav))
    assert w.status == CORRUPT
    assert w.end is not None


def test_end_is_total_size():
    wav = tiny_wav()
    data = wav + bytes(50)
    w = walk_riff(data)
    assert w.status == VALID
    assert w.end == len(wav)


def test_wav_cut_short_is_truncated():
    wav = tiny_wav()
    w = walk_riff(wav[:20])
    assert w.status == TRUNCATED
    assert w.end is None


def test_webp_first_chunk_must_be_vp8():
    data = riff(b"WEBP", riff_chunk(b"EXIF", bytes(6)))
    w = walk_riff(data)
    assert w.status == CORRUPT


def test_avi_first_chunk_must_be_list_hdrl():
    data = riff(b"AVI ", riff_chunk(b"JUNK", bytes(4)))
    w = walk_riff(data)
    assert w.status == CORRUPT
