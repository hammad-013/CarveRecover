"""Shannon entropy calculator: divides an image into blocks and returns bits-per-byte values."""

import math
from collections import Counter
from pathlib import Path


def shannon_entropy(block: bytes) -> float:
    if not block:
        return 0.0
    total = len(block)
    counts = Counter(block)
    h = 0.0
    for count in counts.values():
        p = count / total
        h -= p * math.log2(p)
    return h


def entropy_map(path, block_size: int = 4096) -> list[float]:
    values: list[float] = []
    with open(path, "rb") as f:
        while True:
            block = f.read(block_size)
            if not block:
                break
            values.append(shannon_entropy(block))
    return values


def downsample(values: list[float], max_points: int) -> list[float]:
    if len(values) <= max_points:
        return values
    group_size = math.ceil(len(values) / max_points)
    result: list[float] = []
    for i in range(0, len(values), group_size):
        group = values[i:i + group_size]
        result.append(sum(group) / len(group))
    return result
