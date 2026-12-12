"""Tests for engine.models dataclasses."""
import pytest
from dataclasses import FrozenInstanceError
from engine.models import (
    VALID, CORRUPT, TRUNCATED, SIZE_GUESSED, REJECTED,
    FileType, ScanConfig, Hit, EndResult,
    Candidate as EngineCandidate,
    RecoveredFile as EngineRecoveredFile,
    Walk,
)
from app.models import Candidate, RecoveredFile, Scan
from tests.conftest import make_scan
from sqlalchemy.exc import IntegrityError


def test_status_strings():
    assert VALID        == "valid"
    assert CORRUPT      == "corrupt"
    assert TRUNCATED    == "truncated"
    assert SIZE_GUESSED == "size_guessed"
    assert REJECTED     == "rejected"


def test_candidate_size():
    c = EngineCandidate("png", 100, 160, VALID, "", 8)
    assert c.size_bytes == 60

def test_candidate_size_zero():
    c = EngineCandidate("jpeg", 0, 0, TRUNCATED, "empty", 3)
    assert c.size_bytes == 0

def test_candidate_size_large():
    c = EngineCandidate("zip", 0, 10 * 1024 * 1024, VALID, "", 4)
    assert c.size_bytes == 10 * 1024 * 1024


def test_filetype_is_frozen():
    ft = FileType("png", "PNG", "Images", b"\x89PNG", 4)
    with pytest.raises(FrozenInstanceError):
        ft.id = "jpeg"

def test_hit_is_frozen():
    h = Hit("jpeg", 1024)
    with pytest.raises(FrozenInstanceError):
        h.offset = 2048

def test_endresult_is_frozen():
    er = EndResult(end=4096, found=True, method="footer")
    with pytest.raises(FrozenInstanceError):
        er.end = 0


def test_scanconfig_defaults():
    cfg = ScanConfig(types=["jpeg", "png"])
    assert cfg.sector_aligned  is True
    assert cfg.max_file_size   == 10 * 1024 * 1024
    assert cfg.chunk_size      == 4 * 1024 * 1024
    assert cfg.max_candidates  == 5000

def test_scanconfig_override():
    cfg = ScanConfig(types=[], sector_aligned=False, max_file_size=1024)
    assert cfg.sector_aligned is False
    assert cfg.max_file_size  == 1024


def test_filetype_magic_offset_default():
    ft = FileType("bmp", "BMP", "Images", b"BM", 2)
    assert ft.magic_offset == 0

def test_filetype_magic_offset_explicit():
    ft = FileType("custom", "Custom", "Other", b"\x00\x01", 2, magic_offset=4)
    assert ft.magic_offset == 4


def test_candidate_is_mutable():
    c = EngineCandidate("gif", 0, 512, VALID, "", 4)
    c.status = CORRUPT
    assert c.status == CORRUPT

def test_recovered_file_is_mutable():
    r = EngineRecoveredFile("/tmp/out.bin", 512, "abc", "def")
    r.path = "/tmp/other.bin"
    assert r.path == "/tmp/other.bin"


def test_walk_defaults():
    w = Walk(100, VALID)
    assert w.note == ""
    assert w.certain is True

def test_walk_is_frozen():
    w = Walk(100, VALID)
    with pytest.raises(FrozenInstanceError):
        w.end = 200


def test_models_round_trip(db):
    scan = make_scan(db)
    c = Candidate(scan_id=scan.id, file_type="jpeg", start_offset=0, end_offset=5, size_bytes=5,
                  status="valid", note="", header_length=3)
    db.add(c); db.commit()
    assert db.get(Scan, scan.id).types == ["jpeg"] and c.recovered is None

def test_one_recovery_per_candidate(db):
    scan = make_scan(db)
    c = Candidate(scan_id=scan.id, file_type="jpeg", start_offset=0, end_offset=5, size_bytes=5,
                  status="valid", note="", header_length=3)
    db.add(c); db.commit()
    db.add(RecoveredFile(candidate_id=c.id, storage_name="x"*32, size_bytes=5, sha256="0"*64, sha512="0"*128)); db.commit()
    db.add(RecoveredFile(candidate_id=c.id, storage_name="y"*32, size_bytes=5, sha256="0"*64, sha512="0"*128))
    with pytest.raises(IntegrityError):
        db.commit()

def test_deleting_a_scan_deletes_its_candidates(db):
    scan = make_scan(db)
    db.add(Candidate(scan_id=scan.id, file_type="png", start_offset=0, end_offset=5, size_bytes=5,
                     status="valid", note="", header_length=8)); db.commit()
    db.delete(scan); db.commit()
    assert db.query(Candidate).count() == 0
