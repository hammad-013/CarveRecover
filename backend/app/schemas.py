from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from engine.types import TYPES


class ScanCreate(BaseModel):
    types: list[str] = Field(min_length=1)
    sector_aligned: bool = True
    max_file_size: int = Field(default=10 * 1024 * 1024, ge=1024, le=100 * 1024 * 1024)

    @field_validator("types")
    @classmethod
    def known_types(cls, v):
        unknown = [t for t in v if t not in TYPES]
        if unknown:
            raise ValueError(f"unknown file types: {', '.join(unknown)}")
        return list(dict.fromkeys(v))


class FileTypeOut(BaseModel):
    id: str
    label: str
    group: str


class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    size_bytes: int
    sha256_before: str
    sha256_after: Optional[str]
    uploaded_at: datetime


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_id: int
    status: str
    types: list
    sector_aligned: bool
    max_file_size: int
    progress: float
    bytes_scanned: int
    total_bytes: int
    rejected_total: int
    limit_reached: bool
    entropy: Optional[list]
    error: Optional[str]
    started_at: datetime
    finished_at: Optional[datetime]
    duration_ms: Optional[int]


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_id: int
    file_type: str
    start_offset: int
    end_offset: int
    size_bytes: int
    status: str
    note: str
    header_length: int
    sha256: Optional[str] = None
    sha512: Optional[str] = None
    recovered_id: Optional[int] = None


class HexOut(BaseModel):
    offset: int
    length: int
    hex: str


class EntropyOut(BaseModel):
    block_size: int
    values: list[float]


class RecoverOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    size_bytes: int
    sha256: str
    sha512: str
    created_at: datetime
