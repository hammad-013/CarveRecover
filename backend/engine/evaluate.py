"""Evaluation: compare scan candidates against ground truth for recall and precision."""

import hashlib
import random
import tempfile
from pathlib import Path


def _sha256_range(image_path: Path, offset: int, size: int) -> str:
    h = hashlib.sha256()
    chunk = 1 << 20
    with open(image_path, "rb") as f:
        f.seek(offset)
        remaining = size
        while remaining > 0:
            piece = f.read(min(chunk, remaining))
            if not piece:
                break
            h.update(piece)
            remaining -= len(piece)
    return h.hexdigest()


CORE_TYPES = ("jpeg", "png", "gif", "bmp", "pdf", "zip")


def evaluate(candidates: list, truth: list, image_path, types=None) -> dict:

    image_path = Path(image_path)
    selected = set(CORE_TYPES if types is None else types)
    truth = [e for e in truth if e["type"] in selected]

    planted_valid = [e for e in truth if e["expected_status"] == "valid"]

    cand_by_key = {}
    for c in candidates:
        key = (c.file_type, c.start_offset)
        cand_by_key[key] = c

    recovered = 0
    per_type: dict[str, dict] = {}
    for e in planted_valid:
        tid = e["type"]
        if tid not in per_type:
            per_type[tid] = {"planted": 0, "recovered": 0}
        per_type[tid]["planted"] += 1

        key = (tid, e["offset"])
        c = cand_by_key.get(key)
        if c is not None and c.status == "valid":
            carved_sha = _sha256_range(image_path, e["offset"], e["size"])
            if carved_sha == e["sha256"]:
                recovered += 1
                per_type[tid]["recovered"] += 1

    planted_count = len(planted_valid)
    recall = recovered / planted_count if planted_count > 0 else 0.0

    all_valid_candidates = [c for c in candidates if c.status == "valid"]
    matching_valid = 0
    for c in all_valid_candidates:
        for e in truth:
            if e["type"] == c.file_type and e["offset"] == c.start_offset:
                if e["expected_status"] == "valid":
                    carved_sha = _sha256_range(image_path, e["offset"], e["size"])
                    if carved_sha == e["sha256"]:
                        matching_valid += 1
                break

    precision = (matching_valid / len(all_valid_candidates)
                 if all_valid_candidates else 0.0)

    mismatches = []
    for e in truth:
        key = (e["type"], e["offset"])
        c = cand_by_key.get(key)

        if e["expected_status"] == "rejected":
            if c is not None and c.status != "rejected":
                mismatches.append({
                    "id": e["id"],
                    "type": e["type"],
                    "offset": e["offset"],
                    "expected": e["expected_status"],
                    "got": c.status,
                    "note": c.note,
                })
            continue

        if c is None:
            mismatches.append({
                "id": e["id"],
                "type": e["type"],
                "offset": e["offset"],
                "expected": e["expected_status"],
                "got": "not_found",
            })
        elif c.status != e["expected_status"]:
            mismatches.append({
                "id": e["id"],
                "type": e["type"],
                "offset": e["offset"],
                "expected": e["expected_status"],
                "got": c.status,
                "note": c.note,
            })

    return {
        "recall": recall,
        "precision": precision,
        "per_type": per_type,
        "mismatches": mismatches,
    }


SUBTYPES = ("docx", "xlsx", "pptx", "odt", "jar", "apk")


def per_type_rows(candidates: list, truth: list, image_path) -> list[dict]:
    from .types import TYPES

    metrics = evaluate(candidates, truth, image_path, types=tuple(TYPES))
    rows = []
    for type_id, (label, group, _carvers) in TYPES.items():
        counts = metrics["per_type"].get(type_id, {"planted": 0, "recovered": 0})
        planted = counts["planted"]
        recovered = counts["recovered"]
        rows.append({
            "type": type_id,
            "label": label,
            "group": group,
            "planted": planted,
            "recovered": recovered,
            "recall": recovered / planted if planted else 0.0,
        })
    return rows


def subtype_rows(candidates: list, truth: list) -> list[dict]:
    by_key = {(c.file_type, c.start_offset): c for c in candidates}
    rows = []
    for subtype in SUBTYPES:
        entries = [e for e in truth if e["type"] == subtype and e["expected_status"] == "valid"]
        recovered = 0
        for entry in entries:
            candidate = by_key.get((subtype, entry["offset"]))
            if candidate is not None and candidate.status == "valid":
                recovered += 1
        rows.append({
            "subtype": subtype,
            "planted": len(entries),
            "recovered": recovered,
            "accuracy": recovered / len(entries) if entries else 0.0,
        })
    return rows


