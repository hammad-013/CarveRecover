

import pytest
from engine.scanner import find_headers
from engine.models import FileType, Hit


def ft(id_, magic, magic_offset=0, header_length=16):
    return FileType(
        id=id_,
        label=id_,
        group="Test",
        magic=magic,
        header_length=header_length,
        magic_offset=magic_offset,
    )


def test_single_hit(tmp_path):
    img = tmp_path / "img.bin"
    data = bytearray(1024)
    data[512:515] = b"\xAB\xCD\xEF"
    img.write_bytes(bytes(data))

    hits = find_headers(img, [ft("x", b"\xAB\xCD\xEF")], chunk_size=4096, sector_aligned=False)
    assert hits == [Hit("x", 512)]


def test_alignment_filter(tmp_path):
    img = tmp_path / "img.bin"
    data = bytearray(1024)
    data[100:103] = b"\xAA\xBB\xCC"   # not aligned
    data[512:515] = b"\xAA\xBB\xCC"   # aligned
    img.write_bytes(bytes(data))

    hits = find_headers(img, [ft("y", b"\xAA\xBB\xCC")], chunk_size=4096, sector_aligned=True)
    assert hits == [Hit("y", 512)]


def test_magic_crossing_chunk_boundary_found_once(tmp_path):
    """Magic that straddles a chunk boundary is found exactly once."""
    magic = b"\x01\x02\x03\x04"
    img = tmp_path / "img.bin"
    data = bytearray(1024)
    data[510:514] = magic
    img.write_bytes(bytes(data))

    hits = find_headers(
        img,
        [ft("z", magic)],
        chunk_size=513,
        sector_aligned=False,
    )
    assert len(hits) == 1
    assert hits[0] == Hit("z", 510)


def test_start_and_end_of_file(tmp_path):
    magic = b"\xFF\xD8"
    img = tmp_path / "img.bin"
    data = bytearray(1024)
    data[0:2] = magic
    data[1022:1024] = magic
    img.write_bytes(bytes(data))

    hits = find_headers(img, [ft("j", magic)], chunk_size=4096, sector_aligned=False)
    offsets = [h.offset for h in hits]
    assert 0 in offsets
    assert 1022 in offsets


def test_two_types_sorted(tmp_path):
    img = tmp_path / "img.bin"
    data = bytearray(2048)
    data[1024:1027] = b"\x11\x22\x33"
    data[256:259] = b"\xAA\xBB\xCC"
    img.write_bytes(bytes(data))

    types = [ft("first", b"\x11\x22\x33"), ft("second", b"\xAA\xBB\xCC")]
    hits = find_headers(img, types, chunk_size=4096, sector_aligned=False)
    assert hits[0].offset < hits[1].offset
    ids = {h.type_id for h in hits}
    assert ids == {"first", "second"}


def test_empty_and_no_hits(tmp_path):
    empty = tmp_path / "empty.bin"
    empty.write_bytes(b"")
    assert find_headers(empty, [ft("x", b"\xAB\xCD")], chunk_size=512, sector_aligned=False) == []

    no_match = tmp_path / "noise.bin"
    no_match.write_bytes(bytes(512))
    assert find_headers(no_match, [ft("x", b"\xAB\xCD")], chunk_size=512, sector_aligned=False) == []


def test_magic_offset(tmp_path):
    """FileType with magic_offset=4 (MP4 'ftyp'): start = match_pos - magic_offset."""
    magic = b"ftyp"
    ftype = FileType(
        id="x", label="X", group="Other",
        magic=magic, header_length=8, magic_offset=4,
    )
    img = tmp_path / "img.bin"
    data = bytearray(512)
    data[8:12] = magic
    img.write_bytes(bytes(data))

    hits = find_headers(img, [ftype], chunk_size=4096, sector_aligned=False)
    assert len(hits) == 1
    assert hits[0].offset == 4 
