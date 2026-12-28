"""Small synthetic fixtures, independent of dumps and the external skill."""
import json
from pathlib import Path
import struct
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import extract_check
from tbl import Table


def words(*values):
    return struct.pack(f"<{len(values)}I", *values)


def test_switch_and_control_bytes():
    data = words(13, extract.OVERLAY + 16) + b"@\x81\x40\xef\x00xyz" + words(0x27BDFFE8)
    table = Table(["40={br}", "8140=　"])
    name, rows = extract.extract(1477, 1100, data, table, "fr")
    assert name == "1477_1100"
    assert [(r["id"], r["jp"], r["fr"]) for r in rows] == [("1477_1100_00008", "{br}　[EF]", "")]
    assert table.encode(rows[0]["jp"]) == data[8:12]


def test_shared_low_half_and_signed_addiu():
    # Two jumps with lui in the delay slots, then one addiu a0,a0,-0x1b7c.
    target = (extract.OVERLAY + 16) >> 2
    jump = 0x08000000 | (target & 0x3FFFFFF)
    data = words(jump, 0x3C04800E, jump, 0x3C04800E, 0x2484E484)
    assert extract.references(data, extract.OVERLAY, 0, len(data))[4] == ["4+10", "C+10"]


def test_fixed_field_off_word_boundary(monkeypatch):
    monkeypatch.setitem(extract.FIXED, 1501, [(8, 20, 12, 5)])
    data = words(0, 0x27BDFFE8) + b"abcde\x81\x40" + bytes(5)
    assert list(extract.fields(1501, data)) == [(13, 15, 7)]
    with pytest.raises(ValueError, match="padding"):
        list(extract.fields(1501, data[:-1] + b"x"))


def test_check_uses_committed_japanese_and_allows_english():
    table = Table(["8140=　"])
    data = words(0) + b"\x81\x40\0\0" + words(0x27BDFFE8, 0x3C04800E, 0x2484E484)
    _, rows = extract.extract(1477, 1100, data, table)
    translated = [dict(rows[0], en="Translation", status="done")]
    assert extract_check.check_rows(1477, data, table, rows, translated)["bytes"] == 3
    with pytest.raises(ValueError, match="changed jp"):
        extract_check.check_rows(1477, data, table, rows, [dict(rows[0], jp="")])
    with pytest.raises(ValueError, match="row count"):
        extract_check.check_rows(1477, data, table, rows, [])


def test_dump_preserves_edits(tmp_path):
    extract.dump(tmp_path, [("exe", [{"en": "keep"}])])
    extract.dump(tmp_path, [("exe", [{"en": ""}])])
    assert json.loads((tmp_path / "exe.json").read_text(encoding="utf-8")) == [{"en": "keep"}]
