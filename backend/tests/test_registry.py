"""Tests for engine.registry."""
import pytest
from engine.registry import REGISTRY, get_types, longest_magic



def test_registry_has_six_entries():
    assert len(REGISTRY) == 21

def test_registry_ids_match_keys():
    assert REGISTRY.keys() == {t.id for t in REGISTRY.values()}

def test_registry_ids_are_expected():
    assert set(REGISTRY.keys()) == {
        "jpeg", "png", "gif", "bmp", "pdf", "zip",
        "riff", "sqlite", "7z", "rtf", "iso_bmff", "gzip",
        "elf", "ogg", "midi", "ole2", "tiff_le", "tiff_be",
        "mp3_id3", "mp3_sync", "pe",
    }


def test_magic_bytes_non_empty():
    for ft in REGISTRY.values():
        assert len(ft.magic) > 0, f"{ft.id} has empty magic"

def test_jpeg_magic_first_byte():
    assert REGISTRY["jpeg"].magic[0] == 0xFF

def test_png_magic():
    assert REGISTRY["png"].magic == bytes.fromhex("89504e470d0a1a0a")

def test_gif_magic_first_byte():
    assert REGISTRY["gif"].magic[0] == ord("G")

def test_bmp_magic():
    assert REGISTRY["bmp"].magic == b"BM"

def test_pdf_magic():
    assert REGISTRY["pdf"].magic == b"%PDF-"

def test_zip_magic_first_byte():
    assert REGISTRY["zip"].magic[0] == 0x50   # 'P'


def test_header_lengths():
    expected = {"jpeg": 3, "png": 8, "gif": 6, "bmp": 2, "pdf": 5, "zip": 4}
    for tid, length in expected.items():
        assert REGISTRY[tid].header_length == length, f"{tid} header_length wrong"


def test_get_types_empty():
    assert get_types([]) == []

def test_get_types_known():
    result = get_types(["png", "jpeg"])
    assert len(result) == 2
    ids = {ft.id for ft in result}
    assert ids == {"png", "jpeg"}

def test_get_types_unknown_raises():
    with pytest.raises(ValueError, match="unknown file type: zzz"):
        get_types(["png", "zzz"])

def test_get_types_all_six():
    core = ["jpeg", "png", "gif", "bmp", "pdf", "zip"]
    result = get_types(core)
    assert len(result) == 6


def test_longest_magic_empty_raises():
    with pytest.raises(ValueError):
        longest_magic([])

def test_longest_magic_png_jpeg():
    result = longest_magic(get_types(["png", "jpeg"]))
    assert result == 8

def test_longest_magic_single():
    result = longest_magic(get_types(["bmp"]))
    assert result == 2   # BM = 2 bytes

def test_longest_magic_all():
    result = longest_magic(list(REGISTRY.values()))
    assert result == 16
