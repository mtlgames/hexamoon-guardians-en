"""Registers the QA sheets for the visual-QA gate (qa_gate.py init with this project's options); run it after every tour.

    python -X utf8 tools/qa_init.py [qa_gate init options]

Writes build/export.tsv (id, group, jp, en of every string) first: with it `qa_gate.py scope` names only the scenes that
showed a changed line.
"""
import json
import subprocess
import sys

import extract
from skill import SCRIPTS

ROOT = extract.ROOT


def main(args):
    rows = []
    for path in sorted((ROOT / "script").glob("*.json")):
        for r in json.loads(path.read_text(encoding="utf-8")):
            rows.append("\t".join([r["id"], path.stem] + [str(r[k]).replace("\t", " ").replace("\n", " ") for k in ("jp", "en")]))
    (ROOT / "build/export.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    return subprocess.run([
        sys.executable, "-X", "utf8", f"{SCRIPTS}/qa_gate.py", "init", "work/qa/manifest.tsv", "work/qa/tour",
        "--glob", "*.png", "--build", "build/hexamoon_en_disc1.cue", "--text-src", "script/*.json",
        "--export", "build/export.tsv", "--cover", "work/qa/cover", "--strings", "build/strings.tsv",
        "--ignore", "docs/**", "tools/**", "*.md", "tests/**", ".*", ".claude/**", *args], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
