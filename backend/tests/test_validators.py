"""Tests for engine.validators — TDD: written before implementation."""

import pytest
from engine.validators import (
    validate_png, validate_jpeg, validate_pdf,
    validate_zip, validate_gif, validate_bmp,
)
from tests.helpers import tiny_png, tiny_bmp, tiny_gif, tiny_jpeg, tiny_pdf, tiny_zip


# ---------------------------------------------------------------------------
# Parametrized: valid, truncated, rejected for all six types
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("validator,build,truncate_at,reject_bytes", [
    (
        validate_png, tiny_png, 20,
        b"\x89PNG\r\n\x1a\nXXXXXXXXXXXXXXXXXXXXXXXX",   # valid sig, bad IHDR length != 13
    ),
    (
        validate_jpeg, tiny_jpeg, 10,
        b"\xff\xd8\xff\x00" + b"\x00" * 10,              # SOI + invalid first marker (0x00)
    ),
    (
        validate_pdf, tiny_pdf, 10,
        b"not a pdf at all",
    ),
    (
        validate_zip, tiny_zip, 20,
        b"PK\x03\x04" + bytes([0x40, 0x00]) + b"\x00" * 22,  # version > 63 -> rejected
    ),
    (
        validate_gif, tiny_gif, 10,
        b"GIF99a" + b"\x00" * 20,                        # bad header version -> rejected
    ),
    (
        validate_bmp, tiny_bmp, 10,
        b"BM" + b"\x00" * 56,                            # size field == 0 -> rejected
    ),
])
def test_valid_truncated_rejected(validator, build, truncate_at, reject_bytes, tmp_path):
    good = build()
    status, note = validator(good)
    assert status == "valid", f"{validator.__name__}: expected valid, got {status!r} ({note!r})"

    trunc = good[:truncate_at]
    status, note = validator(trunc)
    assert status == "truncated", f"{validator.__name__}: expected truncated, got {status!r} ({note!r})"

    status, note = validator(reject_bytes)
    assert status == "rejected", f"{validator.__name__}: expected rejected, got {status!r} ({note!r})"


# ---------------------------------------------------------------------------
# Damage tests (corrupt)
# ---------------------------------------------------------------------------

def test_png_bad_crc_is_corrupt():
    data = bytearray(tiny_png())
    # Flip a byte inside the IHDR CRC (last 4 bytes of the first chunk, at offset 29–32)
    data[29] ^= 0xFF
    status, note = validate_png(bytes(data))
    assert status == "corrupt", f"expected corrupt, got {status!r}"


def test_jpeg_bad_marker_after_first_is_corrupt():
    # Corrupt the second marker's id byte (index 21: 0xC0 -> 0x00).
    # The first marker (APP0 at index 3) is valid, so this is CORRUPT not REJECTED.
    data = bytearray(tiny_jpeg())
    data[21] = 0x00
    status, note = validate_jpeg(bytes(data))
    assert status == "corrupt", f"expected corrupt, got {status!r}"


def test_pdf_without_startxref_is_corrupt():
    # Remove startxref so the PDF has %%EOF but no startxref cross-ref pointer.
    bad = tiny_pdf().replace(b"startxref", b"XXXXXXXXX")
    status, note = validate_pdf(bad)
    assert status == "corrupt", f"expected corrupt, got {status!r}"


def test_gif_unknown_block_id_is_corrupt():
    # Replace the first block id (0x2C image block at offset 13) with 0x99.
    data = bytearray(tiny_gif())
    data[13] = 0x99
    status, note = validate_gif(bytes(data))
    assert status == "corrupt", f"expected corrupt, got {status!r}"
