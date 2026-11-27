"""Expand the Mac build's A5 world out of the DATA resource.

DATA 0 holds the initial A5 world compressed with a byte-oriented scheme that is
specialised for the patterns this program contains, Mac Toolbox trap stubs included.
FUN_0008010a at the start of segment 1 is the runtime expander; this is the same
algorithm, transcribed from its disassembly and checked against the result
(docs/wiki/re-tech.md).

Stream layout: up to three chunks, each `offset:4` (signed, relative to A5) followed by
a control stream that ends with control 0.
"""

A5_SIZE = 0x40228
A5_NEGATIVE = 0x108


def expand(source, size=A5_SIZE, negative=A5_NEGATIVE):
    """Return the A5 world as bytes, index `negative` being A5 itself."""
    return expand_to(source, size, negative)[0]


def expand_to(source, size=A5_SIZE, negative=A5_NEGATIVE):
    """The A5 world, and how many bytes of the stream it consumed.

    The stream is followed by segment 1's own relocation list (docs/wiki/re-tech.md), so the
    consumer needs to know where the packed part ends.
    """
    out = bytearray(size + negative)
    at = 0
    for _ in range(3):
        raw = int.from_bytes(source[at:at + 4], "big")
        at += 4
        offset = raw - 0x100000000 if raw >= 0x80000000 else raw
        target = negative + offset
        while True:
            control = source[at]
            at += 1
            if control & 0x80:
                count = (control & 0x7F) + 1
                out[target:target + count] = source[at:at + count]
                target += count
                at += count
            elif control & 0x40:
                target += (control & 0x3F) + 1
            elif control & 0x20:
                count = (control & 0x1F) + 2
                out[target:target + count] = bytes([source[at]]) * count
                target += count
                at += 1
            elif control & 0x10:
                count = (control & 0x0F) + 1   # the original writes, decrements, branches on >= 0
                out[target:target + count] = b"\xff" * count
                target += count
            elif control == 0:
                break
            elif control == 1:
                target += 4
                out[target:target + 2] = b"\xff\xff"
                target += 2
                out[target:target + 2] = source[at:at + 2]
                target += 2
                at += 2
            elif control == 2:
                target += 4
                out[target] = 0xFF
                target += 1
                out[target:target + 3] = source[at:at + 3]
                target += 3
                at += 3
            elif control == 3:
                out[target:target + 2] = b"\xa9\xf0"  # _LoadSeg, the slot stub
                target += 4
                out[target:target + 2] = source[at:at + 2]
                target += 3
                at += 2
                out[target] = source[at]
                target += 1
                at += 1
            elif control == 4:
                out[target:target + 2] = b"\xa9\xf0"
                target += 3
                out[target:target + 3] = source[at:at + 3]
                target += 4
                at += 3
                out[target] = source[at]
                target += 1
                at += 1
            else:
                raise ValueError(f"unknown control byte {control:#04x} at {at - 1:#x}")
    return out, at
