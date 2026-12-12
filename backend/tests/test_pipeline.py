
import pytest

from engine.pipeline import scan_image
from engine.models import ScanConfig, VALID, REJECTED
from tests.helpers import tiny_png, tiny_bmp, tiny_gif, tiny_zip, write_image



def _make_image(tmp_path, size, pieces):
    data = bytearray(b"\xaa\x55" * (size // 2 + 1))[:size]
    for offset, blob in pieces:
        data[offset:offset + len(blob)] = blob
    p = tmp_path / "image.bin"
    p.write_bytes(bytes(data))
    return p


def test_finds_all_planted(tmp_path):
    png = tiny_png()
    bmp = tiny_bmp()
    z   = tiny_zip()
    gif = tiny_gif()

    img = _make_image(tmp_path, 65536, [
        (1024,  png),
        (8192,  bmp),
        (16384, z),
        (32768, gif),
    ])

    config = ScanConfig(
        types=["png", "bmp", "zip", "gif"],
        sector_aligned=True,
        chunk_size=4096,
    )
    result = scan_image(img, config)

    assert len(result.candidates) == 4, (
        f"Expected 4 candidates, got {len(result.candidates)}: "
        + ", ".join(f"{c.file_type}@{c.start_offset}({c.status})" for c in result.candidates)
    )
    offsets = [c.start_offset for c in result.candidates]
    assert offsets == sorted(offsets)
    for c in result.candidates:
        assert c.status == VALID, f"{c.file_type}@{c.start_offset} status={c.status!r} note={c.note!r}"


def test_zip_is_one_candidate_not_three(tmp_path):
    z = tiny_zip()  
    img = _make_image(tmp_path, 4096, [(512, z)])

    config = ScanConfig(types=["zip"], sector_aligned=True, chunk_size=4096)
    result = scan_image(img, config)

    zip_candidates = [c for c in result.candidates if c.file_type == "zip"]
    assert len(zip_candidates) == 1


def test_progress_is_monotonic_and_completes(tmp_path):
    img = _make_image(tmp_path, 65536, [])

    config = ScanConfig(types=["png"], sector_aligned=False, chunk_size=4096)
    seen = []
    scan_image(img, config, progress=seen.append)

    assert seen, "progress was never called"
    for i in range(1, len(seen)):
        assert seen[i] > seen[i - 1], f"progress not monotonic at index {i}"
    assert seen[-1] == 65536


def test_bad_config(tmp_path):
    img = _make_image(tmp_path, 1024, [])
    config = ScanConfig(types=[], sector_aligned=False)
    with pytest.raises(ValueError):
        scan_image(img, config)


def test_candidate_cap(tmp_path):
    png = tiny_png()
    img = _make_image(tmp_path, 65536, [
        (512,  png),
        (4096, png),
        (8192, png),
        (16384, png),
    ])

    config = ScanConfig(types=["png"], sector_aligned=True, chunk_size=4096, max_candidates=2)
    result = scan_image(img, config)

    assert len(result.candidates) == 2
    assert result.limit_reached is True


def test_rejected_sample_is_capped_and_counted(tmp_path):
    fakes = [(1024 * i, bytes.fromhex("ffd8ff") + bytes(100)) for i in range(1, 6)]
    img = write_image(tmp_path / "i.dd", 16384, fakes)
    r = scan_image(img, ScanConfig(types=["jpeg"], max_rejected=2))
    assert [c.status for c in r.candidates] == [REJECTED, REJECTED]
    assert r.rejected_total == 5

def test_zero_cap_keeps_none_but_still_counts(tmp_path):
    fakes = [(1024 * i, bytes.fromhex("ffd8ff") + bytes(100)) for i in range(1, 6)]
    img = write_image(tmp_path / "i.dd", 16384, fakes)
    r = scan_image(img, ScanConfig(types=["jpeg"], max_rejected=0))
    assert r.candidates == [] and r.rejected_total == 5

def test_fake_header_does_not_swallow_a_real_zip(tmp_path):
    fake = bytes.fromhex("504b0304") + bytes(100)
    img = write_image(tmp_path / "i.dd", 16384, [(1024, fake), (4096, tiny_zip())])
    r = scan_image(img, ScanConfig(types=["zip"]))
    assert [(c.start_offset, c.status) for c in r.candidates if c.status != REJECTED] == [(4096, VALID)]
