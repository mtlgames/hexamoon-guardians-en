"""Phase 5. Rebuild, verify both raw discs, smoke, measure, lint and run boxes.py."""
from collections import Counter
from functools import lru_cache
import json
import re
import subprocess
import sys
import unicodedata

from PIL import Image

import hexa_archive
import ike
import latin
import marker
import marker_tour
from marker import OUT, ROOT


def table(path):
    return [s.split("\t") for s in path.read_text(encoding="utf8").splitlines() if not s.startswith("#")]


@lru_cache(None)
def bank(name):
    if name=="exe":
        return (OUT/"program.bin").read_bytes(), marker.extract.EXE
    return (OUT/(name+".bin")).read_bytes(), marker.extract.OVERLAY


def read_marker(key, address, size):
    data,base = bank(key.rsplit("_",1)[0])
    p = int(address,16)-base
    end = data.index(0,p)
    assert end-p == int(size)
    if key=="exe_00E8C":
        return unicodedata.normalize("NFKC",data[p:end].decode("cp932"))
    out = []
    while p<end:
        b = data[p]
        p+=1
        if b==0xdf:
            assert 0<data[p]<=len(latin.PHRASE)
            out.append(latin.PHRASE[:data[p]])
            p+=1
        elif b in (78,84):
            p+=2 if b==78 else 1
        elif b==64:
            out.append(r"\n")
        else:
            assert 128<=b<=222,key
            out.append(chr(b-96))
    assert p==end
    return "".join(out)


def lint():
    text = table(OUT/"text.tsv")
    boxes = table(ROOT/"docs/boxes.tsv")
    limits = {group:int(w) for group,wrap,w,shot,note in boxes if wrap=="px"}
    assert limits == marker.LIMITS
    source = {r["id"]:r for p in (ROOT/"script").glob("*.json")
              for r in json.loads(p.read_text(encoding="utf8")) if r["status"]!="data"}
    assert len(text)==len(source)==17947
    assert set(source)=={row[0] for row in text}
    assert set(limits)=={row[1] for row in text}
    addresses = table(OUT/"addresses.tsv")[1:]
    assert len({r[0] for r in addresses})==len(text)
    original = Counter()
    for (key,group,jp,en),(tag,identity,addr,size) in zip(text,addresses,strict=True):
        assert identity==key and en.startswith(tag) and read_marker(key,addr,size)==en,key
        row = source[key]
        assert marker.group(row)==group and en
        if group=="card-title":
            assert len(en)*12 == limits[group]
            continue
        for line in en.split(r"\n"):
            assert latin.width(line)<=limits[group], key
        assert en.count(r"\n")<=row["jp"].count("{br}")
        assert len(en)<256
        # JP uses 12px cells. The card text self-wraps. Some test and fatal
        # messages use more than one line. The normal engine has 25 cells.
        cells = {"dialogue":25,"battle":25,"recap":25,"choice":25,"card":23,
                 "clock":1,"debug":22,"diagnostic":23,"disc":16,
                 "options":15,"answer":6,"slot":23}
        if any(len(s)>cells[group] for s in jp.split(r"\n")):
            original[group]+=1
    assert original=={"card":5,"diagnostic":2,"debug":7},original
    print(f"{len(text)} markers, {len(limits)} pixel limits, original self-wrap cases {dict(original)}")
    return text


def check_ink(im, line, coords, color):
    """Every ink pixel must be in the captured frame at its predicted advance."""
    x,y = coords[0]
    for c,pt in zip(line,coords,strict=True):
        if pt!=(x,y):
            return False
        for col,bits in enumerate(latin.GLYPHS[c]):
            for row in range(9):
                if bits & (1<<row) and im.getpixel((x+col,y+row+2))!=color:
                    return False
        x+=latin.width(c)
    return True


def verify_tour(text):
    white = (255,255,255)
    needles = {g:set() for g in marker.LIMITS}
    for key,g,jp,en in text:
        needles[g].update(en.split(r"\n"))
    for name in marker_tour.TOUR:
        log = (ROOT/"work/qa/marker"/name/"log.txt").read_bytes().decode("utf8","replace")
        glyphs = [(int(c,16),int(x),int(y)) for c,x,y in re.findall(r"GLYPH \d+ (\w+) (\d+) (\d+)",log)]
        assert glyphs,name
        with Image.open(marker_tour.SHOTS/(name+".png")) as im:
            assert im.size==(320,240)
            if name=="slots":
                title = bytes().join(c.to_bytes(2,"big") for c,x,y in glyphs[:14])
                assert title==(OUT/"program.bin").read_bytes()[0xE8C:0xEA8]
                assert [x for c,x,y in glyphs[:14]]==list(range(22,190,12))
                glyphs=glyphs[14:]
            assert all(128<=c<=222 for c,x,y in glyphs),name
            string = "".join(chr(c-96) for c,x,y in glyphs)
            coords = [(x,y) for c,x,y in glyphs]
            if name=="ascii":
                assert string==" "+"".join(map(chr,range(32,127)))
                for start,end in ((0,33),(33,65),(65,96)):
                    assert check_ink(im,string[start:end],coords[start:end],white)
                continue
            if name=="slots":
                assert string.startswith("00:01 ") and check_ink(im,string[:6],coords[:6],white)
            group = {"error":"diagnostic","slots":"slot"}.get(name,name)
            color = {"error":(255,0,0),"choice":(255,255,0)}.get(name,white)
            # Check the last page, including the wait-icon row, against actual
            # IDs from this build. Earlier pages may have scrolled off.
            hits = set()
            for m in re.finditer(r"\[[0-9A-Z]{2,3}\][^\[]*",string):
                line = m.group()
                if line not in needles[group]:
                    continue
                if group!="answer" and latin.width(line)!=marker.LIMITS[group]:
                    continue
                if check_ink(im,line,coords[m.start():m.end()],color):
                    hits.add(coords[m.start()][1])
            assert hits, f"no measured {group} marker in {name}"
            if name in ("dialogue","battle","choice"):
                assert hits=={189,203,217},(name,hits)
            print(f"{name} confirmed rows {sorted(hits)}")


def main():
    subprocess.run([sys.executable,"-X","utf8","build.py","--marker"],cwd=ROOT,check=True)
    text = lint()
    archive = hexa_archive.BIN.read_bytes()
    index = hexa_archive.records(archive)
    for i in (1,5,10):
        data = hexa_archive.raw(archive,index[i])
        raw = ike.decompress(data)
        assert ike.decompress(ike.compress(raw,data))==raw
    marker_tour.smoke()
    marker_tour.tour("--fresh" in sys.argv)
    verify_tour(text)
    subprocess.run([sys.executable,"-X","utf8",marker_tour.SCRIPTS/"boxes.py",OUT/"text.tsv",
                    "docs/boxes.tsv"],cwd=ROOT,check=True)


if __name__=="__main__":
    main()
