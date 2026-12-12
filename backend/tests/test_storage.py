from pathlib import Path
import pytest
from app.storage import new_storage_name, upload_path


def test_names_are_random_hex():
    n = new_storage_name()
    assert len(n) == 32 and set(n) <= set("0123456789abcdef") and n != new_storage_name()


def test_traversal_is_refused(settings):
    for bad in ["../evil", "a/b", "x"*32, "", "A"*32]:
        with pytest.raises(ValueError):
            upload_path(settings, bad)


def test_valid_name_stays_inside_storage(settings):
    p = upload_path(settings, new_storage_name())
    assert Path(settings.storage_dir).resolve() in p.resolve().parents
