"""Build the English marker banks in work/marker without editing either unpacked tree."""
from collections import defaultdict
from functools import lru_cache
import json
import re
import struct
import subprocess
import xml.etree.ElementTree as ET

import extract
import hexa_archive as archive
import latin

ROOT = extract.ROOT
OUT = ROOT / "work/marker"
LIMITS = {"dialogue": 288, "battle": 288, "recap": 288, "options": 180, "disc": 192,
          "card": 276, "diagnostic": 276, "choice": 264, "debug": 264,
          "slot": 96, "answer": 68, "card-title": 168, "clock": 6}
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def short(i):
    assert 0 <= i < 36**3
    return "".join(ALPHABET[i // scale % 36] for scale in (1296, 36, 1))


def offset(row):
    return int(row["id"].split("_")[-1], 16)


def group(r):
    box, p = r["box"], offset(r)
    if box == "card":
        if r["jp"].startswith("ＥＲＲＯＲ"):
            return "diagnostic"
        if 0x63B84 <= p <= 0x63BB4:
            return "clock"
        if p in (0x63B74, 0x63B7C):
            return "answer"
        if p <= 0xF84 or p >= 0x63BB8:
            return "slot"
    if r["jp"].startswith(("ｔｔＢｅｔ", "ｔｔＺｏｅｎ", "ｍｋＭＪ")):
        return "diagnostic"
    return box


@lru_cache(None)
def suffix(px):
    """One dictionary reference, then enough punctuation to end exactly on the budget."""
    for n in reversed(range(1, len(latin.PHRASE)+1)):
        rem = px-latin.width(latin.PHRASE[:n])
        if 0 <= rem <= 10:
            for end in ("", "!", "I", "t", "o", "X", "N", "W", "X!", "XI"):
                if latin.width(end) == rem:
                    return latin.PHRASE[:n]+end, bytes([0xdf, n])+latin.encode(end)
    raise ValueError(px)


def marker(r, number):
    g, p = group(r), offset(r)
    tag = "["+short(number)+"]"
    if g == "clock":  # individual strcat operands in the on-card time
        c = {0x63BB0:":", 0x63BB4:" "}.get(p, str((p-0x63B84)//4))
        return c, latin.encode(c)
    if g == "card-title":
        title = "("+short(number)+") HEXAMOON"
        return title, "".join(chr(ord(c)+0xfee0) if c!=" " else "　" for c in title).encode("cp932")
    if g == "answer" or (g == "slot" and r["max"] < 5):
        tag = "["+short(number)[1:]+"]"
        return tag, latin.encode(tag)
    compact = ((g == "slot" and p != 0xF78) or
               (g == "debug" and r["id"] != "1489_3_00030"))
    if compact or r["fixed"] or p>=0x63000:
        if r["fixed"] and r["max"] < 5:
            tag = short(number)
        return tag, latin.encode(tag)
    prefix = "".join(re.findall(r"\{([NT]\d+)\}", r["jp"])).encode()
    count = 1 + r["jp"].count("{br}")
    line, packed = suffix(LIMITS[g]-latin.width(tag))
    return "\n".join([tag+line]*count), prefix + b"@".join([latin.encode(tag)+packed]*count)


def high(addr, op):
    return (addr+(0x8000 if op == 9 else 0)) >> 16


def relocate(data, base, row, dest):
    """Only move within the same signed LUI range. Never touch shared high halves."""
    old, new = base+offset(row), base+dest
    for site in row["ptr"]:
        if "+" not in site:
            p = int(site, 16)
            assert struct.unpack_from("<I", data, p)[0] == old
            struct.pack_into("<I", data, p, new)
        else:
            hi, lo = (int(x, 16) for x in site.split("+"))
            op = data[lo+3] >> 2
            assert op in (9, 13) and high(old, op) == high(new, op)
            assert struct.unpack_from("<H", data, hi)[0] == high(old, op)
            assert struct.unpack_from("<H", data, lo)[0] == old & 0xffff
            struct.pack_into("<H", data, lo, new & 0xffff)


def insert(raw, base, entries):
    data = bytearray(raw)
    free = defaultdict(list)
    moved = []
    for r, s in entries:
        p = offset(r)
        size = r["max"]+1
        data[p:p+size] = bytes(size)
        if len(s) >= size:
            if r["fixed"]:
                raise ValueError(r["id"]+" exceeds fixed field")
            moved.append((r,s))
            used = 0
        else:
            data[p:p+len(s)] = s
            used = len(s)+1
            r["at"] = p
        if not r["fixed"] and p+used < p+size:
            free[high(base+p,9)].append((size-used, p+used))
    for r,s in sorted(moved, key=lambda pair:-len(pair[1])):
        holes = free[high(base+offset(r),9)]
        fits = [(size,p) for size,p in holes if size > len(s)]
        if not fits:
            raise ValueError(f"{r['id']}: no room for {len(s)+1} bytes")
        size,p = min(fits)
        holes.remove((size,p))
        holes.append((size-len(s)-1,p+len(s)+1))
        relocate(data,base,r,p)
        data[p:p+len(s)] = s
        r["at"] = p
    for r,s in entries:
        assert data[r["at"]:r["at"]+len(s)+1] == s+b"\0",r["id"]
    assert len(data)==len(raw)
    return data


def program(data, out_dir=OUT, **files):
    """The patched program. files: the .bin inputs of tools/latin.asm beyond widths; none builds the marker."""
    marking = not files
    files = files or {"phrase": latin.encode(latin.PHRASE)}
    (out_dir/"program.bin").write_bytes(data)
    # armips opens every .incbin file, also those in the branch it skips
    for name, blob in {"widths": latin.widths(), "phrase": b"", "ends": b"", "words": b"", **files}.items():
        (out_dir/(name+".bin")).write_bytes(blob)
    subprocess.run([ROOT/"tools/armips/armips.exe", ROOT/"tools/latin.asm", "-erroronwarning",
                    "-equ", "MARKER", str(int(marking))], cwd=out_dir, check=True)
    out = (out_dir/"program.bin").read_bytes()
    assert len(out)==len(data)
    return out


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    exe = (archive.BIN.parent/"SLPS_026.41").read_bytes()
    arc = bytearray(archive.BIN.read_bytes())
    index = archive.records(arc)
    text = ["#id\tgroup\tjp\ten"]
    addresses = ["tag\tid\taddress\tbytes"]
    changed = 0
    for path in sorted(extract.SCRIPT.glob("*.json")):
        main = path.stem == "exe"
        if not main:
            rec = index[int(path.stem.split("_")[0])]
            assert str(rec[0]) == path.stem.split("_")[1]
        raw = exe if main else archive.raw(arc,rec)
        base = extract.EXE if main else extract.OVERLAY
        entries = []
        for r in json.loads(path.read_text(encoding="utf8")):
            if r["status"]=="data":
                continue
            display, s = marker(r,len(text))
            assert b"\0" not in s
            r["display"] = display
            entries.append((r,s))
            jp = re.sub(r"\{\w+\}", "", r["jp"].replace("{br}",r"\n"))
            text.append("\t".join([r["id"],group(r),jp,display.replace("\n",r"\n")]))
        data = insert(raw,base,entries)
        for r,s in entries:
            changed += int(r["at"] != offset(r))
            addresses.append(f"{r['display'][:5]}\t{r['id']}\t{base+r['at']:08X}\t{len(s)}")
        if main:
            patched = program(data)
        else:
            arc[rec[1]*2048:rec[1]*2048+len(data)] = data
            (OUT/(path.stem+".bin")).write_bytes(data)
    start = index[89][1]*2048
    arc[start:start+index[89][2]] = latin.patch_font(archive.raw(arc,index[89]))
    assert archive.records(arc) == index
    (OUT/"HEXAMOON.BIN").write_bytes(arc)
    for disc in (1,2):
        (OUT/f"SLPS_026.4{disc}").write_bytes(patched)
    (OUT/"text.tsv").write_text("\n".join(text)+"\n", encoding="utf8")
    (OUT/"addresses.tsv").write_text("\n".join(addresses)+"\n", encoding="utf8")
    print(f"{len(entries)} EXE markers, {len(text)-1} total, {changed} relocated")


def layout(disc, folder="marker", extra=()):
    """work/discN/<folder>.xml: the pristine layout with the program, the archive and extra files taken from
    work/<folder>. extra: (path inside the disc, file under work/<folder>)."""
    path = ROOT/f"work/disc{disc}/layout.xml"
    tree = ET.parse(path)
    for name in (f"SLPS_026.4{disc}", "HEXAMOON.BIN"):
        tree.find(f".//file[@name='{name}']").set("source",f"../{folder}/"+name)
    for inside, source in extra:
        *dirs, name = inside.split("/")
        node = tree.find("./track/directory_tree")
        for d in dirs:
            node = node.find(f"./dir[@name='{d}']")
        node.find(f"./file[@name='{name}']").set("source",f"../{folder}/{source}")
    tree.write(path.with_name(folder+".xml"),encoding="utf8")


if __name__ == "__main__":
    prepare()
