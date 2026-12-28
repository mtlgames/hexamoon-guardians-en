"""English that needs no translator: work/tl/prefill.tsv for `batches.py fix`.

    python -X utf8 tools/prefill.py

Lines of dots and marks only, overlay labels in full-width Latin (ＴＡＬＫ０１０１０), and the lines ruled once in
glossary.md §Fixed lines, at every place the exact Japanese stands.
"""
import json
import re
import unicodedata

import extract

FIXED = {
    "まだ無い。ＢＹ頁": "Not made yet. - Page",
    "遠き地……": "From a distant land...",
    "遙けき彼方より来たりし龍の心臓よ！": "From beyond the far horizon, O heart of the dragon!",
    "今こそ帰り来て、": "Return to us now,",
    "その姿と力を我が前に顕し示せ！": "and show me your form and your power!",
    "ヘキサムーンのプリンセスが命ずる！": "A princess of Hexamoon commands you!",
    "うなれ龍の右腕！吹きすさべ鉄鋼烈風！": "Roar, right arm of the dragon! Rage, Steel Gale!",
    "光れ龍の白刃……舞い踊れ鉄鋼剣士……": "Shine, white blade of the dragon...{br}Dance, Steel Swordsman...",
    "響け龍の咆哮！駆け巡れ鉄鋼獣王！": "Resound, howl of the dragon!{br}Run wild, Steel Beast King!",
    "轟け龍の駒爪！打ち鳴らせ鉄鋼羅漢！": "Thunder, claws of the dragon!{br}Strike, Steel Arhat!",
    "滾れ龍の逆鱗……天を摩せ鉄鋼聖殿！": "Seethe, wrath of the dragon...{br}Pierce the heavens, Steel Sanctuary!",
    "お目覚め？": "Sleep well?",
}


def plain(jp):
    """English for a line without kana or kanji, codes kept; None for anything else."""
    text = re.sub(r"\{\w+\}", "", jp)
    if re.search(r"[ぁ-ヶ一-鿿]", text):
        return None
    out = re.sub(r"…+", "...", jp)
    out = unicodedata.normalize("NFKC", out.replace("～", "~").replace("　", " "))
    return out if out.isascii() else None


def main():
    rows = []
    for path in sorted(extract.SCRIPT.glob("*.json")):
        for r in json.loads(path.read_text(encoding="utf-8")):
            if r["status"] != "data" and not r["en"]:
                en = FIXED.get(r["jp"]) or plain(r["jp"])
                if en:  # the save clock's separator is a lone space
                    rows.append(f"{r['id']}\t{en}\n")
    out = extract.ROOT / "work/tl/prefill.tsv"
    out.write_text("".join(rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} lines to {out.relative_to(extract.ROOT)}")


if __name__ == "__main__":
    main()
