#!/usr/bin/env python3

import argparse
import sys
import time
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_root))

from tools.make_test_image import build_image
from engine.pipeline import scan_image
from engine.models import ScanConfig


def _make_image(path: Path, size_mb: int):
    if not path.exists() or path.stat().st_size != size_mb * 1024 * 1024:
        print(f"  generating {size_mb} MiB image...", flush=True)
        build_image(size_mb * 1024 * 1024, seed=1, out_path=path)
    return path


def run_timing(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    sizes_mb = [1, 10, 50, 100]
    types = ["jpeg", "png", "pdf", "zip", "gif", "bmp"]

    rows = []
    for size_mb in sizes_mb:
        img = _make_image(out_dir / f"timing_{size_mb}mb.bin", size_mb)
        for aligned in (True, False):
            config = ScanConfig(
                types=types,
                sector_aligned=aligned,
                chunk_size=4 * 1024 * 1024,
                max_file_size=10 * 1024 * 1024,
            )
            t0 = time.monotonic()
            result = scan_image(img, config)
            duration_ms = (time.monotonic() - t0) * 1000
            rows.append({
                "size_mb": size_mb,
                "aligned": aligned,
                "duration_ms": duration_ms,
                "candidates": len(result.candidates),
            })
            print(f"  {size_mb:4d} MB  aligned={str(aligned):<5}  "
                  f"{duration_ms:8.1f} ms  {len(result.candidates)} candidates",
                  flush=True)

    print()
    print(f"{'size (MB)':>10} {'aligned':>8} {'duration_ms':>14} {'candidates':>12}")
    print("-" * 50)
    for r in rows:
        print(f"{r['size_mb']:>10} {str(r['aligned']):>8} {r['duration_ms']:>14.1f} {r['candidates']:>12}")
    print()
    return rows


def main():
    ap = argparse.ArgumentParser(description="Benchmark scan_image at several image sizes.")
    ap.add_argument("--out", default="/tmp/carve_timing",
                    help="Directory to store temporary images (default /tmp/carve_timing)")
    args = ap.parse_args()
    run_timing(Path(args.out))


if __name__ == "__main__":
    main()
