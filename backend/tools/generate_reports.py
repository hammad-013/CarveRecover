#!/usr/bin/env python3
"""Build the synthetic test image and write the four evaluation reports."""

import argparse
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_root))

from engine.evaluate import write_reports
from tools.make_test_image import build_image


def main():
    ap = argparse.ArgumentParser(description="Generate the evaluation reports.")
    ap.add_argument("--image", default="tests/test_image.bin")
    ap.add_argument("--reports", default="reports")
    ap.add_argument("--size", type=int, default=20, help="image size in MiB")
    ap.add_argument("--weak-magic-mb", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    image_path = Path(args.image)
    truth = build_image(args.size * 1024 * 1024, args.seed, image_path)
    reports = write_reports(
        image_path,
        truth,
        Path(args.reports),
        weak_magic_size=args.weak_magic_mb * 1024 * 1024,
        seed=args.seed,
    )

    print(f"\nReports written to {Path(args.reports).resolve()}")
    print(f"  per-type rows:  {len(reports['per_type'])}")
    print(f"  subtypes:       {len(reports['subtype'])}")
    print(f"  carvers surveyed: {len(reports['weak_magic'])}")
    print(f"  cost points:    {len(reports['costs'])}")


if __name__ == "__main__":
    main()
