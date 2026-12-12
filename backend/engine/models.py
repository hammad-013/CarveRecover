from dataclasses import dataclass, field

VALID, CORRUPT, TRUNCATED, SIZE_GUESSED, REJECTED = (
    "valid", "corrupt", "truncated", "size_guessed", "rejected"
)


@dataclass(frozen=True)
class FileType:
    id: str
    label: str
    group: str
    magic: bytes
    header_length: int
    magic_offset: int = 0


@dataclass
class ScanConfig:
    types: list[str]
    sector_aligned: bool = True
    max_file_size: int = 10 * 1024 * 1024
    chunk_size: int = 4 * 1024 * 1024
    max_candidates: int = 5000
    max_rejected: int = 100


@dataclass(frozen=True)
class Hit:
    type_id: str
    offset: int


@dataclass(frozen=True)
class EndResult:
    end: int
    found: bool
    method: str


@dataclass
class Candidate:
    file_type: str
    start_offset: int
    end_offset: int
    status: str
    note: str
    header_length: int

    @property
    def size_bytes(self) -> int:
        return self.end_offset - self.start_offset


@dataclass
class RecoveredFile:
    path: str
    size_bytes: int
    sha256: str
    sha512: str


@dataclass
class ScanResult:
    candidates: list
    entropy: list
    image_size: int
    duration_ms: float
    limit_reached: bool
    rejected_count: int = 0
    rejected_candidates: list = field(default_factory=list)

@dataclass(frozen=True)
class Walk:
    end: int | None
    status: str
    note: str = ""
    certain: bool = True
