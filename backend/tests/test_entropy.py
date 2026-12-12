
import os
import math

from engine.entropy import shannon_entropy, entropy_map, downsample


def test_extremes(tmp_path):
    # Empty block --> 0.0
    assert shannon_entropy(b"") == 0.0

    # All-zeros --> 0.0
    assert shannon_entropy(bytes(1024)) == 0.0

    # All 256 byte values equally --> 8.0 bits
    full = bytes(range(256)) * 16
    assert abs(shannon_entropy(full) - 8.0) < 1e-9

    # Only two symbols --> 1.0 bit
    two = b"ab" * 1000
    assert abs(shannon_entropy(two) - 1.0) < 1e-9


def test_random_is_high():
    data = os.urandom(65536)
    assert shannon_entropy(data) > 7.9


def test_map_length(tmp_path):
    p = tmp_path / "data.bin"
    p.write_bytes(bytes(10000))
    result = entropy_map(p, block_size=4096)
    assert len(result) == 3


def test_downsample():
    values = list(range(10000))
    result = downsample(values, 1000)
    assert len(result) <= 1000
    assert abs(sum(result) / len(result) - 4999.5) < 1.0
