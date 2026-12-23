import logging
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app.audit import audit
from app.deps import get_current_user, get_db, get_settings
from app.models import Candidate, RecoveredFile, User
from app.storage import ensure_dirs, recovered_path, upload_path
from engine.carver import carve_candidate
from engine.models import Candidate as EngineCandidate

log = logging.getLogger(__name__)

router = APIRouter()

_EXT_MAP = {
    "jpeg": "jpg",
    "tiff": "tif",
    "gzip": "gz",
    "midi": "mid",
    "sqlite": "db",
    "exe": "bin",
    "elf": "bin",
    "jar": "bin",
    "apk": "bin",
}


def download_name(file_type: str, recovered_id: int) -> str:
    ext = _EXT_MAP.get(file_type, file_type)
    return f"recovered_{recovered_id}.{ext}"


@router.post("/candidates/{candidate_id}/recover", status_code=201)
def recover_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
    user: User = Depends(get_current_user),
):
    cand = db.get(Candidate, candidate_id)
    if cand is None or cand.scan.image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "candidate not found"})

    if cand.status == "rejected":
        return JSONResponse(status_code=400, content={"detail": "cannot recover a rejected candidate"})

    if cand.recovered is not None:
        return JSONResponse(status_code=409, content={"detail": "already recovered"})

    image = cand.scan.image
    image_path = upload_path(settings, image.stored_name)

    ensure_dirs(settings)
    recovered_dir = Path(settings.storage_dir) / "recovered"

    engine_cand = EngineCandidate(
        file_type=cand.file_type,
        start_offset=cand.start_offset,
        end_offset=cand.end_offset,
        status=cand.status,
        note=cand.note,
        header_length=cand.header_length,
    )

    try:
        result = carve_candidate(image_path, engine_cand, recovered_dir)
    except Exception:
        log.exception("recovery failed for candidate %d", candidate_id)
        return JSONResponse(status_code=500, content={"detail": "recovery failed"})

    storage_name = Path(result.path).name

    rec = RecoveredFile(
        candidate_id=cand.id,
        storage_name=storage_name,
        size_bytes=result.size_bytes,
        sha256=result.sha256,
        sha512=result.sha512,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    audit(db, "recover", "candidate", cand.id, f"candidate {cand.id}", user_id=user.id)
    return {"recovered_id": rec.id, "sha256": rec.sha256, "sha512": rec.sha512}


@router.get("/recovered/{recovered_id}/download")
def download_recovered(
    recovered_id: int,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
    user: User = Depends(get_current_user),
):
    rec = db.get(RecoveredFile, recovered_id)
    if rec is None or rec.candidate.scan.image.owner_id != user.id:
        return JSONResponse(status_code=404, content={"detail": "not found"})

    try:
        path = recovered_path(settings, rec.storage_name)
    except ValueError:
        return JSONResponse(status_code=404, content={"detail": "not found"})

    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "file not found on disk"})

    file_type = rec.candidate.file_type
    filename = download_name(file_type, recovered_id)

    audit(db, "download", "recovered_file", recovered_id, f"recovered {recovered_id}", user_id=user.id)

    return FileResponse(
        path=path,
        media_type="application/octet-stream",
        filename=filename,
        headers={"X-Content-Type-Options": "nosniff"},
    )
