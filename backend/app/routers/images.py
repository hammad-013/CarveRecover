import hashlib
import re

from fastapi import APIRouter, Depends, Query, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.audit import audit
from app.deps import get_db, get_settings
from app.models import EvidenceImage
from app.schemas import HexOut, ImageOut
from app.storage import ensure_dirs, new_storage_name, upload_path

router = APIRouter()

_CHUNK = 1 << 20  


def sanitize_filename(raw: str) -> str:
    for sep in ("/", "\\"):
        raw = raw.rsplit(sep, 1)[-1]
    raw = re.sub(r"[\x00-\x1f\x7f]", "", raw)
    raw = raw.strip()[:255]
    return raw or "unnamed"


@router.post("/images", status_code=201, response_model=ImageOut)
def upload_image(request: Request, file: UploadFile, db: Session = Depends(get_db)):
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

    img = EvidenceImage(
        filename=sanitize_filename(file.filename or ""),
        stored_name=name,
        size_bytes=total,
        sha256_before=h.hexdigest(),
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    audit(db, "upload", "image", img.id, f"size {total}")
    return img


@router.get("/images/{image_id}", response_model=ImageOut)
def get_image(image_id: int, db: Session = Depends(get_db)):
    img = db.get(EvidenceImage, image_id)
    if img is None:
        return JSONResponse(status_code=404, content={"detail": "image not found"})
    return img


@router.get("/images/{image_id}/hex", response_model=HexOut)
def hex_view(
    image_id: int,
    offset: int = Query(0, ge=0),
    length: int = Query(256, ge=1, le=4096),
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
):
    img = db.get(EvidenceImage, image_id)
    if img is None:
        return JSONResponse(status_code=404, content={"detail": "image not found"})

    if offset >= img.size_bytes:
        return JSONResponse(status_code=400, content={"detail": "offset past end of image"})

    length = min(length, img.size_bytes - offset)

    path = upload_path(settings, img.stored_name)
    with path.open("rb") as f:
        f.seek(offset)
        data = f.read(length)

    return {"offset": offset, "length": len(data), "hex": data.hex()}
