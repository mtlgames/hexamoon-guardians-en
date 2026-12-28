"""The game's "ike" LZ, ported from the routine at 0x8001B724 (docs/re/archive.md).

A compressed file is: 9D 89 "ike" 00, 5 more header bytes with the unpacked size (u16 LE) at 0x0B,
then from 0x0D a stream of 16-bit LE flag words (read LSB first) interleaved with literal and offset bytes.
"""

MAGIC = b"\x9d\x89ike"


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


def compress(data, original):
    """Encode an edited TIM. Preserve the source's opaque header bytes 8..10.

    Flags refill immediately on bit 16, even when a literal follows it.
    Use the long form for all matches so distance one is unambiguous.
    """
    from collections import defaultdict, deque

    if not is_compressed(original):
        raise ValueError("expected an ike header")
    out = bytearray(original[:13]) + bytearray(2)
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

    starts = defaultdict(lambda: deque(maxlen=48))
    pos = 0
    while pos < len(data):
        limit = min(272, len(data)-pos)
        best = 1
        if limit >= 3:
            for prev in reversed(starts[data[pos:pos+3]]):
                if pos-prev > 8192:
                    break
                n = 3
                while n < limit and data[prev+n] == data[pos+n]:
                    n += 1
                if n > best:
                    best, dist = n, pos-prev
                    if best == limit:
                        break
        if best == 1:
            bit(1)
            out.append(data[pos])
        else:
            match(dist, best)
        for i in range(pos,pos+best):
            starts[data[i:i+3]].append(i)
        pos += best
    bit(0)
    bit(0)
    out.append(255)
    bit(0)
    bit(0)
    length = len(out) - 13  # 24 bits: byte 5 is the high one (up to 0x10F13 in the originals)
    out[5] = length >> 16
    out[6:8] = (length & 0xFFFF).to_bytes(2, "little")
    if decompress(out) != data:
        raise ValueError("ike round trip failed")
    return bytes(out)
