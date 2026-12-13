#!/usr/bin/env python3
"""End-to-end smoke test against a running CarveRecover server.

Exercises the full API flow — upload, scan, recover, download, reports — using
the same synthetic file builders as the test suite. Run this against a server
backed by PostgreSQL to prove the PostgreSQL path works end to end.

Usage:
    python tools/smoke_test.py [--url http://127.0.0.1:8000]

Exit status is 0 only when every step passes.
"""

import argparse
import hashlib
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.helpers import tiny_bmp, tiny_gif, tiny_png, tiny_zip

API = "/api/v1"
SCAN_TYPES = ["jpeg", "png", "pdf", "zip", "gif", "bmp"]
POLL_SECONDS = 0.5
SCAN_TIMEOUT_SECONDS = 60.0

PLANTS = [
    (1024, "png", tiny_png()),
    (8192, "bmp", tiny_bmp()),
    (16384, "zip", tiny_zip()),
    (32768, "gif", tiny_gif()),
]


def sample_image() -> bytes:
    data = bytearray(65536)
    for offset, _, blob in PLANTS:
        data[offset:offset + len(blob)] = blob
    return bytes(data)


def expected_candidates() -> list[dict]:
    return [
        {
            "file_type": kind,
            "start_offset": offset,
            "end_offset": offset + len(blob),
            "size_bytes": len(blob),
            "status": "valid",
        }
        for offset, kind, blob in PLANTS
    ]


