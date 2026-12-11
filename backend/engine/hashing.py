import hashlib


def hash_file(path, start=0, end=None, chunk=1 << 20) -> tuple[str, str]:
    h256 = hashlib.sha256()
    h512 = hashlib.sha512()

    with open(path, "rb") as fh:
        fh.seek(start)
        remaining = (end - start) if end is not None else None

        while True:
            if remaining is not None:
                to_read = min(chunk, remaining)
            else:
                to_read = chunk

            piece = fh.read(to_read)
            if not piece:
                break

            h256.update(piece)
            h512.update(piece)

            if remaining is not None:
                remaining -= len(piece)
                if remaining <= 0:
                    break

    return h256.hexdigest(), h512.hexdigest()
