"""The review ledger and the movie tables: a missing report, an unsettled finding or a lost subtitle must fail."""
from pathlib import Path
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import findings
import movies

KEY = "1505_3000_009E8"
REPORT = f"""### Issues
#### Critical
None.
#### Important
- `{KEY}` - what it says; what is wrong - `{KEY}`: `New English`
#### Minor
- `{KEY}` - a matter of style - `{KEY}`: `Other`
### Assessment
Needs fixes - one.
"""


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """One report b001, listed, in a folder of its own. Returns settle(outcome, record) -> problems."""
    monkeypatch.setattr(findings, "path_of", lambda name: tmp_path / f"{name.split('/')[1]}.md")
    monkeypatch.setattr(findings, "REPORTS", tmp_path / "reports.tsv")
    monkeypatch.setattr(findings, "LEDGER", tmp_path / "findings.tsv")

    def settle(outcome=None, record="-", text=REPORT, names=()):
        report = tmp_path / "b001.md"
        report.write_text(text, encoding="utf-8")
        findings.write(findings.REPORTS, ["report", "sha1"], [["batch/b001", findings.digest(report)]])
        found = findings.serious(text)
        findings.write(findings.LEDGER, findings.HEAD, [["batch/b001", k, lv, outcome, record] for k, lv, _ in found if outcome])
        return findings.check(names)[0]
    settle.folder = tmp_path
    return settle


def test_each_serious_finding_must_be_settled(desk):
    now = findings.english()[KEY]
    assert len(findings.serious(REPORT)) == 1  # not the None, not the Minor
    assert any("not settled" in p for p in desk())
    assert any("not settled" in p for p in desk("open"))
    assert desk("fixed", f"{KEY}: {now}") == []
    assert any("no longer" in p for p in desk("fixed", f"{KEY}: Something the script does not say"))
    assert any("specific reason" in p for p in desk("dismissed", "turned down"))
    assert desk("dismissed", "The field holds eight bytes and this takes twelve.") == []


def test_reports_must_be_there_and_complete(desk):
    good = "dismissed", "The field holds eight bytes and this takes twelve."
    assert any("b002: not in" in p for p in desk(*good, names=["batch/b001", "batch/b002"]))
    assert any("no Assessment" in p for p in desk(*good, text=REPORT.split("### Assessment")[0]))
    assert any("one-bullet form" in p for p in desk(*good, text=REPORT.replace("- `", "**`", 1)))
    desk(*good)
    (desk.folder / "b001.md").write_text(REPORT + "x", encoding="utf-8")
    assert any("changed after" in p for p in findings.check()[0])
    (desk.folder / "b001.md").unlink()
    assert any("missing" in p for p in findings.check()[0])


def test_chapters_hold_every_line_and_subtitle(tmp_path, monkeypatch):
    synopsis = Path(batches.ROOT) / "docs/synopsis.md"
    assert batches.chapters(synopsis, tmp_path) == 0
    text = "".join(p.read_text(encoding="utf-8") for p in tmp_path.glob("*.txt"))
    assert all(f">> {r['id']} | {r['speaker']} (movie voice" in text for r in movies.table(movies.CUES))
    lost = [dict(r, plays="-") if r["movie"] == "ADV/MOV00102" else r for r in movies.table(movies.INVENTORY)]
    cues = movies.table(movies.CUES)
    monkeypatch.setattr(movies, "table", lambda path: lost if path == movies.INVENTORY else cues)
    assert batches.chapters(synopsis, tmp_path) == 1


def test_a_short_row_is_an_error(tmp_path):
    (tmp_path / "t.tsv").write_text("a\tb\n1\t2\n3\n", encoding="utf-8")
    with pytest.raises(ValueError):
        movies.table(tmp_path / "t.tsv")