class SmokeTest:
    def __init__(self, client: httpx.Client):
        self.client = client
        self.image: dict | None = None
        self.scan_id: int | None = None
        self.candidates: list[dict] = []
        self.recovered: dict | None = None
        self.passed = 0
        self.failed = 0

    def step(self, label: str, func) -> None:
        try:
            func()
        except Exception as exc:
            self.failed += 1
            print(f"FAIL {label}: {exc}")
            return
        self.passed += 1
        print(f"PASS {label}")

    @staticmethod
    def expect(response: httpx.Response, status: int) -> httpx.Response:
        if response.status_code != status:
            body = response.text[:300].replace("\n", " ")
            raise AssertionError(
                f"{response.request.method} {response.request.url.path} "
                f"returned {response.status_code}, expected {status}: {body}"
            )
        return response

    def upload(self) -> None:
        data = sample_image()
        response = self.expect(
            self.client.post(
                f"{API}/images",
                files={"file": ("smoke.dd", data, "application/octet-stream")},
            ),
            201,
        )
        image = response.json()
        assert image["size_bytes"] == len(data), "uploaded size does not match"
        assert image["sha256_before"] == hashlib.sha256(data).hexdigest(), "upload hash mismatch"
        assert image["sha256_after"] is None, "hash after upload should be empty"
        self.image = image

    def start_scan(self) -> None:
        assert self.image is not None, "upload did not complete"
        response = self.expect(
            self.client.post(
                f"{API}/images/{self.image['id']}/scans",
                json={"types": SCAN_TYPES},
            ),
            202,
        )
        body = response.json()
        assert body["status"] == "running", f"unexpected scan status {body['status']!r}"
        self.scan_id = body["scan_id"]

    def wait_for_scan(self) -> None:
        assert self.scan_id is not None, "scan did not start"
        deadline = time.monotonic() + SCAN_TIMEOUT_SECONDS
        while True:
            scan = self.expect(
                self.client.get(f"{API}/scans/{self.scan_id}"), 200
            ).json()
            if scan["status"] == "finished":
                break
            if scan["status"] == "failed":
                raise AssertionError(f"scan failed: {scan['error']}")
            if time.monotonic() >= deadline:
                raise AssertionError(
                    f"scan {self.scan_id} did not finish within "
                    f"{SCAN_TIMEOUT_SECONDS:.0f}s (status={scan['status']!r})"
                )
            time.sleep(POLL_SECONDS)

        assert scan["progress"] == 1.0, f"progress is {scan['progress']}"
        assert scan["error"] is None, f"unexpected error {scan['error']!r}"
        assert scan["total_bytes"] == self.image["size_bytes"], "scan size does not match"

    def check_image_hash(self) -> None:
        assert self.image is not None, "upload did not complete"
        image = self.expect(
            self.client.get(f"{API}/images/{self.image['id']}"), 200
        ).json()
        assert image["sha256_after"] == image["sha256_before"], (
            "image changed during the scan: "
            f"{image['sha256_before']} -> {image['sha256_after']}"
        )
        assert image["sha256_after"] == self.image["sha256_before"], "image hash mismatch"

    def check_candidates(self) -> None:
        assert self.scan_id is not None, "scan did not start"
        candidates = self.expect(
            self.client.get(f"{API}/scans/{self.scan_id}/candidates"), 200
        ).json()

        keys = ("file_type", "start_offset", "end_offset", "size_bytes", "status")
        actual = [{key: c[key] for key in keys} for c in candidates]
        expected = expected_candidates()
        assert actual == expected, (
            "candidates do not match planted files: "
            f"expected {expected}, got {actual}"
        )
        self.candidates = candidates

    def recover(self) -> None:
        assert self.candidates, "no candidates to recover"
        candidate = next((c for c in self.candidates if c["status"] == "valid"), None)
        assert candidate is not None, "no valid candidate to recover"

        response = self.expect(
            self.client.post(f"{API}/candidates/{candidate['id']}/recover"), 201
        )
        recovered = response.json()
        planted = next(blob for _, kind, blob in PLANTS if kind == candidate["file_type"])
        assert recovered["sha256"] == hashlib.sha256(planted).hexdigest(), (
            "recovered SHA-256 does not match the planted file"
        )
        assert recovered["sha512"] == hashlib.sha512(planted).hexdigest()
        assert isinstance(recovered["recovered_id"], int), "missing recovered file id"
        self.recovered = recovered

    def download(self) -> None:
        assert self.recovered is not None, "recovery did not complete"
        response = self.expect(
            self.client.get(f"{API}/recovered/{self.recovered['recovered_id']}/download"),
            200,
        )
        planted = next(blob for _, kind, blob in PLANTS if kind == "png")
        assert response.content == planted, "downloaded bytes differ from the planted file"
        assert hashlib.sha256(response.content).hexdigest() == hashlib.sha256(planted).hexdigest()
        assert response.headers["content-type"] == "application/octet-stream"
        assert response.headers["content-disposition"].startswith("attachment")
        assert response.headers["x-content-type-options"] == "nosniff"

    def json_report(self) -> None:
        assert self.scan_id is not None, "scan did not start"
        response = self.expect(
            self.client.get(
                f"{API}/scans/{self.scan_id}/report", params={"format": "json"}
            ),
            200,
        )
        assert response.headers["content-disposition"].startswith("attachment")
        report = response.json()
        assert report["image"]["integrity"] == "match", "report integrity mismatch"
        assert report["image"]["sha256_after"] == report["image"]["sha256_before"]
        assert report["summary"]["valid"] == len(PLANTS), "report valid count mismatch"
        assert len(report["candidates"]) == len(PLANTS), "report candidate count mismatch"
        assert len(report["limitations"]) >= 7, "report limitations missing"
        recovered = next(c for c in report["candidates"] if c["type"] == "png")
        assert recovered["sha256"] is not None, "report missing recovered hash"

    def html_report(self) -> None:
        assert self.scan_id is not None, "scan did not start"
        response = self.expect(
            self.client.get(
                f"{API}/scans/{self.scan_id}/report", params={"format": "html"}
            ),
            200,
        )
        assert "text/html" in response.headers["content-type"]
        assert response.headers["content-disposition"].startswith("attachment")
        page = response.text
        assert "CarveRecover Report" in page, "HTML report title missing"
        assert "Content-Security-Policy" in page, "HTML report CSP missing"
        assert "valid" in page and "png" in page, "HTML report candidates missing"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:8000",
        help="base URL of the running server (default: %(default)s)",
    )
    args = parser.parse_args()

    url = args.url.rstrip("/")
    print(f"CarveRecover smoke test against {url}")

    steps = [
        ("upload sample image", SmokeTest.upload),
        ("start scan", SmokeTest.start_scan),
        ("wait for scan", SmokeTest.wait_for_scan),
        ("image hash unchanged", SmokeTest.check_image_hash),
        ("candidates match planted files", SmokeTest.check_candidates),
        ("recover first valid candidate", SmokeTest.recover),
        ("download recovered file", SmokeTest.download),
        ("JSON report", SmokeTest.json_report),
        ("HTML report", SmokeTest.html_report),
    ]

    with httpx.Client(base_url=url, timeout=30.0) as client:
        test = SmokeTest(client)
        for label, func in steps:
            test.step(label, lambda f=func: f(test))

    if test.failed:
        print(f"\nFAIL: {test.failed} of {len(steps)} steps failed")
        return 1

    print(f"\nPASS: all {len(steps)} steps passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
