import pytest
from pydantic import ValidationError
from app.schemas import ScanCreate


def test_scan_create_rejects_unknown_type():
    with pytest.raises(ValidationError):
        ScanCreate(types=["jpeg", "nope"])


def test_scan_create_removes_duplicates_and_sets_defaults():
    s = ScanCreate(types=["png", "png", "jpeg"])
    assert s.types == ["png", "jpeg"] and s.sector_aligned and s.max_file_size == 10 * 1024 * 1024


@pytest.mark.parametrize("size", [0, 1023, 100 * 1024 * 1024 + 1])
def test_max_file_size_bounds(size):
    with pytest.raises(ValidationError):
        ScanCreate(types=["png"], max_file_size=size)


def test_empty_type_list_is_rejected():
    with pytest.raises(ValidationError):
        ScanCreate(types=[])
