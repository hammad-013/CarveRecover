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
        magic=bytes.fromhex("424d"),
        header_length=2,
    ),
    "pdf": FileType(
        id="pdf",
        label="PDF",
        group="Documents",
        magic=bytes.fromhex("255044462d"),
        header_length=5,
    ),
    "zip": FileType(
        id="zip",
        label="ZIP",
        group="Archives",
        magic=bytes.fromhex("504b0304"),
        header_length=4,
    ),
    "riff": FileType(
        id="riff",
        label="RIFF",
        group="Audio/Video",
        magic=bytes.fromhex("52494646"),
        header_length=12,
    ),
    "sqlite": FileType(
        id="sqlite",
        label="SQLite",
        group="Databases",
        magic=bytes.fromhex("53514c69746520666f726d6174203300"),
        header_length=16,
    ),
    "7z": FileType(
        id="7z",
        label="7-Zip",
        group="Archives",
        magic=bytes.fromhex("377abcaf271c"),
        header_length=6,
    ),
    "rtf": FileType(
        id="rtf",
        label="RTF",
        group="Documents",
        magic=bytes.fromhex("7b5c72746631"),
        header_length=6,
    ),
    "iso_bmff": FileType(
        id="iso_bmff",
        label="ISO BMFF",
        group="Audio/Video",
        magic=bytes.fromhex("66747970"),
        header_length=12,
        magic_offset=4,
    ),
    "gzip": FileType(
        id="gzip",
        label="Gzip",
        group="Archives",
        magic=bytes.fromhex("1f8b08"),
        header_length=3,
    ),
    "elf": FileType(
        id="elf",
        label="ELF",
        group="Executables",
        magic=bytes.fromhex("7f454c46"),
        header_length=4,
    ),
    "ogg": FileType(
        id="ogg",
        label="OGG",
        group="Audio/Video",
        magic=bytes.fromhex("4f676753"),
        header_length=4,
    ),
    "midi": FileType(
        id="midi",
        label="MIDI",
        group="Audio/Video",
        magic=bytes.fromhex("4d546864"),
        header_length=14,
    ),
    "ole2": FileType(
        id="ole2",
        label="OLE2",
        group="Documents",
        magic=bytes.fromhex("d0cf11e0a1b11ae1"),
        header_length=8,
    ),
    "tiff_le": FileType(
        id="tiff_le",
        label="TIFF (LE)",
        group="Images",
        magic=bytes.fromhex("49492a00"),
        header_length=8,
    ),
    "tiff_be": FileType(
        id="tiff_be",
        label="TIFF (BE)",
        group="Images",
        magic=bytes.fromhex("4d4d002a"),
        header_length=8,
    ),
    "mp3_id3": FileType(
        id="mp3_id3",
        label="MP3 (ID3)",
        group="Audio/Video",
        magic=bytes.fromhex("494433"),
        header_length=10,
    ),
    "mp3_sync": FileType(
        id="mp3_sync",
        label="MP3 (sync)",
        group="Audio/Video",
        magic=bytes.fromhex("fffb"),
        header_length=4,
    ),
    "pe": FileType(
        id="pe",
        label="PE",
        group="Executables",
        magic=bytes.fromhex("4d5a"),
        header_length=2,
    ),
}


def get_types(ids: list[str]) -> list[FileType]:
    result = []
    for tid in ids:
        if tid not in REGISTRY:
            raise ValueError(f"unknown file type: {tid}")
        result.append(REGISTRY[tid])
    return result


def longest_magic(types: list[FileType]) -> int:
    if not types:
        raise ValueError("types list is empty")
    return max(len(t.magic) for t in types)
