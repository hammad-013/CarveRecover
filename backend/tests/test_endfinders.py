
import io

from engine.endfinders import find_forward, end_jpeg, end_png, end_zip, end_bmp, end_gif, end_pdf
from tests.helpers import tiny_png, tiny_bmp, tiny_gif, tiny_jpeg, tiny_pdf, tiny_zip



def test_find_forward_across_chunks():
    f = io.BytesIO(b"a" * 10 + b"XYZ" + b"a" * 10)
    assert find_forward(f, 0, b"XYZ", 23, chunk=11) == 10
    assert find_forward(f, 0, b"XYZ", 12, chunk=11) == -1     
    assert find_forward(f, 11, b"XYZ", 23, chunk=5) == -1     


def run(finder, tmp_path, blob, start=0, limit=None):
    p = tmp_path / "x.bin"; p.write_bytes(blob)
    with open(p, "rb") as f:
        return finder(f, start, len(blob) if limit is None else limit)



def test_jpeg_footer(tmp_path):
    blob = bytes.fromhex("ffd8ff") + b"A" * 50 + bytes.fromhex("ffd9") + b"junk"
    r = run(end_jpeg, tmp_path, blob)
    assert (r.end, r.found) == (55, True)

def test_jpeg_without_footer_is_a_guess(tmp_path):
    blob = bytes.fromhex("ffd8ff") + b"A" * 50
    r = run(end_jpeg, tmp_path, blob)
    assert (r.end, r.found, r.method) == (53, False, "max_size")

def test_jpeg_footer_beyond_limit(tmp_path):
    blob = bytes.fromhex("ffd8ff") + b"A" * 50 + bytes.fromhex("ffd9")
    assert run(end_jpeg, tmp_path, blob, limit=30).found is False


def test_each_finder_stops_at_end_of_real_file(tmp_path):
    for finder, build in [
        (end_png, tiny_png),
        (end_gif, tiny_gif),
        (end_bmp, tiny_bmp),
        (end_pdf, tiny_pdf),
        (end_zip, tiny_zip),
    ]:
        data = build()
        r = run(finder, tmp_path, data + b"junk")
        assert (r.end, r.found) == (len(data), True), finder.__name__



def test_zip_comment_is_included(tmp_path):
    data = tiny_zip(comment=b"hello")
    assert run(end_zip, tmp_path, data + b"junk").end == len(data)



def test_bmp_absurd_size_field(tmp_path):
    blob = bytearray(tiny_bmp()); blob[2:6] = (10**9).to_bytes(4, "little")
    assert run(end_bmp, tmp_path, bytes(blob)).found is False



def test_finders_respect_start_offset(tmp_path):
    data = tiny_png()
    r = run(end_png, tmp_path, bytes(100) + data + b"junk", start=100)
    assert r.end == 100 + len(data)
