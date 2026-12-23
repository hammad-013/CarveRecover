from datetime import datetime
import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from engine.types import TYPES

_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,31}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SignupIn(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def valid_username(cls, v: str) -> str:
        clean = v.strip().lower()
        if not _USERNAME_RE.match(clean):
            raise ValueError("use 3-32 lowercase letters, digits, '.', '_' or '-'")
        return clean

    @field_validator("email")
    @classmethod
    def valid_email(cls, v: str) -> str:
        clean = v.strip().lower()
        if not _EMAIL_RE.match(clean):
            raise ValueError("enter a valid email address")
        return clean

    @field_validator("password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if not any(ch.isalpha() for ch in v) or not any(ch.isdigit() for ch in v):
            raise ValueError("password must include at least one letter and one digit")
        return v


class LoginIn(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    role: str
    created_at: datetime


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if not any(ch.isalpha() for ch in v) or not any(ch.isdigit() for ch in v):
            raise ValueError("password must include at least one letter and one digit")
        return v


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event: str
    entity: str
    entity_id: Optional[int]
    detail: str
    created_at: datetime


class ImageSummaryOut(BaseModel):
    id: int
    filename: str
    size_bytes: int
    sha256_before: str
    sha256_after: Optional[str]
    uploaded_at: datetime
    scan_count: int
    recovered_count: int


class ScanSummaryOut(BaseModel):
    id: int
    image_id: int
    image_filename: str
    image_size_bytes: int
    integrity: str
    status: str
    types: list
    sector_aligned: bool
    max_file_size: int
    progress: float
    bytes_scanned: int
    rejected_total: int
    counts: dict[str, int]
    recovered_count: int
    started_at: datetime
    finished_at: Optional[datetime]
    duration_ms: Optional[int]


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