def weak_magic_survey(image_path, carvers: list, sector_aligned: bool,
                      max_file_size: int = 4096) -> list[dict]:
    from .models import ScanConfig, REJECTED
    from .scanner import find_headers
    from .carver import build_candidate

    image_path = Path(image_path)
    file_size = image_path.stat().st_size
    config = ScanConfig(
        types=[ft.id for ft in carvers],
        sector_aligned=sector_aligned,
        max_file_size=max_file_size,
        chunk_size=1 << 20,
    )

    rows = []
    with open(image_path, "rb") as f:
        for ftype in carvers:
            hits = find_headers(
                image_path, [ftype], chunk_size=1 << 20, sector_aligned=sector_aligned)
            rejected = 0
            for hit in hits:
                candidate = build_candidate(f, hit, ftype, file_size, config)
                if candidate.status == REJECTED:
                    rejected += 1
            rows.append({
                "carver": ftype.id,
                "hits": len(hits),
                "rejected": rejected,
                "accepted": len(hits) - rejected,
            })
    return rows


def write_reports(image_path, truth: list, out_dir, weak_magic_size: int = 100 * 1024 * 1024,
                  seed: int = 0) -> dict:
    from .models import ScanConfig
    from .pipeline import scan_image
    from .types import TYPES, carvers_for

    image_path = Path(image_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def scan(type_ids):
        return scan_image(
            image_path,
            ScanConfig(types=type_ids, sector_aligned=True, chunk_size=4096),
        )

    all_result = scan(list(TYPES))
    per_type = per_type_rows(all_result.candidates, truth, image_path)
    subtype = subtype_rows(all_result.candidates, truth)

    selections = [
        ("1 type", ["jpeg"]),
        ("6 types", ["jpeg", "png", "gif", "bmp", "pdf", "zip"]),
        ("29 types", list(TYPES)),
    ]
    costs = []
    for label, type_ids in selections:
        result = scan(type_ids)
        costs.append({
            "selection": label,
            "type_count": len(type_ids),
            "duration_ms": result.duration_ms,
            "candidates": len(result.candidates),
        })

    with tempfile.TemporaryDirectory() as tmp:
        junk_path = Path(tmp) / "weak_magic.bin"
        chunk = 1 << 20
        rng = random.Random(seed)
        remaining = weak_magic_size
        with open(junk_path, "wb") as f:
            while remaining > 0:
                piece = rng.randbytes(min(chunk, remaining))
                f.write(piece)
                remaining -= len(piece)

        carvers = carvers_for(list(TYPES))
        off_rows = weak_magic_survey(junk_path, carvers, sector_aligned=False)
        on_rows = weak_magic_survey(junk_path, carvers, sector_aligned=True)

    weak = []
    for off, on in zip(off_rows, on_rows):
        weak.append({
            "carver": off["carver"],
            "hits_off": off["hits"],
            "rejected_off": off["rejected"],
            "hits_on": on["hits"],
            "rejected_on": on["rejected"],
        })

    _write_per_type(out_dir / "per_type_recall.md", per_type)
    _write_weak_magic(out_dir / "weak_magic_survey.md", weak, weak_magic_size)
    _write_costs(out_dir / "cost_of_types.md", costs, image_path.stat().st_size)
    _write_subtypes(out_dir / "subtype_accuracy.md", subtype)

    return {
        "per_type": per_type,
        "subtype": subtype,
        "weak_magic": weak,
        "costs": costs,
    }


def _write_per_type(path: Path, rows: list[dict]) -> None:
    lines = [
        "# Per-type recall",
        "",
        "| Type | Group | Planted | Recovered | Recall |",
        "|---|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['label']} (`{row['type']}`) | {row['group']} | "
            f"{row['planted']} | {row['recovered']} | {row['recall']:.3f} |"
        )
    path.write_text("\n".join(lines) + "\n")


def _write_weak_magic(path: Path, rows: list[dict], size: int) -> None:
    lines = [
        f"# Weak-magic survey ({size // (1024 * 1024)} MB random)",
        "",
        "| Carver | Hits off | Rejected off | Hits on | Rejected on |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['carver']}` | {row['hits_off']} | {row['rejected_off']} | "
            f"{row['hits_on']} | {row['rejected_on']} |"
        )
    path.write_text("\n".join(lines) + "\n")


def _write_costs(path: Path, rows: list[dict], image_size: int) -> None:
    lines = [
        f"# Cost of type selection ({image_size / (1024 * 1024):.1f} MB image)",
        "",
        "| Selection | Types | Duration (ms) | Candidates |",
        "|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['selection']} | {row['type_count']} | "
            f"{row['duration_ms']:.1f} | {row['candidates']} |"
        )
    path.write_text("\n".join(lines) + "\n")


def _write_subtypes(path: Path, rows: list[dict]) -> None:
    lines = [
        "# ZIP subtype accuracy",
        "",
        "| Subtype | Planted | Recovered | Accuracy |",
        "|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['subtype']} | {row['planted']} | {row['recovered']} | "
            f"{row['accuracy']:.3f} |"
        )
    path.write_text("\n".join(lines) + "\n")
