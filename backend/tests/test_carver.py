

import hashlib
import pytest

from engine.carver import build_candidate, carve_candidate
from engine.models import Candidate, Hit, VALID, REJECTED, SIZE_GUESSED, CORRUPT
from engine.registry import REGISTRY
from tests.helpers import tiny_png, tiny_sqlite, write_image



def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _sha512(data: bytes) -> str:
    return hashlib.sha512(data).hexdigest()

def _make_config():
    from engine.models import ScanConfig
    return ScanConfig(types=["png"], max_file_size=10 * 1024 * 1024)



def test_valid_png(tmp_path):
    png = tiny_png()
    img = tmp_path / "img.bin"
    write_image(img, len(png), [(0, png)])
    hit = Hit("png", 0)
    ftype = REGISTRY["png"]

    with open(img, "rb") as f:
        c = build_candidate(f, hit, ftype, len(png), _make_config())

    assert c.status == VALID
    assert c.start_offset == 0
    assert c.end_offset == len(png)


def test_missing_end_is_size_guessed(tmp_path):
    png = tiny_png()
    truncated = png[:30]  
    img = tmp_path / "img.bin"
    write_image(img, len(truncated), [(0, truncated)])
    hit = Hit("png", 0)
    ftype = REGISTRY["png"]

    with open(img, "rb") as f:
        c = build_candidate(f, hit, ftype, len(truncated), _make_config())

    assert c.status == SIZE_GUESSED


def test_fake_header_is_rejected(tmp_path):
    junk = bytes.fromhex("89504e470d0a1a0a") + b"\x00" * 60
    img = tmp_path / "img.bin"
    write_image(img, len(junk), [(0, junk)])
    hit = Hit("png", 0)
    ftype = REGISTRY["png"]

    with open(img, "rb") as f:
        c = build_candidate(f, hit, ftype, len(junk), _make_config())

    assert c.status == REJECTED


def test_damaged_png_is_corrupt(tmp_path):
    png = bytearray(tiny_png())
    png[29] ^= 0xFF
    img = tmp_path / "img.bin"
    write_image(img, len(png), [(0, bytes(png))])
    hit = Hit("png", 0)
    ftype = REGISTRY["png"]

    with open(img, "rb") as f:
        c = build_candidate(f, hit, ftype, len(png), _make_config())

    assert c.status == CORRUPT


def test_corrupt_with_no_known_end_is_still_corrupt_not_size_guessed(tmp_path):
    data = bytearray(tiny_sqlite())
    data[18] = 9
    img = tmp_path / "img.bin"
    write_image(img, len(data), [(0, bytes(data))])
    hit = Hit("sqlite", 0)
    ftype = REGISTRY["sqlite"]

    from engine.models import ScanConfig
    with open(img, "rb") as f:
        c = build_candidate(f, hit, ftype, len(data), ScanConfig(types=["sqlite"]))
    assert c.status == CORRUPT


def test_carve_matches_source(tmp_path):
    png = tiny_png()
    img = tmp_path / "source.bin"
    img.write_bytes(png)
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    candidate = Candidate(
        file_type="png",
        start_offset=0,
        end_offset=len(png),
        status=VALID,
        note="",
        header_length=8,
    )

    img_hash_before = _sha256(img.read_bytes())
    rf = carve_candidate(img, candidate, out_dir)
    img_hash_after = _sha256(img.read_bytes())

    carved = rf.path.read_bytes()
    assert carved == png

    assert rf.sha256 == _sha256(png)
    assert rf.sha512 == _sha512(png)
    assert rf.size_bytes == len(png)

    assert rf.path.parent == out_dir

    assert img_hash_before == img_hash_after


def test_two_carves_get_different_names(tmp_path):
    png = tiny_png()
    img = tmp_path / "source.bin"
    img.write_bytes(png)
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    candidate = Candidate(
        file_type="png",
        start_offset=0,
        end_offset=len(png),
        status=VALID,
        note="",
        header_length=8,
    )

    rf1 = carve_candidate(img, candidate, out_dir)
    rf2 = carve_candidate(img, candidate, out_dir)

    assert rf1.path != rf2.path


def test_range_past_image_end_is_refused(tmp_path):
    png = tiny_png()
    img = tmp_path / "source.bin"
    img.write_bytes(png)
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    candidate = Candidate(
        file_type="png",
        start_offset=0,
        end_offset=len(png) + 100,
        status=VALID,
        note="",
        header_length=8,
    )

    with pytest.raises(ValueError):
        carve_candidate(img, candidate, out_dir)
