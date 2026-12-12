"""User-visible type table and carver resolution for CarveRecover.
"""

from .registry import REGISTRY
from .models import FileType

TYPES: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "jpeg":   ("JPEG",           "Images",       ("jpeg",)),
    "png":    ("PNG",            "Images",       ("png",)),
    "gif":    ("GIF",            "Images",       ("gif",)),
    "bmp":    ("BMP",            "Images",       ("bmp",)),
    "tiff":   ("TIFF",           "Images",       ("tiff_le", "tiff_be")),
    "webp":   ("WebP",           "Images",       ("riff",)),
    "pdf":    ("PDF",            "Documents",    ("pdf",)),
    "rtf":    ("RTF",            "Documents",    ("rtf",)),
    "doc":    ("Word 97-2003",   "Documents",    ("ole2",)),
    "xls":    ("Excel 97-2003",  "Documents",    ("ole2",)),
    "docx":   ("Word",           "Documents",    ("zip",)),
    "xlsx":   ("Excel",          "Documents",    ("zip",)),
    "pptx":   ("PowerPoint",     "Documents",    ("zip",)),
    "odt":    ("ODT",            "Documents",    ("zip",)),
    "zip":    ("ZIP",            "Archives",     ("zip",)),
    "7z":     ("7-Zip",          "Archives",     ("7z",)),
    "gzip":   ("Gzip",           "Archives",     ("gzip",)),
    "jar":    ("JAR",            "Archives",     ("zip",)),
    "apk":    ("APK",            "Archives",     ("zip",)),
    "wav":    ("WAV",            "Audio/Video",  ("riff",)),
    "avi":    ("AVI",            "Audio/Video",  ("riff",)),
    "mp3":    ("MP3",            "Audio/Video",  ("mp3_id3", "mp3_sync")),
    "mp4":    ("MP4",            "Audio/Video",  ("iso_bmff",)),
    "mov":    ("MOV",            "Audio/Video",  ("iso_bmff",)),
    "ogg":    ("OGG",            "Audio/Video",  ("ogg",)),
    "midi":   ("MIDI",           "Audio/Video",  ("midi",)),
    "sqlite": ("SQLite",         "Databases",    ("sqlite",)),
    "elf":    ("ELF",            "Executables",  ("elf",)),
    "exe":    ("PE Executable",  "Executables",  ("pe",)),
}

CARVER_DEFAULT: dict[str, str] = {
    "riff":     "wav",
    "zip":      "zip",
    "ole2":     "doc",
    "iso_bmff": "mp4",
    "tiff_le":  "tiff",
    "tiff_be":  "tiff",
    "mp3_id3":  "mp3",
    "mp3_sync": "mp3",
    "pe":       "exe",
}


def carvers_for(selected_type_ids: list[str]) -> list[FileType]:
    seen: dict[str, FileType] = {}
    for tid in selected_type_ids:
        if tid not in TYPES:
            raise ValueError(f"unknown type: {tid}")
        _, _, carver_ids = TYPES[tid]
        for cid in carver_ids:
            if cid not in REGISTRY:
                raise ValueError(f"carver {cid!r} is not in REGISTRY")
            if cid not in seen:
                seen[cid] = REGISTRY[cid]
    return list(seen.values())
