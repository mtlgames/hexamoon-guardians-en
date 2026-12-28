"""The English inserter's invariants, no disc images required."""
from pathlib import Path
import struct
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import dictionary
import extract
import ike
import insert
import latin


def test_repack_moves_pictures_and_rewrites_the_index():
    head = struct.pack("<IIIIII", 3 << 16, 0, 1, 24, 2, 32)
    record = head + b"aaaaaa\0\0" + b"bbbb"
    out = insert.repack(record, [(24, 6, b"AAAAAAA"), (32, 4, None)])
    assert len(out) == len(record) + 0 and out[24:31] == b"AAAAAAA" and out[32:36] == b"bbbb"
    assert struct.unpack_from("<II", out, 16) == (2, 32)


def test_optimal_parse_round_trips_and_is_no_longer_than_greedy():
    far = bytes(range(256)) * 2 + b"XqrY" + bytes(900) + b"ZqrW"  # "qr" alone repeats, 904 bytes back
    data = far + bytes((n * 7 + n // 11) % 13 for n in range(3000))
    header = ike.MAGIC + bytes(8)
    best = ike.encode(data, header, ike.parse(data))
    assert ike.decompress(best) == data
    assert len(best) <= len(ike.encode(data, header, ike.greedy(data)))
    assert any(length == 2 and distance > 256 for length, distance in ike.parse(data))


def test_commands_keep_their_bytes_and_text_gets_glyphs():
    assert insert.encode("{N05}Hi{br}{space}♪") == b"N05" + bytes([ord("H") + 96, ord("i") + 96]) + b"@ " + bytes([224])


def test_dictionary_round_trip_leaves_commands_alone():
    texts = [insert.encode(f"{{R80}}Hexamoon Guardians, the Guardians of the moon {n}{{br}}") for n in range(20)]
    entries = dictionary.pick(texts)
    assert entries and len(dictionary.blobs(entries)[1]) == dictionary.DATA_BYTES
    for text in texts:
        packed = dictionary.pack(text, entries)
        assert dictionary.expand(packed, entries) == text
        assert len(packed) < len(text) and packed.startswith(b"R80") and packed.endswith(b"@") and b"\0" not in packed


def test_pad_and_options_land_on_the_highlights():
    for px in range(8, 130):
        blank = insert.pad(px)
        assert 4 * blank.count(" ") + 6 * blank.count("{space}") == px - px % 2
    for label in ("Vibration", "Attack Movies"):
        row = insert.options(label + " ON/OFF")
        for word, (start, end) in (("ON", insert.ON_BOX), ("OFF", insert.OFF_BOX)):
            left = row[:row.index(word)]
            at = latin.width(left.replace("{space}", "")) + 6 * left.count("{space}")
            # left minus right margin; the 3 is measured on screen (tools/centred.py): the ink sits that much further right
            assert abs(2 * at + latin.width(word) + 3 - start - end) <= 2


def test_place_merges_neighbouring_slots_and_moves_the_pointer():
    base = extract.OVERLAY
    data = bytearray(64)
    struct.pack_into("<II", data, 0, base + 16, base + 24)
    rows = [dict(id="a_00010", ptr=["0"], max=5, fixed=False), dict(id="a_00018", ptr=["4"], max=5, fixed=False)]
    out = insert.place(bytes(data), base, [(rows[0], b"x" * 3), (rows[1], b"y" * 11)], {})
    for n, (row, text) in enumerate(zip(rows, (b"x" * 3, b"y" * 11))):
        at = struct.unpack_from("<I", out, 4 * n)[0] - base
        assert at == row["at"] and out[at:at + len(text) + 1] == text + b"\0"
