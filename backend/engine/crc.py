"""CRC algorithms that are not zlib.crc32.
Ogg uses the direct (non-reflected) CRC-32 polynomial 0x04C11DB7, seeded with
zero and with the checksum field zeroed while it is computed.
"""

_TABLE = []
for _i in range(256):
    _c = _i << 24
    for _ in range(8):
        _c = ((_c << 1) ^ 0x04C11DB7) if _c & 0x80000000 else (_c << 1)
        _c &= 0xFFFFFFFF
    _TABLE.append(_c)


def ogg_crc(data: bytes) -> int:
    crc = 0
    for b in data:
        crc = ((crc << 8) & 0xFFFFFFFF) ^ _TABLE[((crc >> 24) & 0xFF) ^ b]
    return crc
