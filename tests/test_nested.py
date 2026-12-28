"""The caches of tools/gfx_nested.py are not trusted: a lost copy would stay Japanese unseen. No disc images."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gfx_nested
import hexa_archive
import ike

TIM = b"\x10\0\0\0" + bytes(range(64))


def archive(folder):
    """Two records, each holding a copy of TIM after its first byte."""
    record = b"head" + ike.encode(TIM, ike.MAGIC + bytes(8), ike.greedy(TIM))
    header = struct.pack("<7I6I", 0, 0, 0, 0, 0, 0, 2, 1, 1, len(record), 2, 2, len(record))
    path = folder / "HEXAMOON.BIN"
    path.write_bytes(b"".join(x.ljust(hexa_archive.SECTOR, b"\0") for x in (header, record, record)))
    return path


def setup(folder, monkeypatch):
    path = archive(folder)
    found = gfx_nested.derive(path.read_bytes())
    monkeypatch.setattr(hexa_archive, "BIN", path)
    monkeypatch.setattr(gfx_nested, "CACHE", folder / "nested")
    monkeypatch.setattr(gfx_nested, "INDEX_SHA", hashlib.sha1(json.dumps(found).encode()).hexdigest())
    gfx_nested.index.cache_clear()
    return found


def test_a_cache_that_lost_one_copy_is_made_again(tmp_path, monkeypatch):
    found = setup(tmp_path, monkeypatch)
    assert len(found) == 1 and len(found[0]["sites"]) == 2
    short = [dict(found[0], sites=found[0]["sites"][1:])]
    cache = tmp_path / "nested/index.json"
    cache.parent.mkdir()
    cache.write_text(json.dumps(short), encoding="utf-8")
    try:
        assert gfx_nested.index() == found
        assert json.loads(cache.read_text(encoding="utf-8")) == found
    finally:
        gfx_nested.index.cache_clear()


def test_a_stale_cached_picture_is_made_again(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    try:
        path = gfx_nested.load("n0000")
        path.write_bytes(b"stale")
        assert gfx_nested.load("n0000").read_bytes() == TIM
    finally:
        gfx_nested.index.cache_clear()
