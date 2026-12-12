"""Tests for engine.walk_sqlite — TDD: written before implementation."""

import struct
import pytest

from engine.walk_sqlite import walk_sqlite
from engine.models import VALID, CORRUPT, TRUNCATED, REJECTED
from tests.helpers import magic_only


def tiny_sqlite():
    import sqlite3, tempfile, os
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "t.db")
        con = sqlite3.connect(path)
        con.execute("create table t (x)")
        con.execute("insert into t values (1)")
        con.commit(); con.close()
        with open(path, "rb") as f:
            return f.read()


def test_sqlite_end_equals_file_size():
    data = tiny_sqlite()
    w = walk_sqlite(data)
    assert w.status == VALID
    assert w.end == len(data)


def test_magic_only_is_rejected():
    assert walk_sqlite(magic_only("sqlite")).status == REJECTED


def test_sqlite_bad_version_is_corrupt():
    data = bytearray(tiny_sqlite())
    data[18] = 9
    w = walk_sqlite(bytes(data))
    assert w.status == CORRUPT


def test_untrusted_page_count_gives_no_end():
    data = bytearray(tiny_sqlite())
    struct.pack_into(">I", data, 24, 99)
    w = walk_sqlite(bytes(data))
    assert w.end is None


def test_sqlite_page_size_not_power_of_two_is_rejected():
    data = bytearray(tiny_sqlite())
    struct.pack_into(">H", data, 16, 1000)
    w = walk_sqlite(bytes(data))
    assert w.status == REJECTED


def test_sqlite_cut_short_is_truncated():
    data = tiny_sqlite()
    w = walk_sqlite(data[:50])
    assert w.status == TRUNCATED
    assert w.end is None
