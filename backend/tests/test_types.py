"""Tests for engine.types — TYPES table and carvers_for."""

import pytest
from engine.types import TYPES, carvers_for
from engine.registry import REGISTRY


def test_carvers_for_deduplicates():
    result = carvers_for(["docx", "xlsx", "zip"])
    assert [c.id for c in result] == ["zip"]


def test_there_are_29_types_and_all_carvers_exist():
    assert len(TYPES) == 29
    for tid, (label, group, carver_ids) in TYPES.items():
        for cid in carver_ids:
            assert cid in REGISTRY, f"type {tid!r} references carver {cid!r} not in REGISTRY"


def test_unknown_type():
    with pytest.raises(ValueError, match="unknown type"):
        carvers_for(["nope"])


def test_tiff_uses_two_carvers():
    result = carvers_for(["tiff"])
    assert [c.id for c in result] == ["tiff_le", "tiff_be"]
