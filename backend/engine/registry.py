from engine.models import FileType


REGISTRY: dict[str, FileType] = {
    "jpeg": FileType(
        id="jpeg",
        label="JPEG",
        group="Images",
        magic=bytes.fromhex("ffd8ff"),
        header_length=3,
    ),
    "png": FileType(
        id="png",
        label="PNG",
        group="Images",
        magic=bytes.fromhex("89504e470d0a1a0a"),
        header_length=8,
    ),
    "gif": FileType(
        id="gif",
        label="GIF",
        group="Images",
        magic=bytes.fromhex("47494638"),
        header_length=6,
    ),
    "bmp": FileType(
        id="bmp",
        label="BMP",
        group="Images",
        magic=bytes.fromhex("424d"),   # "BM"
        header_length=2,
    ),
    "pdf": FileType(
        id="pdf",
        label="PDF",
        group="Documents",
        magic=bytes.fromhex("255044462d"),  # "%PDF-"
        header_length=5,
    ),
    "zip": FileType(
        id="zip",
        label="ZIP",
        group="Archives",
        magic=bytes.fromhex("504b0304"),
        header_length=4,
    ),
}


def get_types(ids: list[str]) -> list[FileType]:
    """Return FileType objects for the given ids; raise ValueError for any unknown id."""
    result = []
    for tid in ids:
        if tid not in REGISTRY:
            raise ValueError(f"unknown file type: {tid}")
        result.append(REGISTRY[tid])
    return result


def longest_magic(types: list[FileType]) -> int:
    """Return the length of the longest magic sequence; raise ValueError on empty list."""
    if not types:
        raise ValueError("types list is empty")
    return max(len(t.magic) for t in types)
