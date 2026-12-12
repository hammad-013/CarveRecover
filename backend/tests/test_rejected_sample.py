"""Capped rejected-candidate samples keep UI/T6 evidence without the noise."""

import pytest

from engine.models import REJECTED, VALID, ScanConfig
from engine.pipeline import scan_image
from tests.helpers import magic_only, tiny_png, write_image


def _image(tmp_path, size, pieces):
    return write_image(tmp_path / "image.bin", size, pieces)


def test_rejected_sample_is_capped_and_counted(tmp_path):
    fake = magic_only("png")
    offsets = [5000, 8000, 11000, 14000, 17000]
    img = _image(tmp_path, 24576, [(off, fake) for off in offsets])

    result = scan_image(img, ScanConfig(
        types=["png"],
        sector_aligned=False,
        chunk_size=4096,
        max_rejected=2,
    ))

    assert result.candidates == []
    assert result.rejected_count == 5
    assert [c.start_offset for c in result.rejected_candidates] == offsets[:2]
    for c in result.rejected_candidates:
        assert c.status == REJECTED
        assert c.note, "rejected sample must keep the validator note"


def test_rejected_sample_does_not_consume_candidate_cap(tmp_path):
    fake = magic_only("png")
    valid = tiny_png()
    img = _image(tmp_path, 32768, [
        (1024, fake),
        (2048, fake),
        (3072, fake),
        (8192, valid),
    ])

    result = scan_image(img, ScanConfig(
        types=["png"],
        sector_aligned=False,
        chunk_size=4096,
        max_candidates=1,
        max_rejected=2,
    ))

    assert len(result.candidates) == 1
    assert result.candidates[0].start_offset == 8192
    assert result.candidates[0].status == VALID
    assert result.rejected_count == 3
    assert len(result.rejected_candidates) == 2
    assert result.limit_reached is True


def test_zero_cap_disables_sample_but_keeps_count(tmp_path):
    fake = magic_only("png")
    img = _image(tmp_path, 16384, [(4096, fake), (8192, fake)])

    result = scan_image(img, ScanConfig(
        types=["png"],
        sector_aligned=False,
        max_rejected=0,
    ))

    assert result.candidates == []
    assert result.rejected_count == 2
    assert result.rejected_candidates == []


def test_negative_max_rejected_raises(tmp_path):
    img = _image(tmp_path, 4096, [])

    with pytest.raises(ValueError):
        scan_image(img, ScanConfig(types=["png"], max_rejected=-1))
