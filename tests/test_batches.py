"""The batch tool's rules for this game: widths in pixels, rows per window, codes, glossary across a window."""
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches

ENTRIES = batches.index()
TERMS = [(["ミューズ"], ["Muse"], ["Muze"])]


def check(key, en, terms=(), **window):
    batches.show(ENTRIES, window.items())
    return batches.problems(ENTRIES[key], en, list(terms))


def test_width_and_rows():
    one = "1478_1010_000FC"  # a window of one row: two more rows are free
    assert check(one, "You're awake?") == []
    assert check(one, "Finally up,{br}sleepyhead?") == []
    assert any("rows" in p for p in check(one, "a{br}b{br}c{br}d"))
    assert any("over the 288px" in p for p in check(one, "W" * 60))
    first_of_three = "1478_1010_001E8"
    assert any("rows" in p for p in check(first_of_three, "one{br}two"))


def test_battle_map_windows_get_no_spare_rows():
    rows = [e for e in ENTRIES.values() if e["id"].startswith("1482_20200_") and e["box"] == "battle"]
    assert rows and all(batches.rows_allowed(e) == 1 + e["jp"].count("{br}") for e in rows)


def test_codes_and_characters():
    key = next(k for k, e in ENTRIES.items() if e["jp"].startswith("{T2}"))
    assert any("control codes" in p for p in check(key, "No code"))
    assert any("unencodable" in p for p in check("1478_1010_000FC", "caf\u00e9"))
    assert check("1478_1010_000FC", "La la \u266a") == []


def test_term_may_move_to_another_row_of_its_window():
    a, b = next((ids[0], ids[1]) for w, ids in _windows() if len(ids) == 2
                and batches.has_term(ENTRIES[ids[0]]["jp"], "ミューズ") and "ミューズ" not in ENTRIES[ids[1]]["jp"]
                and not any(h in ENTRIES[ids[0]]["jp"] for h in batches.HONORIFICS))
    assert any("glossary" in p for p in check(a, "She is here", TERMS, **{b: "right now"}))
    assert not any("glossary" in p for p in check(a, "She is here,", TERMS, **{b: "Muse is"}))


def _windows():
    batches.uses("")
    return batches._windows.items()
