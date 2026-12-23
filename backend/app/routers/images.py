import hashlib
import logging
import os
import re

from fastapi import APIRouter, Depends, Query, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.audit import audit
from app.deps import get_current_user, get_db, get_settings
from app.models import Candidate, EvidenceImage, RecoveredFile, Scan, User
from app.schemas import HexOut, ImageOut, ImageSummaryOut
from app.storage import ensure_dirs, new_storage_name, recovered_path, upload_path

log = logging.getLogger(__name__)
router = APIRouter()

_CHUNK = 1 << 20  


def sanitize_filename(raw: str) -> str:
    for sep in ("/", "\\"):
        raw = raw.rsplit(sep, 1)[-1]
    raw = re.sub(r"[\x00-\x1f\x7f]", "", raw)
    raw = raw.strip()[:255]
    return raw or "unnamed"


@router.post("/images", status_code=201, response_model=ImageOut)
def upload_image(
    request: Request,
    file: UploadFile,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    settings = request.app.state.settings
    ensure_dirs(settings)

    name = new_storage_name()
    dest = upload_path(settings, name)
    h = hashlib.sha256()
    total = 0

    dest.open("xb").close()  
    fh = dest.open("wb")
    try:
        while True:
            chunk = file.file.read(_CHUNK)
            if not chunk:
                break
            total += len(chunk)
            if total > settings.max_upload_bytes:
                fh.close()
                dest.unlink(missing_ok=True)
                return JSONResponse(status_code=413, content={"detail": "file too large"})
            h.update(chunk)
            fh.write(chunk)
    except Exception:
        fh.close()
        dest.unlink(missing_ok=True)
        raise
    else:
        fh.close()

    if total == 0:
        dest.unlink(missing_ok=True)
        return JSONResponse(status_code=400, content={"detail": "empty file"})

    os.chmod(dest, 0o444)

    img = EvidenceImage(
        owner_id=user.id,
        filename=sanitize_filename(file.filename or ""),
        stored_name=name,
        size_bytes=total,
        sha256_before=h.hexdigest(),
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    audit(db, "upload", "image", img.id, f"size {total}", user_id=user.id)
    return img


def _safe_unlink(path) -> None:
    try:
        if path.exists():
            os.chmod(path, 0o600)
            path.unlink(missing_ok=True)
    except OSError as exc:
        log.warning("failed to remove storage file %s: %s", path.name, exc)


@router.get("/images", response_model=list[ImageSummaryOut])
def list_images(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    images = (
        db.query(EvidenceImage)
        .filter(EvidenceImage.owner_id == user.id)
        .order_by(EvidenceImage.uploaded_at.desc(), EvidenceImage.id.desc())
        .all()
    )
    out = []
    for img in images:
        scan_ids = [s.id for s in db.query(Scan.id).filter(Scan.image_id == img.id).all()]
        recovered_count = 0
        if scan_ids:
            recovered_count = (
                db.query(RecoveredFile)
                .join(Candidate, RecoveredFile.candidate_id == Candidate.id)
                .filter(Candidate.scan_id.in_(scan_ids))
                .count()
            )
        out.append({
            "id": img.id,
            "filename": img.filename,
            "size_bytes": img.size_bytes,
            "sha256_before": img.sha256_before,
            "sha256_after": img.sha256_after,
            "uploaded_at": img.uploaded_at,
            "scan_count": len(scan_ids),
            "recovered_count": recovered_count,
        })
    return out


@router.delete("/images/{image_id}")
def delete_image(
    image_id: int,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
    user: User = Depends(get_current_user),
):
    img = db.get(EvidenceImage, image_id)
    if img is None or img.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "image not found"})

    running = (
        db.query(Scan)
        .filter(Scan.image_id == image_id, Scan.status == "running")
        .first()
    )
    if running is not None:
        return JSONResponse(status_code=409, content={"detail": "cannot delete image while a scan is running"})

    scans = db.query(Scan).filter(Scan.image_id == image_id).all()
    rec_names = []
    for scan in scans:
        rows = (
            db.query(RecoveredFile.storage_name)
            .join(Candidate, RecoveredFile.candidate_id == Candidate.id)
            .filter(Candidate.scan_id == scan.id)
            .all()
        )
        rec_names.extend(name for (name,) in rows)
        db.delete(scan)

    upload_file_name = img.stored_name
    db.flush()
    db.delete(img)
    db.commit()

    for rname in rec_names:
        try:
            _safe_unlink(recovered_path(settings, rname))
        except ValueError:
            pass
    try:
        _safe_unlink(upload_path(settings, upload_file_name))
    except ValueError:
        pass

    audit(db, "image_delete", "image", image_id, f"deleted {len(scans)} scans", user_id=user.id)
    return {"status": "deleted", "id": image_id}


@router.get("/images/{image_id}", response_model=ImageOut)
def get_image(
    image_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    img = db.get(EvidenceImage, image_id)
    if img is None or img.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "image not found"})
    return img


@router.get("/images/{image_id}/hex", response_model=HexOut)
def hex_view(
    image_id: int,
    offset: int = Query(0, ge=0),
    length: int = Query(256, ge=1, le=4096),
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
    user: User = Depends(get_current_user),
):
    img = db.get(EvidenceImage, image_id)
    if img is None or img.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "image not found"})

    if offset >= img.size_bytes:
        return JSONResponse(status_code=400, content={"detail": "offset past end of image"})

    length = min(length, img.size_bytes - offset)

    path = upload_path(settings, img.stored_name)
    with path.open("rb") as f:
        f.seek(offset)
        data = f.read(length)

    return {"offset": offset, "length": len(data), "hex": data.hex()}
