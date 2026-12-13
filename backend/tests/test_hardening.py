
import hashlib
import json
import struct
from pathlib import Path

import pytest

from engine.pipeline import scan_image
from engine.evaluate import evaluate
from engine.models import ScanConfig, VALID, REJECTED
from engine.carver import carve_candidate, build_candidate
from engine.models import Candidate
from tests.helpers import (
    tiny_png, tiny_bmp, tiny_gif, tiny_jpeg, tiny_pdf, tiny_zip, write_image,
)


API = "/api/v1"
ALL = ["jpeg", "png", "pdf", "zip", "gif", "bmp"]


def upload(client, data, name="img.dd"):
    return client.post(f"{API}/images", files={"file": (name, data, "application/octet-stream")})


def sample_image():
    data = bytearray(65536)
    for off, blob in [(1024, tiny_png()), (8192, tiny_bmp()), (16384, tiny_zip()), (32768, tiny_gif())]:
        data[off:off + len(blob)] = blob
    return bytes(data)


def start_scan(client, image_id, types=ALL):
    return client.post(f"{API}/images/{image_id}/scans", json={"types": types})


def test_integration_recall_and_precision():
    from tools.make_test_image import build_image

    image_path = Path(__file__).parent / "test_image.bin"
    truth_path = Path(__file__).parent / "ground_truth.json"

    truth = build_image(20 * 1024 * 1024, seed=1, out_path=image_path)

    config = ScanConfig(
        types=["jpeg", "png", "pdf", "zip", "gif", "bmp"],
        sector_aligned=True,
        chunk_size=4096,
        max_file_size=10 * 1024 * 1024,
    )
    result = scan_image(image_path, config)
    metrics = evaluate(result.candidates, truth, image_path)

    assert metrics["recall"] == 1.0, (
        f"recall={metrics['recall']:.3f}; mismatches: {metrics['mismatches']}"
    )
    assert metrics["precision"] == 1.0, (
        f"precision={metrics['precision']:.3f}; mismatches: {metrics['mismatches']}"
    )

def _make_image(tmp_path, size, pieces):
    data = bytearray(b"\xaa\x55" * (size // 2 + 1))[:size]
    for offset, blob in pieces:
        data[offset:offset + len(blob)] = blob
    p = tmp_path / "image.bin"
    p.write_bytes(bytes(data))
    return p


def _config(**kw):
    base = dict(types=["png"], sector_aligned=False)
    base.update(kw)
    return ScanConfig(**base)


def test_missing_image_raises(tmp_path):
    """scan_image on a nonexistent path raises FileNotFoundError."""
    missing = tmp_path / "nope.bin"
    with pytest.raises(FileNotFoundError):
        scan_image(missing, _config())



def test_empty_image(tmp_path):
    img = tmp_path / "empty.bin"
    img.write_bytes(b"")
    result = scan_image(img, _config())
    assert result.candidates == []



def test_image_smaller_than_magic(tmp_path):
    img = tmp_path / "tiny.bin"
    img.write_bytes(bytes.fromhex("89504e47"))
    result = scan_image(img, _config())
    assert result.candidates == []

def test_chunk_size_too_small(tmp_path):
    img = tmp_path / "x.bin"
    img.write_bytes(bytes(512))
    with pytest.raises(ValueError):
        scan_image(img, ScanConfig(types=["png"], chunk_size=512))


def test_candidate_end_clamped(tmp_path):
    png = tiny_png()
    img = tmp_path / "img.bin"
    img.write_bytes(png[:20])

    from engine.models import Hit
    from engine.registry import REGISTRY
    ftype = REGISTRY["png"]
    hit = Hit("png", 0)
    file_size = 20

    with open(img, "rb") as f:
        c = build_candidate(f, hit, ftype, file_size, _config(types=["png"]))
    assert c.end_offset <= file_size



def test_zero_length_candidate_never_created(tmp_path):
    png = tiny_png()
    img = _make_image(tmp_path, 4096, [(512, png)])
    result = scan_image(img, _config(types=["png"]))
    for c in result.candidates:
        assert c.size_bytes > 0



def test_thousands_of_bm_hits_capped(tmp_path):
    bmp = tiny_bmp()
    size = 20 * 1024
    pieces = [(i * 512, bmp) for i in range(20) if i * 512 + len(bmp) <= size]
    img = _make_image(tmp_path, size, pieces)

    result = scan_image(img, ScanConfig(
        types=["bmp"], sector_aligned=True, max_candidates=5,
    ))
    assert len(result.candidates) <= 5
    assert result.limit_reached is True

def test_engine_never_writes_to_image(tmp_path):
    png = tiny_png()
    img = _make_image(tmp_path, 4096, [(512, png)])
    before = hashlib.sha256(img.read_bytes()).hexdigest()
    scan_image(img, _config(types=["png"]))
    after = hashlib.sha256(img.read_bytes()).hexdigest()
    assert before == after


def test_carved_file_name_is_random_and_inside_out_dir(tmp_path):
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
    rf = carve_candidate(img, candidate, out_dir)
    assert rf.path.parent == out_dir
    name = rf.path.name
    assert name.endswith(".bin")
    assert len(name) == 36
    assert all(c in "0123456789abcdef" for c in name[:-4])



def _make_jpeg_with_thumbnail():
    thumb = tiny_jpeg()
    app1_data = b"Exif\x00\x00" + thumb
    app1_len = 2 + len(app1_data)
    app1_seg = bytes([0xFF, 0xE1]) + struct.pack(">H", app1_len) + app1_data

    soi  = bytes.fromhex("ffd8")
    app0 = bytes.fromhex("ffe000104a46494600010100000100010000")
    sof0 = bytes.fromhex("ffc0000b080001000101011100")
    sos  = bytes.fromhex("ffda0008010100003f00") + bytes.fromhex("1234ff0056")
    eoi  = bytes.fromhex("ffd9")
    return soi + app0 + app1_seg + sof0 + sos + eoi


def test_improvement_jpeg_thumbnail(tmp_path):
    outer = _make_jpeg_with_thumbnail()
    img = tmp_path / "img.bin"
    img.write_bytes(outer)

    result = scan_image(img, ScanConfig(
        types=["jpeg"], sector_aligned=False, chunk_size=4096,
    ))

    assert len(result.candidates) == 1
    c = result.candidates[0]
    assert c.end_offset == len(outer), (
        f"end_offset={c.end_offset} expected={len(outer)}; "
        "thumbnail FF D9 was used as the end (improvement not active)"
    )
    assert c.status == VALID, f"status={c.status!r} note={c.note!r}"


def test_non_integer_id_is_422(client):
    r = client.get(f"{API}/images/abc")
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)

def test_responses_do_not_leak_storage_names(client, settings):
    img = upload(client, sample_image()).json()
    scan_id = start_scan(client, img["id"]).json()["scan_id"]
    bodies = [client.get(f"{API}/images/{img['id']}").text,
              client.get(f"{API}/scans/{scan_id}").text,
              client.get(f"{API}/scans/{scan_id}/candidates").text]
    assert all("stored_name" not in b and "storage" not in b for b in bodies)
