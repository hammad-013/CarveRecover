"""Tests for ZIP subtype identification and pipeline type filtering."""

import pytest

from engine.pipeline import scan_image
from engine.models import ScanConfig, VALID
from engine.walk_zip import identify_zip
from tests.helpers import SAMPLES, zip_with, write_image


@pytest.mark.parametrize("subtype", ["docx", "xlsx", "pptx", "odt", "jar", "apk", "zip"])
def test_identify_zip_subtypes(subtype):
    assert identify_zip(zip_with(SAMPLES[subtype])) == subtype


def test_apk_wins_over_jar_because_it_has_a_manifest_too():
    assert identify_zip(zip_with(SAMPLES["apk"])) == "apk"


def test_bad_zip_falls_back_to_zip():
    assert identify_zip(b"PK\x03\x04not really a zip") == "zip"


def test_docx_zip_without_content_types_is_plain_zip():
    data = zip_with({"word/document.xml": "x"})
    assert identify_zip(data) == "zip"


def _scan(tmp_path, types):
    data = zip_with(SAMPLES["docx"])
    img = tmp_path / "img.bin"
    write_image(img, 4096, [(512, data)])
    result = scan_image(img, ScanConfig(types=types, sector_aligned=True, chunk_size=4096))
    return result.candidates


def test_pipeline_keeps_docx_when_docx_selected(tmp_path):
    candidates = _scan(tmp_path, ["docx"])
    assert len(candidates) == 1
    assert candidates[0].file_type == "docx"
    assert candidates[0].status == VALID


def test_pipeline_drops_docx_when_xlsx_selected(tmp_path):
    assert _scan(tmp_path, ["xlsx"]) == []
