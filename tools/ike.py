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
