"""The bank checks of tools/gate.py catch broken builds. No disc images required."""
from pathlib import Path
import struct
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gate
import ike
import insert
import romdiff


def stream(data):
    return ike.encode(data, ike.MAGIC + bytes(8), ike.greedy(data))


def test_a_corrupted_whole_picture_is_caught():
    old, new = stream(bytes(range(200))), stream(bytes(range(200))[::-1])
    wanted = bytes(range(200))[::-1]
    assert gate.whole("p", old, new, wanted) == []
    broken = bytearray(new)
    broken[2] ^= 1
    assert gate.whole("p", old, bytes(broken), wanted)
    broken = bytearray(new)
    broken[20] ^= 1
    assert gate.whole("p", old, bytes(broken), wanted)


def credits():
    """A record that is an index of two pictures, its redraw (the first one longer) and what the check wants."""
    first, second = stream(b"one " * 8), stream(b"two " * 8)
    start = 24
    at = [start, start + len(first) + -len(first) % 4]
    old = bytearray(struct.pack("<6I", 3 << 16, 0, 1, at[0], 2, at[1]) + first)
    old += bytes(at[1] - len(old)) + second + bytes(200)
    redraw = stream(bytes(range(40)))
    sites = [(at[0], len(first)), (at[1], len(second))]
    new = insert.repack(bytes(old), [(at[0], len(first), redraw), (at[1], len(second), None)])
    return bytes(old), bytes(new), sites, {at[0]: bytes(range(40))}


def test_a_credit_entry_that_points_at_another_card_is_caught():
    old, new, sites, wanted = credits()
    assert gate.pictures_inside("r", old, new, sites, wanted) == []
    broken = bytearray(new)
    broken[20:24] = broken[12:16]  # card 2 shows card 1
    assert gate.pictures_inside("r", old, bytes(broken), sites, wanted)


def test_bytes_beside_a_picture_inside_a_record_must_stay():
    picture = stream(b"before " * 8)
    old = b"head" + picture + bytes(100) + b"tail"
    redraw = stream(b"abcdabcd")
    assert len(redraw) <= len(picture)
    new = b"head" + redraw.ljust(len(picture), b"\0") + bytes(100) + b"tail"
    sites, wanted = [(4, len(picture))], {4: b"abcdabcd"}
    assert gate.pictures_inside("r", old, new, sites, wanted) == []
    assert gate.pictures_inside("r", old, new[:-1] + b"!", sites, wanted)
    assert gate.pictures_inside("r", old, old, sites, wanted)  # the Japanese left in


def bank(low):
    """A bank whose code (lui, addiu) reads a string at 0x10, relocated to 0x20 when low says so."""
    base = 0x800E0000
    code = struct.pack("<II", 0x3C04800E, 0x24840000 | low)
    old = (struct.pack("<II", 0x3C04800E, 0x24840010) + bytes(8) + b"jp\0").ljust(48, b"\0")
    row = {"id": "x_00010", "ptr": ["0+4"], "fixed": False, "max": 2, "box": "dialogue", "en": "Hi", "jp": "jp"}
    other = {"id": "x_00020", "ptr": [], "fixed": True, "max": 7, "box": "dialogue", "en": "", "jp": "p2"}
    old = old[:0x20] + b"p2\0" + old[0x23:]
    new = bytearray(code + old[8:])
    return base, old, new, [row, other]


def test_a_pointer_left_at_an_emptied_slot_is_caught():
    base, old, new, rows = bank(0x10)
    hi = insert.encode("Hi")
    new[0x10:0x13] = hi + b"\0"
    rows = rows[:1]
    args = (base, rows, set(), [], lambda r: b"jp")
    found, writes, moved = gate.text_bank("x", old, bytes(new), *args)
    assert found == [] and moved == [] and romdiff.check(old, bytes(new), [], writes)[0] == []
    new[0x10:0x13] = bytes(3)  # the pointer now reads an empty string
    assert gate.text_bank("x", old, bytes(new), *args)[0]


def test_a_byte_left_in_a_vacated_slot_is_not_a_logged_write():
    base, old, new, rows = bank(0x20)
    other = rows[1]
    other["en"], other["fixed"] = "", False
    new[0x10:0x14] = bytes(4)
    new[0x20:0x23] = insert.encode("Hi") + b"\0"
    found, writes, moved = gate.text_bank("x", old, bytes(new), base, rows[:1], set(), [], lambda r: b"jp")
    assert moved == [("x_00010", 0x10, 0x13)]
    new[0x11] = 0x41
    assert romdiff.check(old, bytes(new), [], writes)[0]


def test_a_missing_box_shot_fails(tmp_path):
    """One proof per group of docs/boxes.tsv: none, and one gone, both fail."""
    table = gate.boxes.read_tsv(gate.ROOT / "docs/boxes.tsv", 5)
    missing = gate.box_export(tmp_path)
    assert len(missing) == len(table) and all("no shot file" in p for p in missing)
    for row in table:
        (tmp_path / row[3]).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / row[3]).write_bytes(b"shot")
    assert gate.box_export(tmp_path) == []
    (tmp_path / table[0][3]).unlink()
    found = gate.box_export(tmp_path)
    assert len(found) == 1 and found[0].startswith(table[0][0] + ": no shot file")
