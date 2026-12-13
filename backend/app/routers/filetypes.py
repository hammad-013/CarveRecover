from fastapi import APIRouter

from app.schemas import FileTypeOut
from engine.types import TYPES

router = APIRouter()


@router.get("/file-types", response_model=list[FileTypeOut])
def list_file_types():
    return [{"id": tid, "label": label, "group": group}
            for tid, (label, group, _) in TYPES.items()]
