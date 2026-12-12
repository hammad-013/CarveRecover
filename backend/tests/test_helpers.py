"""Tests for tests.helpers file builders."""
from tests.helpers import (
    tiny_png, tiny_bmp, tiny_gif, tiny_jpeg, tiny_pdf, tiny_zip,
)


def test_tiny_png_magic():
    assert tiny_png()[:8] == bytes.fromhex("89504e470d0a1a0a")


def test_tiny_bmp_magic():
    assert tiny_bmp()[:2] == b"BM"


def test_tiny_gif_magic():
    assert tiny_gif()[:6] == b"GIF89a"


def test_tiny_jpeg_magic():
    assert tiny_jpeg()[:3] == bytes.fromhex("ffd8ff")


def test_tiny_pdf_magic():
    assert tiny_pdf()[:5] == b"%PDF-"


def test_tiny_zip_magic():
    assert tiny_zip()[:4] == bytes.fromhex("504b0304")
