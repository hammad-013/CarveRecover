"""Tests for engine.hashing."""
import hashlib
import pytest
from engine.hashing import hash_file


def test_known_vector(tmp_path):
    p = tmp_path / "abc.bin"
    p.write_bytes(b"abc")
    sha256, sha512 = hash_file(p)
    assert sha256 == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert sha512 == hashlib.sha512(b"abc").hexdigest()


def test_range_and_small_chunks(tmp_path):
    data = bytes(range(256)) * 4000
    p = tmp_path / "big.bin"
    p.write_bytes(data)
    assert hash_file(p, 10, 5000, chunk=1000)[0] == hashlib.sha256(data[10:5000]).hexdigest()
    assert hash_file(p, chunk=1000)[1] == hashlib.sha512(data).hexdigest()


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        hash_file(tmp_path / "nope")


def test_large_file_chunked(tmp_path):
    data = bytes(i % 251 for i in range(3 * 1024 * 1024))
    p = tmp_path / "large.bin"
    p.write_bytes(data)
    sha256, sha512 = hash_file(p, chunk=1024)
    assert sha256 == hashlib.sha256(data).hexdigest()
    assert sha512 == hashlib.sha512(data).hexdigest()
