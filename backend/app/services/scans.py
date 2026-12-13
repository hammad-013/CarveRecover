import logging
import time

from engine.hashing import hash_file
from engine.models import ScanConfig
from engine.pipeline import scan_image
from engine.models import REJECTED

from app.audit import audit
from app.models import Candidate, Scan, EvidenceImage
from app.storage import upload_path

log = logging.getLogger(__name__)


class ScanTimeout(Exception):
    pass


def run_scan(scan_id: int, session_factory, settings) -> None:
    with session_factory() as db:
        scan: Scan = db.get(Scan, scan_id)
        image: EvidenceImage = db.get(EvidenceImage, scan.image_id)
        path = upload_path(settings, image.stored_name)
        total_bytes = scan.total_bytes
        t_start = time.monotonic()
        last_commit = t_start

        config = ScanConfig(
            types=scan.types,
            sector_aligned=scan.sector_aligned,
            max_file_size=scan.max_file_size,
            max_rejected=settings.max_rejected_samples,
        )

        def progress(bytes_scanned: int) -> None:
            nonlocal last_commit
            if time.monotonic() - t_start > settings.scan_timeout_seconds:
                raise ScanTimeout("scan timed out")
            now = time.monotonic()
            if now - last_commit >= 0.5:
                scan.bytes_scanned = bytes_scanned
                scan.progress = 0.9 * bytes_scanned / total_bytes if total_bytes else 0.0
                db.commit()
                last_commit = now

        try:
            result = scan_image(path, config, progress)

            for c in result.candidates:
                db.add(Candidate(
                    scan_id=scan_id,
                    file_type=c.file_type,
                    start_offset=c.start_offset,
                    end_offset=c.end_offset,
                    size_bytes=c.size_bytes,
                    status=c.status,
                    note=c.note or "",
                    header_length=c.header_length,
                ))

            scan.entropy = result.entropy
            scan.rejected_total = result.rejected_total
            scan.limit_reached = result.limit_reached
            scan.progress = 0.95
            db.commit()

            sha256_after, _ = hash_file(path)
            image.sha256_after = sha256_after
            db.commit()

            scan.status = "finished"
            scan.progress = 1.0
            scan.finished_at = __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            )
            scan.duration_ms = int((time.monotonic() - t_start) * 1000)
            db.commit()

            n_candidates = len(result.candidates)
            audit(db, "scan_finish", "scan", scan_id, f"candidates {n_candidates}")

        except ScanTimeout:
            db.rollback()
            scan.status = "failed"
            scan.error = "timeout"
            db.commit()
            audit(db, "scan_fail", "scan", scan_id, "timeout")

        except Exception:
            log.exception("scan %d failed", scan_id)
            db.rollback()
            scan.status = "failed"
            scan.error = "scan failed"
            db.commit()
            audit(db, "scan_fail", "scan", scan_id, "scan failed")
