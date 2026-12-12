"""Tests for engine.walkers — finder_from_walker and validator_from_walker."""

from engine.walkers import finder_from_walker, validator_from_walker
from engine.models import Walk, EndResult, VALID, CORRUPT, REJECTED
import io


def _fake_file(data: bytes):
    return io.BytesIO(data)


def test_valid_walk_finder():
    walker = lambda data: Walk(100, VALID)
    finder = finder_from_walker(walker)
    f = _fake_file(bytes(200))
    result = finder(f, start=10, limit=210)
    assert result == EndResult(110, True, "structure")


def test_valid_walk_validator():
    walker = lambda data: Walk(100, VALID, note="ok")
    validator = validator_from_walker(walker)
    assert validator(bytes(100)) == (VALID, "ok")


def test_none_end_walk_finder():
    walker = lambda data: Walk(None, CORRUPT)
    finder = finder_from_walker(walker)
    f = _fake_file(bytes(200))
    result = finder(f, start=0, limit=200)
    assert result == EndResult(200, False, "max_size")


def test_rejected_walk_finder():
    walker = lambda data: Walk(100, REJECTED)
    finder = finder_from_walker(walker)
    f = _fake_file(bytes(200))
    result = finder(f, start=0, limit=200)
    assert result == EndResult(200, False, "max_size")


def test_corrupt_uncertain_finder():
    walker = lambda data: Walk(100, CORRUPT, certain=False)
    finder = finder_from_walker(walker)
    f = _fake_file(bytes(200))
    result = finder(f, start=0, limit=200)
    assert result == EndResult(200, False, "max_size")


def test_corrupt_certain_finder():
    walker = lambda data: Walk(100, CORRUPT, certain=True)
    finder = finder_from_walker(walker)
    f = _fake_file(bytes(200))
    result = finder(f, start=5, limit=205)
    assert result == EndResult(105, True, "structure")
