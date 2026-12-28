"""Exercise the failure paths of the disc comparison without requiring the dumps."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
from identity_check import compare


@pytest.mark.parametrize("tail", [b"X", b"", b"ab"])
def test_reports_first_difference_after_full_chunk(tmp_path, tail):
    original = tmp_path / "original.bin"
    rebuilt = tmp_path / "rebuilt.bin"
    prefix = bytes(1024 * 1024)
    original.write_bytes(prefix + b"a")
    rebuilt.write_bytes(prefix + tail)
    offset = len(prefix) + (1 if tail == b"ab" else 0)
    with pytest.raises(AssertionError, match=f"at byte {offset:#x}$"):
        compare(original, rebuilt)
