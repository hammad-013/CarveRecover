"""Evaluation reports and the three properties they must demonstrate."""

import io
import random
from contextlib import redirect_stdout

import pytest

from engine.evaluate import per_type_rows, weak_magic_survey, subtype_rows
from engine.models import ScanConfig
from engine.pipeline import scan_image
from engine.types import TYPES, carvers_for
from tools.make_test_image import build_image


@pytest.fixture(scope="module")
def planted_image(tmp_path_factory):
    path = tmp_path_factory.mktemp("eval") / "image.bin"
    with redirect_stdout(io.StringIO()):
        truth = build_image(20 * 1024 * 1024, seed=1, out_path=path)
    return path, truth


def _scan(image, types):
    return scan_image(image, ScanConfig(types=types, sector_aligned=True, chunk_size=4096))


def test_per_type_recall_is_1_for_valid_plants(planted_image):
    image, truth = planted_image
    result = _scan(image, list(TYPES))
    rows = per_type_rows(result.candidates, truth, image)

    assert len(rows) == 29
    missing = [row for row in rows if row["planted"] == 0]
    assert missing == [], f"types with no valid plant: {[row['type'] for row in missing]}"
    weak = [row for row in rows if row["recall"] < 1.0]
    assert weak == [], f"types below 100% recall: {weak}"


def test_subtype_accuracy_is_1(planted_image):
    image, truth = planted_image
    result = _scan(image, list(("docx", "xlsx", "pptx", "odt", "jar", "apk")))
    rows = subtype_rows(result.candidates, truth)

    assert {row["subtype"] for row in rows} == {"docx", "xlsx", "pptx", "odt", "jar", "apk"}
    assert all(row["planted"] == 1 for row in rows)
    assert all(row["accuracy"] == 1.0 for row in rows), rows


def test_weak_magic_dominated_by_two_byte_carvers(tmp_path):
    junk = tmp_path / "junk.bin"
    junk.write_bytes(random.Random(0).randbytes(4 * 1024 * 1024))

    carvers = carvers_for(list(TYPES))
    weak_ids = {ft.id for ft in carvers if len(ft.magic) <= 2}
    rows = weak_magic_survey(junk, carvers, sector_aligned=False)
    by_carver = {row["carver"]: row for row in rows}
    two_byte = sum(by_carver[carver]["hits"] for carver in weak_ids)
    others = sum(row["hits"] for row in rows if row["carver"] not in weak_ids)

    assert weak_ids == {"bmp", "pe", "mp3_sync"}
    assert by_carver["bmp"]["hits"] > 10
    assert by_carver["pe"]["hits"] > 10
    assert by_carver["mp3_sync"]["hits"] > 10
    assert two_byte > 10 * max(1, others), (two_byte, others)
    assert all(
        by_carver[carver]["rejected"] == by_carver[carver]["hits"]
        for carver in weak_ids
    )
