import inspect
import logging
import time
from datetime import datetime, timezone

from engine.hashing import hash_file
from engine.models import ScanConfig
from engine.pipeline import scan_image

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
        pending_candidates: list[Candidate] = []
        streamed_any = False

        config = ScanConfig(
            types=scan.types,
            sector_aligned=scan.sector_aligned,
            max_file_size=scan.max_file_size,
            max_rejected=settings.max_rejected_samples,
        )

        def check_timeout() -> None:
            if time.monotonic() - t_start > settings.scan_timeout_seconds:
                raise ScanTimeout("scan timed out")

        def progress(bytes_scanned: int) -> None:
            nonlocal last_commit
            check_timeout()
            now = time.monotonic()
            if now - last_commit >= 0.5:
                scan.bytes_scanned = bytes_scanned
                scan.progress = 0.7 * bytes_scanned / total_bytes if total_bytes else 0.0
                db.commit()
                last_commit = now

        def on_candidate(c) -> None:
            nonlocal last_commit, streamed_any
            streamed_any = True
            pending_candidates.append(Candidate(
                scan_id=scan_id,
                file_type=c.file_type,
                start_offset=c.start_offset,
                end_offset=c.end_offset,
                size_bytes=c.size_bytes,
                status=c.status,
                note=c.note or "",
                header_length=c.header_length,
            ))
            now = time.monotonic()
            if now - last_commit >= 0.5:
                db.add_all(pending_candidates)
                pending_candidates.clear()
                scan.progress = max(scan.progress, 0.8)
                db.commit()
                last_commit = now

        try:
            sig = inspect.signature(scan_image)
            if "check_timeout" in sig.parameters and "on_candidate" in sig.parameters:
                result = scan_image(
                    path,
                    config,
                    progress,
                    check_timeout=check_timeout,
                    on_candidate=on_candidate,
                )
            else:
                result = scan_image(path, config, progress)

            if pending_candidates:
                db.add_all(pending_candidates)
                pending_candidates.clear()
            elif not streamed_any:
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

            scan.bytes_scanned = total_bytes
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
            scan.finished_at = datetime.now(timezone.utc)
            scan.duration_ms = int((time.monotonic() - t_start) * 1000)
            db.commit()

            n_candidates = len(result.candidates)
            audit(db, "scan_finish", "scan", scan_id, f"candidates {n_candidates}", user_id=image.owner_id)

        except ScanTimeout:
            db.rollback()
            scan = db.get(Scan, scan_id)
            image = db.get(EvidenceImage, scan.image_id)
            scan.status = "failed"
            scan.error = "timeout"
            db.commit()
            audit(db, "scan_fail", "scan", scan_id, "timeout", user_id=image.owner_id)

        except Exception:
            log.exception("scan %d failed", scan_id)
            db.rollback()
            scan = db.get(Scan, scan_id)
            image = db.get(EvidenceImage, scan.image_id)
            scan.status = "failed"
            scan.error = "scan failed"
            db.commit()
            audit(db, "scan_fail", "scan", scan_id, "scan failed", user_id=image.owner_id)
