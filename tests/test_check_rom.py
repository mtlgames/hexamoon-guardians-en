"""check_rom refuses a dump that isn't the listed one."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom


def listing(tmp_path, monkeypatch, digest):
    monkeypatch.setattr(check_rom, "ROOT", tmp_path)
    path = tmp_path / "rom.sha1"
    path.write_text(f"# comment\n{digest}  a disc.bin\n", encoding="utf-8")
    return path


def test_accepts_listed_dump(tmp_path, monkeypatch):
    (tmp_path / "a disc.bin").write_bytes(b"dump")
    check_rom.check(listing(tmp_path, monkeypatch, hashlib.sha1(b"dump").hexdigest()))


def test_rejects_other_dump(tmp_path, monkeypatch):
    (tmp_path / "a disc.bin").write_bytes(b"patched")
    with pytest.raises(SystemExit, match="expected"):
        check_rom.check(listing(tmp_path, monkeypatch, hashlib.sha1(b"dump").hexdigest()))


def test_rejects_missing_dump(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="missing"):
        check_rom.check(listing(tmp_path, monkeypatch, "0" * 40))


def test_both_discs_are_listed():
    lines = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
    assert [l.split("(Disc ")[1] for l in lines if l] == ["1).bin", "2).bin"]
