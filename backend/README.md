# CarveRecover — engine

Pure-Python file carving engine. It scans a raw disk image for known
file-type signatures, locates where each candidate ends, validates its
internal structure, extracts the bytes, hashes the result, and assembles
a full scan report — all using the standard library only. A candidate
leaves the engine with one of five status labels: **valid** (end marker
found, structure intact), **truncated** (structure is fine but the data
ends before the expected footer, likely a bad sector), **corrupt**
(structure breaks partway through — bad CRC, unexpected marker, or
inconsistent header fields), **size_guessed** (no end marker was found
so the size is an estimate based on header fields or a fixed upper
bound), or **rejected** (the magic bytes matched but the very first
structural check failed, so the hit was a false positive).
