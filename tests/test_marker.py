"""Marker engine invariants, no disc images required."""
from pathlib import Path
import random
import struct
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]/"tools"))
import ike
import latin
import marker


def test_all_printable_glyphs_and_plane_isolation():
    assert list(latin.GLYPHS) == list(map(chr,range(32,127)))
    assert len(set(latin.GLYPHS.values())) == 95
    assert len(latin.PHRASE) <= 128
    buf = bytearray(b"\xff"*(544+32768))
    struct.pack_into("<HH",buf,540,64,256)
    out = latin.patch_font(buf)
    assert buf[:544] == out[:544]
    assert all((a^b) & ~0x11 == 0 for a,b in zip(buf,out))
    for c,cols in latin.GLYPHS.items():
        assert len(cols)<latin.width(c)<=12
        assert max(cols)<512
        row,col = divmod(latin.encode(c)[0],21)
        for x in range(12):
            p = row*12*256 + col*12+x
            bits = sum(((out[544+p//2+y*128] >> (4*(p%2)))&1)<<y for y in range(12))
            assert bits == (cols[x]<<2 if x<len(cols) else 0)
    with pytest.raises(ValueError):
        latin.encode("é")


def test_pangram_expansion():
    for tag in ("[000]", "[III]", "[WWW]", "[OMN]"):
        for group in ("dialogue","choice","disc","options","diagnostic","card","slot"):
            limit = marker.LIMITS[group]
            text, coded = marker.suffix(limit-latin.width(tag))
            assert coded[0]==223
            assert latin.encode(latin.PHRASE[:coded[1]])+coded[2:] == latin.encode(text)
            assert latin.width(tag+text)==limit


def test_relocate_and_protect_shared_lui():
    data = bytearray(64)
    struct.pack_into("<III",data,0,0x3c04800e,0x2484e490,0x800de490)
    row = dict(id="mock_00010",ptr=["0+4","8"])
    with pytest.raises(AssertionError):
        marker.relocate(data,0x800de480,row,0xA000)
    marker.relocate(data,0x800de480,row,0x21)
    assert struct.unpack_from("<III",data)==(0x3c04800e,0x2484e4a1,0x800de4a1)


@pytest.mark.parametrize("distance",[1,3,256,257,512,513,1024,1025,2048,2049,4096,4097,8192])
def test_ike_flags_distance_and_length(distance):
    header = ike.MAGIC + bytes(8)
    rng = random.Random(distance)
    block = rng.randbytes(distance)
    data = block + (block*300)[:272]
    for length in (*range(3,18),272):
        raw = data[:distance+length]
        packed = ike.compress(raw,header)
        assert int.from_bytes(packed[6:8],"little")==len(packed)-13
        assert int.from_bytes(packed[11:13],"little")==len(raw)
        assert ike.decompress(packed)==raw
