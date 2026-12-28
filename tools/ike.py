"""The game's "ike" LZ, ported from the routine at 0x8001B724 (docs/re/archive.md).

A compressed file is: 9D 89 "ike" 00, 5 more header bytes with the unpacked size (u16 LE) at 0x0B,
then from 0x0D a stream of 16-bit LE flag words (read LSB first) interleaved with literal and offset bytes.
"""
import functools
import hashlib
import json
from collections import defaultdict, deque
from pathlib import Path

MAGIC = b"\x9d\x89ike"
CACHE = Path(__file__).resolve().parents[1] / "work/nested/packed"


def is_compressed(data):
    return data[:5] == MAGIC


def decompress(data):
    """Return the unpacked bytes. Raises ValueError on a stream that leaves its own bounds."""
    if not is_compressed(data):
        raise ValueError("not an ike stream")
    pos = 0x0D
    flags = data[pos] | data[pos + 1] << 8
    pos += 2
    mask = 1
    out = bytearray()

    def bit():
        nonlocal flags, mask, pos
        b = 1 if flags & mask else 0
        mask <<= 1
        if mask > 0xFFFF:
            flags = data[pos] | data[pos + 1] << 8
            pos += 2
            mask = 1
        return b

    def byte():
        nonlocal pos
        pos += 1
        return data[pos - 1]

    def copy(offset, length):
        if -offset > len(out):
            raise ValueError("back-reference before the start")
        for _ in range(length):
            out.append(out[offset])

    while True:
        if bit():
            out.append(byte())
            continue
        if not bit():  # two-byte match
            offset = byte() - 0x100
            if bit():
                offset -= 0x100
                if not bit():
                    offset -= 0x400
                if not bit():
                    offset -= 0x200
                if not bit():
                    offset -= 0x100
                copy(offset, 2)
            elif offset != -1:
                copy(offset, 2)
            elif not bit():
                return bytes(out)  # end of stream; a 1 here is a segment marker, keep going
            continue
        offset = byte() - 0x100
        high = 0 if bit() else 0x100
        if not bit():
            offset -= 0x200
            if not bit():
                high <<= 1
                if not bit():
                    high += 0x100
                offset -= 0x200
                if not bit():
                    high <<= 1
                    if not bit():
                        high += 0x100
                    offset -= 0x400
                    if not bit():
                        offset -= 0x800
                        high <<= 1
                        if not bit():
                            high += 0x100
        offset -= high
        if bit():
            length = 3
        elif bit():
            length = 4
        elif bit():
            length = 5
        elif bit():
            length = 6
        elif bit():
            length = 8 if bit() else 7
        elif bit():
            length = byte() + 0x11
        else:
            length = 0xD if bit() else 9
            if bit():
                length += 2
            if bit():
                length += 1
        copy(offset, length)


LONGEST, FARTHEST, CHAIN = 272, 8192, 256# match length, match distance, candidates looked at per byte


def length_bits(length):
    """Bits (and the extra byte) the long form spends on a match length."""
    return length - 2 if length <= 6 else 6 if length <= 8 else 9 if length <= 16 else 14


def distance_bits(distance):
    """Bits the long form spends on a distance, its byte aside."""
    depth = max(0, ((distance - 1) >> 8).bit_length() - 1)
    return (2, 3, 5, 7, 8)[depth]


def greedy(data):
    """[(length, distance)] of the longest match at each byte: fast, 5% larger than the original's packing."""
    starts = defaultdict(lambda: deque(maxlen=48))
    out, pos = [], 0
    while pos < len(data):
        limit = min(LONGEST, len(data) - pos)
        best, distance = 1, 0
        if limit >= 3:
            for prev in reversed(starts[data[pos:pos + 3]]):
                if pos - prev > FARTHEST:
                    break
                n = 3
                while n < limit and data[prev + n] == data[pos + n]:
                    n += 1
                if n > best:
                    best, distance = n, pos - prev
                    if best == limit:
                        break
        out.append((best, distance))
        for i in range(pos, pos + best):
            starts[data[i:i + 3]].append(i)
        pos += best
    return out


@functools.cache
def optimal(data):
    """parse(data), kept on disk: a picture takes many seconds."""
    path = CACHE / (hashlib.sha1(data).hexdigest() + ".json")
    if path.exists():
        return json.loads(path.read_text())
    out = parse(data)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    return out


