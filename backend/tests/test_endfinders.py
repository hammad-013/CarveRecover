

import io

from engine.endfinders import find_forward, end_jpeg, end_png, end_zip, end_bmp, end_gif, end_pdf
from tests.helpers import tiny_png, tiny_bmp, tiny_gif, tiny_jpeg, tiny_pdf, tiny_zip, run


def test_find_forward_across_chunks():
    f = io.BytesIO(b"a" * 10 + b"XYZ" + b"a" * 10)
    assert find_forward(f, 0, b"XYZ", 23, chunk=11) == 10
    assert find_forward(f, 0, b"XYZ", 12, chunk=11) == -1    
    assert find_forward(f, 11, b"XYZ", 23, chunk=5) == -1     




def test_jpeg_footer(tmp_path):
    data = tiny_jpeg()
    r = run(end_jpeg, tmp_path, data + b"junk")
    assert (r.end, r.found) == (len(data), True)


def test_jpeg_without_footer_is_a_guess(tmp_path):
    data = tiny_jpeg()[:-2]
    r = run(end_jpeg, tmp_path, data)
    assert r.found is False
    assert r.method == "max_size"


def test_jpeg_footer_beyond_limit(tmp_path):
    data = tiny_jpeg()
    r = run(end_jpeg, tmp_path, data, limit=30)
    assert r.found is False



def test_each_finder_stops_at_end_of_real_file(tmp_path):
    for finder, build in [
        (end_jpeg, tiny_jpeg),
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


def test_pdf_uses_last_eof_before_next_pdf(tmp_path):
    first = tiny_pdf()
    update = b"\n% incremental update\nstartxref\n10\n%%EOF"
    combined = first + update
    second = tiny_pdf()
    r = run(end_pdf, tmp_path, combined + b"\n" + second)
    assert r.found is True
    assert r.end == len(combined)
