import logging
import math
import os
import re
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from app.audit import audit
from app.deps import get_current_user, get_db, get_settings
from app.models import Candidate, EvidenceImage, RecoveredFile, Scan, User
from app.schemas import CandidateOut, ScanCreate, ScanOut, ScanSummaryOut
from app.services.scans import run_scan
from app.services.reports import build_report, render_html
from app.storage import recovered_path

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("/images/{image_id}/scans", status_code=202)
def start_scan(
    image_id: int,
    body: ScanCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
    user: User = Depends(get_current_user),
):
    image = db.get(EvidenceImage, image_id)
    if image is None or image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "image not found"})

    running_for_image = (
        db.query(Scan)
        .filter(Scan.image_id == image_id, Scan.status == "running")
        .first()
    )
    if running_for_image:
        return JSONResponse(status_code=409, content={"detail": "scan already running for this image"})

    total_running = db.query(Scan).filter(Scan.status == "running").count()
    if total_running >= settings.max_running_scans:
        return JSONResponse(status_code=429, content={"detail": "too many running scans"})

    scan = Scan(
        image_id=image_id,
        status="running",
        types=body.types,
        sector_aligned=body.sector_aligned,
        max_file_size=body.max_file_size,
        total_bytes=image.size_bytes,
        started_at=datetime.now(timezone.utc),
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    background_tasks.add_task(
        run_scan,
        scan.id,
        request.app.state.session_factory,
        settings,
    )

    audit(db, "scan_start", "scan", scan.id, f"types {len(body.types)}", user_id=user.id)

    return {"scan_id": scan.id, "status": "running"}


@router.get("/scans", response_model=list[ScanSummaryOut])
def list_scans(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    scans = (
        db.query(Scan)
        .join(EvidenceImage, Scan.image_id == EvidenceImage.id)
        .filter(EvidenceImage.owner_id == user.id)
        .order_by(Scan.started_at.desc(), Scan.id.desc())
        .all()
    )
    out = []
    for s in scans:
        img = s.image
        if img.sha256_after is None:
            integrity = "pending"
        elif img.sha256_after == img.sha256_before:
            integrity = "match"
        else:
            integrity = "mismatch"

        counts = {"valid": 0, "corrupt": 0, "truncated": 0, "size_guessed": 0, "rejected": 0}
        for (status,) in db.query(Candidate.status).filter(Candidate.scan_id == s.id).all():
            if status in counts:
                counts[status] += 1

        recovered_count = (
            db.query(RecoveredFile)
            .join(Candidate, RecoveredFile.candidate_id == Candidate.id)
            .filter(Candidate.scan_id == s.id)
            .count()
        )
        out.append({
            "id": s.id,
            "image_id": s.image_id,
            "image_filename": img.filename,
            "image_size_bytes": img.size_bytes,
            "integrity": integrity,
            "status": s.status,
            "types": s.types,
            "sector_aligned": s.sector_aligned,
            "max_file_size": s.max_file_size,
            "progress": s.progress,
            "bytes_scanned": s.bytes_scanned,
            "rejected_total": s.rejected_total,
            "counts": counts,
            "recovered_count": recovered_count,
            "started_at": s.started_at,
            "finished_at": s.finished_at,
            "duration_ms": s.duration_ms,
        })
    return out


@router.delete("/scans/{scan_id}")
def delete_scan(
    scan_id: int,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
    user: User = Depends(get_current_user),
):
    scan = db.get(Scan, scan_id)
    if scan is None or scan.image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "scan not found"})

    if scan.status == "running":
        return JSONResponse(status_code=409, content={"detail": "cannot delete a running scan"})

    rec_names = [
        name
        for (name,) in db.query(RecoveredFile.storage_name)
        .join(Candidate, RecoveredFile.candidate_id == Candidate.id)
        .filter(Candidate.scan_id == scan_id)
        .all()
    ]
    db.delete(scan)
    db.commit()

    for rname in rec_names:
        try:
            p = recovered_path(settings, rname)
            if p.exists():
                os.chmod(p, 0o600)
                p.unlink(missing_ok=True)
        except (ValueError, OSError) as exc:
            log.warning("failed to remove recovered file %s: %s", rname, exc)

    audit(db, "scan_delete", "scan", scan_id, f"deleted {len(rec_names)} files", user_id=user.id)
    return {"status": "deleted", "id": scan_id}


@router.get("/scans/{scan_id}", response_model=ScanOut)
def get_scan(
    scan_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    scan = db.get(Scan, scan_id)
    if scan is None or scan.image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "scan not found"})
    return scan


@router.get("/scans/{scan_id}/candidates", response_model=list[CandidateOut])
def get_candidates(
    scan_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    scan = db.get(Scan, scan_id)
    if scan is None or scan.image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "scan not found"})

    candidates = (
        db.query(Candidate)
        .filter(Candidate.scan_id == scan_id)
        .order_by(Candidate.start_offset)
        .all()
    )

    def candidate_out(c: Candidate) -> dict:
        rec = c.recovered
        return {
            "id": c.id,
            "scan_id": c.scan_id,
            "file_type": c.file_type,
            "start_offset": c.start_offset,
            "end_offset": c.end_offset,
            "size_bytes": c.size_bytes,
            "status": c.status,
            "note": c.note,
            "header_length": c.header_length,
            "sha256": rec.sha256 if rec else None,
            "sha512": rec.sha512 if rec else None,
            "recovered_id": rec.id if rec else None,
        }

    return [candidate_out(c) for c in candidates]


@router.get("/scans/{scan_id}/entropy")
def get_entropy(
    scan_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    scan = db.get(Scan, scan_id)
    if scan is None or scan.image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "scan not found"})
    if scan.status != "finished":
        return JSONResponse(status_code=409, content={"detail": "scan not finished"})

    values = scan.entropy or []
    total_bytes = scan.total_bytes
    n = len(values)
    block_size = math.ceil(total_bytes / n) if n else 4096

    return {"block_size": block_size, "values": values}


_FORMAT_RE = re.compile(r"^(json|html)$")


@router.get("/scans/{scan_id}/report")
def get_report(
    scan_id: int,
    format: str = Query("json"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not _FORMAT_RE.match(format):
        return JSONResponse(status_code=422, content={"detail": "format must be json or html"})

    scan = db.get(Scan, scan_id)
    if scan is None or scan.image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "scan not found"})
    if scan.status != "finished":
        return JSONResponse(status_code=409, content={"detail": "scan not finished"})

    report = build_report(db, scan)

    if format == "html":
        content = render_html(report)
        filename = f"carverecover_report_scan{scan_id}.html"
        return Response(
            content=content,
            media_type="text/html; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    import json
    content = json.dumps(report)
    filename = f"carverecover_report_scan{scan_id}.json"
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
