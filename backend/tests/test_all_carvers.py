"""Cross-carver regression net: every tier-1–3 walker gets the same five checks."""

import pytest

from engine.endfinders import END_FINDERS
from engine.registry import REGISTRY
from engine.walk_7z import walk_7z
from engine.walk_elf import walk_elf
from engine.walk_gzip import walk_gzip
from engine.walk_iso_bmff import walk_iso_bmff
from engine.walk_midi import walk_midi
from engine.walk_mp3 import walk_mp3
from engine.walk_ole2 import walk_ole2
from engine.walk_ogg import walk_ogg
from engine.walk_pe import walk_pe
from engine.walk_riff import walk_riff
from engine.walk_rtf import walk_rtf
from engine.walk_sqlite import walk_sqlite
from engine.walk_tiff import walk_tiff
from engine.models import VALID, TRUNCATED, REJECTED
from tests.helpers import (
    magic_only, run, tiny_7z, tiny_elf, tiny_gzip, tiny_mp4, tiny_mp3, tiny_midi,
    tiny_ole2, tiny_ogg, tiny_pe, tiny_rtf, tiny_sqlite, tiny_tiff, tiny_wav,
)

CARVERS = {
    "riff": (tiny_wav, walk_riff),
    "sqlite": (tiny_sqlite, walk_sqlite),
    "7z": (tiny_7z, walk_7z),
    "rtf": (tiny_rtf, walk_rtf),
    "iso_bmff": (tiny_mp4, walk_iso_bmff),
    "gzip": (tiny_gzip, walk_gzip),
    "elf": (tiny_elf, walk_elf),
    "ogg": (tiny_ogg, walk_ogg),
    "midi": (tiny_midi, walk_midi),
    "ole2": (tiny_ole2, walk_ole2),
    "tiff_le": (tiny_tiff, walk_tiff),
    "tiff_be": (lambda: tiny_tiff(True), walk_tiff),
    "mp3_id3": (lambda: tiny_mp3(True), walk_mp3),
    "mp3_sync": (tiny_mp3, walk_mp3),
    "pe": (tiny_pe, walk_pe),
}


@pytest.mark.parametrize("carver_id", CARVERS)
def test_sample_is_valid(carver_id):
    build, walker = CARVERS[carver_id]
    sample = build()
    w = walker(sample)
    assert w.status == VALID, f"{carver_id}: {w}"
    assert w.end == len(sample)


@pytest.mark.parametrize("carver_id", CARVERS)
def test_cut_short_is_truncated(carver_id):
    build, walker = CARVERS[carver_id]
    sample = build()[:-2]
    w = walker(sample)
    assert w.status == TRUNCATED, f"{carver_id}: {w}"
    assert w.end is None


@pytest.mark.parametrize("carver_id", CARVERS)
def test_magic_only_is_rejected(carver_id):
    _build, walker = CARVERS[carver_id]
    w = walker(magic_only(carver_id))
    assert w.status == REJECTED, f"{carver_id}: {w}"


@pytest.mark.parametrize("carver_id", CARVERS)
def test_registry_magic_matches_the_sample(carver_id):
    build, _walker = CARVERS[carver_id]
    sample = build()
    ftype = REGISTRY[carver_id]
    magic = sample[ftype.magic_offset:ftype.magic_offset + len(ftype.magic)]
    assert magic == ftype.magic, f"{carver_id}: sample magic {magic.hex()} != {ftype.magic.hex()}"
    assert len(sample) >= ftype.header_length


@pytest.mark.parametrize("carver_id", CARVERS)
def test_end_finder_stops_before_junk(carver_id, tmp_path):
    build, _walker = CARVERS[carver_id]
    sample = build()
    result = run(END_FINDERS[carver_id], tmp_path, sample + bytes(256))
    assert result.found is True, f"{carver_id}: finder fell back to max_size"
    assert result.end == len(sample), f"{carver_id}: end={result.end}, sample={len(sample)}"
