"""Structural validators: inspect carved bytes and return a status string and note.

Rule of thumb:
  First structural check fails  → REJECTED
  Later check fails              → CORRUPT
  Running out of data            → TRUNCATED
"""

import io
import struct
import zipfile
import zlib

from .models import VALID, CORRUPT, TRUNCATED, REJECTED
from .endfinders import walk_gif_blocks



def validate_png(data: bytes) -> tuple[str, str]:
    if len(data) < 8 or data[:8] != bytes.fromhex("89504e470d0a1a0a"):
        return REJECTED, "bad PNG signature"

    pos = 8
    first_chunk = True

    while pos < len(data):
        if pos + 8 > len(data):
            return TRUNCATED, "chunk header cut off"

        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]

        if first_chunk:
            if ctype != b"IHDR" or length != 13:
                return REJECTED, "first chunk is not IHDR with length 13"
            first_chunk = False

        if pos + 12 + length > len(data):
            return TRUNCATED, f"chunk {ctype!r} body cut off"

        body = data[pos + 8:pos + 8 + length]
        stored_crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        calc_crc = zlib.crc32(ctype + body) & 0xFFFFFFFF

        if stored_crc != calc_crc:
            return CORRUPT, f"CRC mismatch in chunk {ctype!r}"

        if ctype == b"IEND":
            return VALID, ""

        pos += 12 + length

    return TRUNCATED, "IEND chunk not found"



def validate_jpeg(data: bytes) -> tuple[str, str]:
    if len(data) < 3 or data[:3] != bytes.fromhex("ffd8ff"):
        return REJECTED, "bad JPEG SOI signature"

    i = 2 
    first_marker = True

    while i < len(data):
        if data[i] != 0xFF:
            return CORRUPT, f"expected FF at offset {i}, got {data[i]:#04x}"
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            return TRUNCATED, "stream ends in padding FFs"

        marker = data[i]
        i += 1

        if marker == 0xD9:  
            return VALID, ""

        if marker == 0x01 or 0xD0 <= marker <= 0xD8:
            first_marker = False
            continue

        if i + 2 > len(data):
            return TRUNCATED, f"length field for marker FF {marker:02X} cut off"

        length = struct.unpack(">H", data[i:i + 2])[0]
        if length < 2:
            if first_marker:
                return REJECTED, f"first marker FF {marker:02X} has length < 2"
            return CORRUPT, f"marker FF {marker:02X} has length < 2"

        if marker == 0x00:
            if first_marker:
                return REJECTED, "first marker id is 0x00 (invalid)"
            return CORRUPT, "invalid marker id 0x00"

        segment_end = i + length
        if segment_end > len(data):
            return TRUNCATED, f"segment FF {marker:02X} extends past end"

        first_marker = False

        if marker == 0xDA:  
            i = segment_end
            while i < len(data):
                if data[i] == 0xFF:
                    if i + 1 >= len(data):
                        return TRUNCATED, "entropy stream ends mid-escape"
                    nxt = data[i + 1]
                    if nxt == 0x00 or 0xD0 <= nxt <= 0xD7:
                        i += 2 
                    else:
                        break  
                else:
                    i += 1
        else:
            i = segment_end

    return TRUNCATED, "no EOI marker found"


def validate_pdf(data: bytes) -> tuple[str, str]:
    """Validate PDF: header, obj presence, %%EOF tail, startxref."""
    if not (data.startswith(b"%PDF-1.") or data.startswith(b"%PDF-2.")):
        return REJECTED, "bad PDF header"
    if b"%%EOF" not in data[-1024:]:
        return TRUNCATED, "%%EOF not in last 1024 bytes"
    if b"obj" not in data:
        return REJECTED, "no obj keyword found"
    if b"startxref" not in data:
        return CORRUPT, "no startxref"
    return VALID, ""



def validate_zip(data: bytes) -> tuple[str, str]:
    """Validate ZIP: local header sanity, EOCD, zipfile structural check."""
    if len(data) < 4 or data[:4] != b"PK\x03\x04":
        return REJECTED, "bad ZIP signature"

    if len(data) >= 6:
        version_needed = struct.unpack("<H", data[4:6])[0]
        if version_needed > 63:
            return REJECTED, "ZIP version needed > 63"

    if len(data) < 30:
        return TRUNCATED, "too short for a ZIP local header"

    fname_len = struct.unpack("<H", data[26:28])[0]
    if fname_len == 0:
        return REJECTED, "ZIP local header sanity failed (empty filename)"

    eocd_sig = b"\x50\x4b\x05\x06"
    idx = data.rfind(eocd_sig)
    if idx == -1 or len(data) - idx < 22:
        return TRUNCATED, "EOCD record not found or truncated"

    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
        bad = zf.testzip()
        if bad is not None:
            return CORRUPT, f"CRC error in entry {bad!r}"
    except zipfile.BadZipFile as exc:
        return CORRUPT, str(exc)

    return VALID, ""



def validate_gif(data: bytes) -> tuple[str, str]:
    """Validate GIF: header version, block walk, trailer."""
    if len(data) < 6 or data[:6] not in (b"GIF87a", b"GIF89a"):
        return REJECTED, "bad GIF header"
    if len(data) < 13:
        return TRUNCATED, "LSD cut off"

    flags = data[6 + 4]  
    pos = 13
    if flags & 0x80:
        gct_entries = 2 ** ((flags & 7) + 1)
        pos += 3 * gct_entries

    f = io.BytesIO(data)
    end_pos, result = walk_gif_blocks(f, pos, len(data))

    if result == "ok":
        return VALID, ""
    if result == "corrupt":
        return CORRUPT, "unknown GIF block identifier"
    return TRUNCATED, "GIF data truncated before trailer"



def validate_bmp(data: bytes) -> tuple[str, str]:
    if len(data) < 2 or data[:2] != b"BM":
        return REJECTED, "bad BMP signature"
    if len(data) < 18:
        return TRUNCATED, "BMP header cut off"

    size = struct.unpack("<I", data[2:6])[0]
    dib_size = struct.unpack("<I", data[14:18])[0]

    if size < 26 or dib_size not in (12, 40, 108, 124):
        return REJECTED, f"BMP size or DIB header size invalid (size={size}, dib={dib_size})"

    if len(data) < 14:
        return TRUNCATED, "pixel offset field cut off"
    pixel_offset = struct.unpack("<I", data[10:14])[0]

    if pixel_offset >= size:
        return CORRUPT, "pixel data offset is at or beyond file size"

    if len(data) < size:
        return TRUNCATED, "file shorter than size field"

    return VALID, ""



VALIDATORS: dict[str, object] = {
    "jpeg": validate_jpeg,
    "png":  validate_png,
    "pdf":  validate_pdf,
    "zip":  validate_zip,
    "gif":  validate_gif,
    "bmp":  validate_bmp,
}
