"""Walker for MPEG audio (MP3) streams.
Accepts either an ID3v2 tag followed by MPEG frames, or raw frame sync.
A frame header carries the bitrate, sample rate and padding needed to compute
the frame length. Three consecutive valid frames are required before the data
is accepted as MP3.
"""

from .models import Walk, VALID, TRUNCATED, REJECTED
from .walkers import finder_from_walker, validator_from_walker
from .endfinders import END_FINDERS
from .validators import VALIDATORS

BITRATE_MPEG1 = [None, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, None]
BITRATE_MPEG2 = [None, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, None]
SAMPLE_RATE = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}


def mp3_frame_length(header4: bytes) -> int | None:
    if len(header4) < 4 or header4[0] != 0xFF:
        return None

    b1, b2 = header4[1], header4[2]
    if (b1 & 0xE0) != 0xE0:
        return None

    version = (b1 >> 3) & 0x03
    layer = (b1 >> 1) & 0x03
    if version == 1 or layer != 1:
        return None

    bitrate_idx = (b2 >> 4) & 0x0F
    sample_idx = (b2 >> 2) & 0x03
    if bitrate_idx in (0, 15) or sample_idx == 3:
        return None

    table = BITRATE_MPEG1 if version == 3 else BITRATE_MPEG2
    bitrate = table[bitrate_idx]
    sample_rate = SAMPLE_RATE[version][sample_idx]
    padding = (b2 >> 1) & 0x01

    factor = 144 if version == 3 else 72
    return factor * bitrate * 1000 // sample_rate + padding


def _skip_id3(data: bytes):
    if not data.startswith(b"ID3"):
        return 0, True

    if len(data) < 10:
        return 0, False

    version = data[3]
    if version not in (2, 3, 4):
        return 0, None

    size_bytes = data[6:10]
    if any(b & 0x80 for b in size_bytes):
        return 0, None

    size = ((size_bytes[0] & 0x7F) << 21 | (size_bytes[1] & 0x7F) << 14
            | (size_bytes[2] & 0x7F) << 7 | (size_bytes[3] & 0x7F))

    start = 10 + size
    if version == 4 and (data[5] & 0x10):
        start += 10

    if start > len(data):
        return 0, False
    return start, True


def walk_mp3(data: bytes) -> Walk:
    pos, id3_state = _skip_id3(data)
    if id3_state is False:
        return Walk(None, TRUNCATED, "ID3 tag cut off")
    if id3_state is None:
        return Walk(None, REJECTED, "invalid ID3 header")

    frames = 0
    while pos + 4 <= len(data):
        length = mp3_frame_length(data[pos:pos + 4])
        if length is None:
            break
        if pos + length > len(data):
            if frames >= 3:
                return Walk(None, TRUNCATED, "MP3 frame cut off")
            return Walk(None, REJECTED, "too few complete MP3 frames")
        frames += 1
        pos += length

    if frames < 3:
        return Walk(None, REJECTED, f"only {frames} MP3 frames found")

    if pos == len(data):
        return Walk(len(data), VALID, certain=False)

    if data[pos:pos + 3] == b"TAG" and pos + 128 <= len(data):
        pos += 128

    return Walk(pos, VALID)


END_FINDERS["mp3_id3"] = finder_from_walker(walk_mp3)
VALIDATORS["mp3_id3"] = validator_from_walker(walk_mp3)
END_FINDERS["mp3_sync"] = finder_from_walker(walk_mp3)
VALIDATORS["mp3_sync"] = validator_from_walker(walk_mp3)
