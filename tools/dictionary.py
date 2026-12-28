"""The English build's text dictionary: byte pair DF,n stands for entry n (1..255), expanded by tools/latin.asm before
the game parses a string. English is about 20% longer in bytes than the Japanese it replaces, and the pools don't grow.

Entries hold glyph bytes only (no command bytes), so a command's digits are never packed and the expansion never nests.
"""
from collections import Counter, defaultdict
import re
import struct

CODE = 0xDF
COUNT = 255
DATA_BYTES = 0x600          # tools/latin.asm: entries at 0x80011F80, up to the scratch at 0x80012580
LONGEST = 16
GLYPHS = re.compile(rb"[\x80-\xde\xe0-\xe4]{3,}")


def substrings(piece):
    for a in range(len(piece) - 2):
        for b in range(a + 3, min(a + LONGEST, len(piece)) + 1):
            yield piece[a:b]


def pick(texts):
    """Greedy: each round takes the substring of the glyph runs that saves the most bytes. texts: packed strings."""
    pieces = Counter()
    for text in texts:
        pieces.update(m[0] for m in GLYPHS.finditer(text))
    counts, where = Counter(), defaultdict(set)
    for piece, n in pieces.items():
        for s in substrings(piece):
            counts[s] += n
            where[s].add(piece)

    def gain(s):
        return counts[s] * (len(s) - 2)

    # candidates by gain, refreshed lazily: counts only fall
    ranked = sorted((s for s in counts if counts[s] > 3), key=lambda s: (-gain(s), s))[:60000]
    entries, room = [], DATA_BYTES
    while len(entries) < COUNT:
        best, value = None, 0
        for s in ranked:
            if len(s) > room:
                continue
            if (g := gain(s)) > value:
                best, value = s, g
        if best is None:
            break
        entries.append(best)
        room -= len(best)
        for piece in list(where[best]):
            n = pieces.get(piece, 0)
            if not n or best not in piece:
                continue
            del pieces[piece]
            for s in substrings(piece):
                counts[s] -= n
            for part in piece.split(best):
                if len(part) >= 3:
                    pieces[part] += n
                    for s in substrings(part):
                        counts[s] += n
                        where[s].add(part)
        ranked = [s for s in ranked if counts[s] > 3]
    return entries


def pack(text, entries):
    """The shortest encoding of text with these entries (dynamic programme over positions)."""
    codes = {e: bytes([CODE, n]) for n, e in enumerate(entries, 1)}

    def run(m):
        piece = m[0]
        best = [b""] * (len(piece) + 1)
        for a in reversed(range(len(piece))):
            best[a] = piece[a:a + 1] + best[a + 1]
            for b in range(a + 3, min(a + LONGEST, len(piece)) + 1):
                if (code := codes.get(piece[a:b])) and len(code) + len(best[b]) < len(best[a]):
                    best[a] = code + best[b]
        return best[0]

    return GLYPHS.sub(run, text)


def expand(packed, entries):
    """What the console's expansion does."""
    out, i = bytearray(), 0
    while i < len(packed):
        if packed[i] == CODE:
            out += entries[packed[i + 1] - 1]
            i += 2
        else:
            out.append(packed[i])
            i += 1
    return bytes(out)


def blobs(entries):
    """(offset table of 256 u16, entry bytes) as the console reads them."""
    ends = [0]
    for e in entries:
        ends.append(ends[-1] + len(e))
    ends += [ends[-1]] * (COUNT + 1 - len(ends))
    data = b"".join(entries)
    assert len(data) <= DATA_BYTES
    return struct.pack("<256H", *ends), data.ljust(DATA_BYTES, b"\0")