def parse(data):
    """[(length, distance)] of the fewest bits: length 1 is a literal, 2 the two-byte forms (distance 2..2304)."""
    size = len(data)
    pairs, triples = {}, {}
    short = [0] * size   # distance of the nearest two-byte match, 0 for none
    found = []           # per position: [(longest length this distance reaches, distance)], nearest first
    for pos in range(size):
        pair = data[pos:pos + 2]
        if len(pair) == 2:
            last = pairs.get(pair)
            if last and last[-1] == pos - 1:  # distance 1 is the end marker in the short form
                if len(last) > 1:
                    short[pos] = pos - last[-2]
            elif last:
                short[pos] = pos - last[-1]
            if short[pos] > 2304:
                short[pos] = 0
            pairs[pair] = [last[-1], pos] if last else [pos]
        steps, best, limit = [], 2, min(LONGEST, size - pos)
        chain = triples.setdefault(data[pos:pos + 3], [])
        for k in range(len(chain) - 1, max(-1, len(chain) - 1 - CHAIN), -1):
            prev = chain[k]
            if pos - prev > FARTHEST or best >= limit:
                break
            if data[prev + best] != data[pos + best]:
                continue
            n = 3
            while n < limit and data[prev + n] == data[pos + n]:
                n += 1
            if n > best:
                best = n
                steps.append((n, pos - prev))
        chain.append(pos)
        found.append(steps)
    cost, pick = [0] * (size + 1), [None] * size
    for pos in range(size - 1, -1, -1):
        best, choice = cost[pos + 1] + 9, (1, 0)
        if short[pos]:
            total = cost[pos + 2] + (11 if short[pos] <= 256 else 14)
            if total < best:
                best, choice = total, (2, short[pos])
        low = 3
        for high, distance in found[pos]:
            base = 10 + distance_bits(distance)
            for length in range(low, high + 1):
                total = cost[pos + length] + base + length_bits(length)
                if total < best:
                    best, choice = total, (length, distance)
            low = high + 1
        cost[pos], pick[pos] = best, choice
    out, pos = [], 0
    while pos < size:
        out.append(pick[pos])
        pos += pick[pos][0]
    return out


def compress(data, original, room=None):
    """Encode an edited TIM. Preserve the source's opaque header bytes 8..10.

    Flags refill immediately on bit 16, even when a literal follows it.
    With `room`, a stream longer than that is parsed again for the fewest bits, so that a picture inside a record
    still fits where the original stream was (docs/re/insert.md).
    """
    if not is_compressed(original):
        raise ValueError("expected an ike header")
    packed = encode(bytes(data), original, greedy(bytes(data)))
    if room is not None and len(packed) > room:
        packed = encode(bytes(data), original, optimal(bytes(data)))
    if decompress(packed) != data:
        raise ValueError("ike round trip failed")
    return packed


def encode(data, original, tokens):
    out =bytearray(original[:13]) + bytearray(2)
    out[11:13] = (len(data) & 0xFFFF).to_bytes(2, "little")  # large pictures keep the low half alone
    flags, shift = 13, 0

    def bit(value):
        nonlocal flags, shift
        out[flags + shift//8] |= int(bool(value)) << (shift%8)
        shift += 1
        if shift == 16:
            shift, flags = 0, len(out)
            out.extend(bytes(2))

    def match(distance, length):
        bit(0)
        bit(1)
        out.append(-distance & 255)
        high = (distance - 1) >> 8
        # Buckets [0,1], [2,3], [4,7], [8,15], [16,31].
        depth = max(0, high.bit_length()-1)
        bit(not (high & (1 << max(depth-1, 0))))
        bit(depth == 0)
        if depth:
            for i in range(depth-2, -1, -1):
                bit(0)
                bit(not (high & (1 << i)))
            if depth < 4:
                bit(1)
        for n in range(3,7):
            bit(length == n)
            if length == n:
                return
        bit(length <= 8)
        if length <= 8:
            bit(length == 8)
            return
        bit(length >= 17)
        if length >= 17:
            out.append(length-17)
        else:
            for mask in (4,2,1):
                bit((length-9) & mask)

    def pair(distance):
        bit(0)
        bit(0)
        if distance <= 256:
            out.append(-distance & 255)
            bit(0)
            return
        high, low = divmod(distance - 257, 256)
        out.append(255 - low)
        bit(1)
        for mask in (4, 2, 1):
            bit(not high & mask)

    pos = 0
    for length, distance in tokens:
        if length == 1:
            bit(1)
            out.append(data[pos])
        elif length == 2:
            pair(distance)
        else:
            match(distance, length)
        pos += length
    bit(0)
    bit(0)
    out.append(255)
    bit(0)
    bit(0)
    length = len(out) - 13  # 24 bits: byte 5 is the high one (up to 0x10F13 in the originals)
    out[5] = length >> 16
    out[6:8] = (length & 0xFFFF).to_bytes(2, "little")
    return bytes(out)
