"""Orchestrates the full scan pipeline: scan headers → end-find → validate → entropy."""

import time
from pathlib import Path

from .models import ScanConfig, ScanResult, REJECTED
from .types import TYPES, carvers_for
from .scanner import find_headers
from .carver import build_candidate
from .entropy import entropy_map, downsample


def scan_image(
    image_path,
    config: ScanConfig,
    progress=None,
    check_timeout=None,
    on_candidate=None,
) -> ScanResult:
    image_path = Path(image_path)

    if not config.types:
        raise ValueError("config.types must not be empty")
    if config.chunk_size < 1024:
        raise ValueError(f"config.chunk_size must be >= 1024, got {config.chunk_size}")
    if config.max_file_size <= 0:
        raise ValueError(f"config.max_file_size must be > 0, got {config.max_file_size}")
    if config.max_rejected < 0:
        raise ValueError(f"config.max_rejected must be >= 0, got {config.max_rejected}")

    for tid in config.types:
        if tid not in TYPES:
            raise ValueError(f"unknown type: {tid}")

    file_size = image_path.stat().st_size

    carvers = carvers_for(config.types)
    carver_map = {ft.id: ft for ft in carvers}
    selected_types = set(config.types)

    t_start = time.monotonic()

    hits = find_headers(
        image_path,
        carvers,
        chunk_size=config.chunk_size,
        sector_aligned=config.sector_aligned,
        progress=progress,
    )

    candidates = []
    rejected_total = 0
    rejected_kept = 0
    accepted_count = 0
    limit_reached = False
    covered_until: dict[str, int] = {}

    with open(image_path, "rb") as f:
        for hit in hits:
            if check_timeout is not None:
                check_timeout()

            if hit.offset < covered_until.get(hit.type_id, 0):
                continue

            ftype = carver_map[hit.type_id]
            candidate = build_candidate(f, hit, ftype, file_size, config)

            if candidate.status == REJECTED:
                rejected_total += 1
                if rejected_kept < config.max_rejected:
                    candidates.append(candidate)
                    rejected_kept += 1
                    if on_candidate is not None:
                        on_candidate(candidate)
                continue

            if candidate.file_type not in selected_types:
                continue

            candidates.append(candidate)
            if on_candidate is not None:
                on_candidate(candidate)
            covered_until[hit.type_id] = candidate.end_offset
            accepted_count += 1

            if accepted_count >= config.max_candidates:
                limit_reached = True
                break

    if check_timeout is not None:
        check_timeout()

    duration_ms = (time.monotonic() - t_start) * 1000.0

    raw_entropy = entropy_map(image_path, block_size=4096)
    entropy = downsample(raw_entropy, 2000)

    if check_timeout is not None:
        check_timeout()

    return ScanResult(
        candidates=candidates,
        entropy=entropy,
        image_size=file_size,
        duration_ms=duration_ms,
        limit_reached=limit_reached,
        rejected_total=rejected_total,
    )
