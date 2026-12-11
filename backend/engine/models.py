from dataclasses import dataclass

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
    max_file_size: int = 10 * 1024 * 1024   # 10 MiB
    chunk_size: int = 4 * 1024 * 1024       # 4 MiB
    max_candidates: int = 5000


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
