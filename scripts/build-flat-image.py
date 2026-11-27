#!/usr/bin/env python3
"""Build one flat 68k image from the segmented Mac build, for a static analyser.

The original code segments are position independent in two senses (docs/wiki/re-tech.md):
references to globals are absolute longs inside the 256 KB A5 world, and references
inside a segment are PC relative. So each segment can be placed at any base, and the
DATA resource, which is the initial A5 world, goes at address zero where those
absolute longs already point.

Usage: python scripts/build-flat-image.py [--rsrc PATH] [--to DIR] [--packed]
Writes civ2-68k.bin (the raw image), civ2-68k.sym (label and address per line),
civ2-68k.elf (the same image with the labels as symbols, for importers that read ELF),
civ2-68k-a5relocs (the words that take the load base) and civ2-68k-jumps (the jump-table
slots with the function each one calls).

With --packed the segments follow the world and each other at 16-byte steps instead of at
0x80000 and 64 KB steps, which left 1.66 MB of the 2.38 MB image as zeros in the Amiga's memory
(docs/wiki/portability.md); every table is then in the packed offsets, and civ2-68k-segments
maps each segment's reference offset (the unpacked layout's, which the docs and the harness's
constants name) to its packed one.
"""

import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import importlib.util

_spec = importlib.util.spec_from_file_location("macrsrc", ROOT / "scripts" / "mac-rsrc.py")
macrsrc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(macrsrc)

_spec = importlib.util.spec_from_file_location("macpack", ROOT / "scripts" / "mac-pack.py")
macpack = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(macpack)

import capstone
from capstone.m68k import M68K_AM_ABSOLUTE_DATA_LONG as ABSOLUTE_LONG
from capstone.m68k import M68K_AM_ABSOLUTE_DATA_SHORT as ABSOLUTE_SHORT

DEFAULT_RSRC = ROOT / "tmp" / "cd" / "Civilization II for 68K" / "Civilization II.rsrc"
A5_WORLD = 0x80000       # the highest A5-relative operand in the code is 0x4021e
# The Mac's low-memory globals have to live where the 16-bit absolute form can reach: the
# window is 0x1000 bytes and its base is chosen at run time, below 0x8000 - 0x1000.
WINDOW_LIMIT = 0x1000
ALIGN = 0x10000
BELOW_A5 = 0x108         # the expanded world starts this far below A5 (mac-pack.A5_NEGATIVE)
HEADER = 12              # per segment: slot offset, slot count, slot offset, reloc offset


def signed8(x):
    return x - 0x100 if x > 0x7F else x


def signed16(x):
    x &= 0xFFFF
    return x - 0x10000 if x > 0x7FFF else x


def signed32(x):
    return x - 0x100000000 if x > 0x7FFFFFFF else x


def relocation_chunk(body, at, count):
    """Offsets accumulated from `count` signed deltas, as the app's own loader reads them.

    One byte is `2*(b&0x7f)` signed, two bytes are `2*word` over 15 bits, and four bytes set
    the running offset outright. Every delta is doubled, so every site is word aligned.
    """
    offset, out = 0, []
    for _ in range(count):
        control = body[at]
        at += 1
        if control & 0x80:
            offset += signed8((control << 1) & 0xFF)
        elif control & 0x40:
            offset += signed16(((control << 8) | body[at]) << 2) >> 1
            at += 1
        else:
            offset = signed32(struct.unpack(">I", body[at - 1:at + 3])[0] << 2) >> 1
            at += 3
        out.append(offset)
    return out, at


def relocations(body, trailer):
    """The three chunks of a CODE resource's trailer: A5 references, then the other two."""
    at, out = trailer, []
    for _ in range(3):
        count = struct.unpack(">I", body[at:at + 4])[0]
        at += 4
        offsets, at = relocation_chunk(body, at, count)
        out.append(offsets)
    return out, at


def switch_tables(code):
    """The byte ranges of the C compiler's switch tables: `move.w (d8,pc,dn.w*2),dn` and then
    `jmp (d8,pc,dn.w)`, with the table of word offsets at the base the first one names. The
    table runs up to its nearest target, which is where the cases' code begins. A linear sweep
    reads these words as instructions, and two of them in the switch at 0xbed1c (`$0378`,
    `bchg d1,$e8a.w` and `bchg d1,$352.w` as code) had been rewritten as low-memory operands, so
    the case they choose jumped into the heap two months into the WWII scenario."""
    tables = []
    for at in range(0, len(code) - 6, 2):
        word, extension, after = struct.unpack_from(">HHH", code, at)
        if word & 0xF1FF != 0x303B or extension & 0x8F00 != 0x0200 or after != 0x4EFB:
            continue
        base = at + 2 + struct.unpack(">b", bytes([extension & 0xFF]))[0]
        end, index = len(code), 0
        while base + 2 * index + 2 <= min(end, len(code)):
            target = base + struct.unpack_from(">h", code, base + 2 * index)[0]
            if target > base:
                end = min(end, target)
            index += 1
        tables.append((base, base + 2 * index))
    return tables


def low_memory_sites(code, start, limit):
    """The 16-bit absolute operands that address the Mac's low-memory globals, as a rewrite.

    Only the 16-bit absolute form reaches them (`movea.l $904.w,a5` reads CurrentA5); a 32-bit
    absolute operand below the world's end is a world reference instead, which is what the
    relocation streams say. `pea.l $addr.w` is never in the list: it is how this compiler pushes
    a long constant below 0x8000 (`new(0x1fe)` is `pea $1fe.w`), and all 126 of them push values
    such as `$3e7` or `$ff` that cannot be a global's address. Rewriting one hands the callee
    the window's address plus the constant.

    On this machine those addresses are not ours to hand out (nothing below 0x8000 is free, see
    PLAN), so each operand is rewritten into `d16(a4)` instead: A4 holds a window of our own and
    the displacement is the Mac address, unchanged, so only the opcode's effective-address field
    moves and the instruction keeps its length. A rewrite is kept only when the patched word
    decodes back to the same single operand as `d16(a4)` - which is what keeps a word the linear
    sweep read as data out of the list.
    """
    machine = capstone.Cs(capstone.CS_ARCH_M68K,
                          capstone.CS_MODE_BIG_ENDIAN | capstone.CS_MODE_M68K_040)
    machine.detail = True
    rewrites, ambiguous, at = [], 0, 0
    while at + 2 <= len(code):
        decoded = False
        for ins in machine.disasm(code[at:], at):
            decoded = True
            for operand in ([] if ins.mnemonic.startswith("pea") else ins.operands):
                value = operand.imm & 0xFFFFFFFF
                if operand.address_mode != ABSOLUTE_SHORT or not 0x80 <= value < limit:
                    continue
                found, rest = [], 0
                while True:
                    try:
                        found.append(rest + ins.bytes.index(struct.pack(">H", value), rest))
                        rest = found[-1] + 1
                    except ValueError:
                        break
                if len(found) != 1:
                    ambiguous += 1
                    continue
                word = struct.unpack(">H", ins.bytes[:2])[0]
                # (d16,a4) is 0x2C in the low effective-address field and 0x25 in the high,
                # which holds registers and modes the other way round.
                for patched in ((word & 0xFFC0) | 0x2C, (word & 0xF03F) | (0x25 << 6)):
                    trial = struct.pack(">H", patched) + ins.bytes[2:]
                    made = list(machine.disasm(trial, 0))
                    if len(made) != 1 or made[0].size != ins.size:
                        continue
                    operands = made[0].operands
                    if len(operands) != len(ins.operands):
                        continue
                    wanted = [o for o in operands
                              if o.type == capstone.m68k.M68K_OP_MEM
                              and o.mem.base_reg == capstone.m68k.M68K_REG_A4
                              and o.mem.disp == value]
                    if len(wanted) == 1 and not any(
                            o.address_mode == ABSOLUTE_SHORT for o in operands):
                        rewrites.append((start + ins.address, patched, ins.size))
                        break
            at = ins.address + ins.size
            if at >= len(code):
                break
        if not decoded:
            at += 2
    tables = switch_tables(code)
    kept = [site for site in rewrites
            if not any(low <= site[0] - start < high for low, high in tables)]
    return kept, ambiguous + len(rewrites) - len(kept)


def write_elf(path, image, symbols):
    """A minimal ELF32 big-endian around the image, so an importer gets the labels."""
    strings = bytearray(b"\0")
    name_offsets = []
    for name, _ in symbols:
        name_offsets.append(len(strings))
        strings += name.encode() + b"\0"

    shstr = bytearray(b"\0\0")
    shstr_offsets = []
    for name in (".text", ".symtab", ".strtab", ".shstrtab"):
        shstr_offsets.append(len(shstr))
        shstr += name.encode() + b"\0"

    symtab = bytearray(16)
    for index, (_, value) in enumerate(symbols, 1):
        # NOTYPE, not FUNC: a FUNC symbol makes the importer invent an empty function at
        # the segment base and hide the one analysis would find there.
        symtab += struct.pack(">IIIBBH", name_offsets[index - 1], value, 0, 0x10, 0, 1)

    entry = symbols[0][1]
    text_offset = 52 + 32
    symtab_offset = text_offset + len(image)
    strtab_offset = symtab_offset + len(symtab)
    shstr_offset = strtab_offset + len(strings)
    section_offset = (shstr_offset + len(shstr) + 3) // 4 * 4

    def section(name, kind, offset, size, link=0, info=0, entsize=0):
        return struct.pack(">IIIIIIIIII", name, kind, 0, 0, offset, size, link, info, 4, entsize)

    sections = section(0, 0, 0, 0)
    sections += section(shstr_offsets[0], 1, text_offset, len(image))            # PROGBITS
    sections += section(shstr_offsets[1], 2, symtab_offset, len(symtab), 3, len(symbols) + 1, 16)
    sections += section(shstr_offsets[2], 3, strtab_offset, len(strings))        # STRTAB
    sections += section(shstr_offsets[3], 3, shstr_offset, len(shstr))

    header = struct.pack(
        ">16sHHIIIIIHHHHHH",
        b"\x7fELF\x01\x02\x01" + b"\0" * 9,
        2, 4, 1, entry, 52, section_offset, 0,
        52, 32, 1, 40, 5, 4)
    program = struct.pack(">IIIIIIII", 1, text_offset, 0, 0, len(image), len(image), 4, 4)
    path.write_bytes(header + program + image + symtab + strings + shstr +
                     b"\0" * (section_offset - shstr_offset - len(shstr)) + sections)
    print(f"{path.name}: ELF32 big-endian, {len(symbols)} symbols")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rsrc", default=str(DEFAULT_RSRC))
    parser.add_argument("--to", default=str(ROOT / "tmp" / "flat"))
    parser.add_argument("--packed", action="store_true")
    args = parser.parse_args()
    align = 16 if args.packed else ALIGN

    resources = macrsrc.read(args.rsrc)
    code = {r.number: r.data for r in resources if r.kind == "CODE"}
    data = {r.number: r.data for r in resources if r.kind == "DATA"}

    image = bytearray()
    symbols = [("a5_world", 0)]
    slots = []
    a5relocs = set()
    coderelocs = []      # world words that hold a code offset: the code base is added instead
    lowmem = []
    seg1relocs = []
    main_refs = []       # code words that take the main segment's resource start
    self_refs = []       # code words that take their own segment's resource start
    lowmem_ambiguous = 0
    # DATA 0 is the A5 world compressed; expand it the way the entry code does, and drop
    # the few bytes below A5 that the image cannot address.
    packed = data[0][4:]
    expanded, packed_length = macpack.expand_to(packed)
    world = expanded[macpack.A5_NEGATIVE:]
    world_end = len(world)
    image.extend(world)
    if not args.packed:
        image.extend(b"\0" * (A5_WORLD - len(image)))

    address = (world_end + align - 1) // align * align if args.packed else A5_WORLD
    reference = A5_WORLD		# where the unpacked layout puts each segment
    segments = []			# (reference offset, packed offset, length)
    code_ranges = []
    for number in sorted(code):
        body = code[number]
        if number == 0:
            continue  # 24-byte jump stub, not a code segment
        address = (address + align - 1) // align * align
        reference = (reference + ALIGN - 1) // ALIGN * ALIGN
        slot_offset, count, _, reloc_offset = struct.unpack(">HHII", body[:HEADER])
        if HEADER <= reloc_offset <= len(body) and count < 4096 and slot_offset < 0x20000:
            placed = bytes(body[HEADER:reloc_offset])
            note = f"{count} slots from {slot_offset:#06x}, {len(placed)} bytes of code"
            chunks, end = relocations(body, reloc_offset)
            if end > len(body):
                raise SystemExit(f"CODE {number}: the relocation stream runs past the resource")
            # Chunk 1 is the A5 references, as operand addresses from the resource start. The
            # table is block-relative: the harness patches at block + offset, and the image
            # starts BELOW_A5 bytes into the block.
            a5relocs.update(address + offset - HEADER for offset in chunks[0])
            # Chunks 2 and 3 take other bases (`FUN_00080282`, called by the _LoadSeg hook with
            # the resource start in a1): chunk 2 the main segment's resource start, kept at
            # A5-0xfa, and chunk 3 this segment's own resource start.
            resource_start = address - HEADER
            main_refs.extend(resource_start + offset for offset in chunks[1])
            self_refs.extend((resource_start + offset, resource_start) for offset in chunks[2])
            note += f", {len(chunks[0])} A5 references, {len(chunks[1])} main-segment, {len(chunks[2])} self"
        else:
            # CODE 1 is the segment the System starts: a 4-byte header, then code with no trailer.
            placed = bytes(body[4:])
            note = "main segment, no trailer"
            slot_offset, count = 0, 0
            # Segment 1 carries no trailer: its own list sits after the packed world in DATA 0,
            # and the entry applies it with this segment's resource start as the base.
            _world_pass, tail = relocations(packed, packed_length)
            chunks, tail = relocations(packed, tail)
            if tail > len(packed):
                raise SystemExit("the DATA 0 tail runs past the resource")
            # Segment 1's resource header is 4 bytes, not HEADER: its offsets count from there.
            # The start-up applies this list itself (`jsr $80282(pc)` with `A5-0xfa` as the
            # base), so the harness must not: adding the base twice turned `jsr $2310.l`'s
            # operand into garbage and halted the CPU at that call.
            sites = [address + offset - 4 for chunk in chunks for offset in chunk]
            seg1relocs.extend(sites)
            note += f", {len(sites)} world references from DATA 0's tail, left to the start-up"
        found, ambiguous = low_memory_sites(placed, address, WINDOW_LIMIT)
        lowmem.extend(found)
        lowmem_ambiguous += ambiguous
        image.extend(b"\0" * (address - len(image)))
        image.extend(placed)
        symbols.append((f"seg{number:02d}_code", address))
        for index in range(count):
            slots.append((slot_offset + index * 8, number, index))
        if count:
            symbols.append((f"seg{number:02d}_slots_{slot_offset:04x}_{count}", address))
        print(f"CODE {number}: at {address:#07x}, {note}")
        code_ranges.append((address, address + len(placed)))
        segments.append((reference, address, len(placed)))
        address += len(placed)
        reference += len(placed)

    # The other two relocation classes, applied the way the original's loader applies them:
    # each site becomes an image address, so it takes the load base at run time as well. The
    # main segment's resource start is the image address of its 4-byte header.
    main_base = dict((name, value) for name, value in symbols)["seg01_code"]
    main_size = code[1].__len__() - 4
    main_start = main_base - 4
    code_end = max(end for _, end in code_ranges)
    patched = 0
    for site, base in [(site, main_start) for site in main_refs] + self_refs:
        value = struct.unpack(">I", image[site:site + 4])[0]
        if site % 2 or base + value >= code_end:
            raise SystemExit(f"code reference at {site:#08x} holds {value:#010x}")
        image[site:site + 4] = struct.pack(">I", base + value)
        a5relocs.add(site)
        patched += 1
    print(f"code references patched: {len(main_refs)} into the main segment, {len(self_refs)} self")

    # The first pass of DATA 0's tail relocates the world's own pointers: its offsets are A5
    # offsets, i.e. image offsets, exactly like the code references above.
    world_sites, _tail = relocations(packed, packed_length)
    a5relocs.update(world_sites[0])
    coderelocs.extend(world_sites[1])
    print(f"world references: {len(world_sites[0])}, world code references: {len(world_sites[1])}")

    # Every A5 reference has to land on a word inside the segment, holding a world offset:
    # below the expanded DATA size, or two's complement below A5. Fail loudly otherwise,
    # because a wrong stream would patch a value into code that is not an address.
    # The world's code references hold an offset from segment 1's resource start, which is the
    # image address of its own 4-byte header.
    code_base = dict((name, value) for name, value in symbols)["seg01_code"] - 4
    for offset in coderelocs:
        value = struct.unpack(">I", image[offset:offset + 4])[0]
        if offset % 2 or not (value < 0x80000 or value >= 0xFFFFFF00):
            raise SystemExit(f"code reference at {offset:#08x} holds {value:#010x}")

    ordered = sorted(a5relocs)
    for offset in ordered + seg1relocs:
        at = offset & 0xFFFFFFFF
        if at >= len(image) - 4:
            continue
        value = struct.unpack(">I", image[at:at + 4])[0]
        in_code = main_start <= value < code_end
        if offset % 2 or not (value < world_end or value >= 0xFFFFFF00 or in_code):
            raise SystemExit(f"A5 reference at {at:#08x} holds {value:#010x}")
    a5relocs = ordered
    print(f"A5 references: {len(a5relocs)}, plus {len(seg1relocs)} in segment 1 the start-up applies")

    # A-line traps are Mac Toolbox calls: the disassembler cannot decode them, so the
    # image used for analysis has them as NOPs and a table records where they were.
    traps = []
    for start, end in code_ranges:
        for offset in range(start, end - 1, 2):
            word = (image[offset] << 8) | image[offset + 1]
            if 0xA000 <= word <= 0xAFFF:
                traps.append((offset, word))
    analysis = bytearray(image)
    for offset, _ in traps:
        analysis[offset] = 0x4E
        analysis[offset + 1] = 0x71

    # Each 8-byte slot is `A9F0` (_LoadSeg) followed by the target's offset inside the
    # owning segment; the loader adds that segment's base. Resolve the targets and fail
    # loudly if one lands outside its own segment, which would mean the reading is wrong.
    bases = dict((name, value) for name, value in symbols if name.endswith("_code"))
    ordered = sorted((value, name) for name, value in bases.items())
    resolved = []
    for slot_offset, segment, index in slots:
        stored = struct.unpack(">I", image[slot_offset + 2:slot_offset + 6])[0]
        # The stored offset counts from the resource start, like every other offset in the
        # resource fork: all 1262 slots land on an instruction start at that shift and none do
        # at zero (docs/wiki/re-tech.md).
        target = bases[f"seg{segment:02d}_code"] + stored - HEADER
        owner = None
        for position, (base, name) in enumerate(ordered):
            end = ordered[position + 1][0] if position + 1 < len(ordered) else 1 << 31
            if base <= target < end:
                owner = name
                break
        if owner != f"seg{segment:02d}_code":
            raise SystemExit(f"slot {slot_offset:#06x} of segment {segment} points at {target:#08x}, in {owner}")
        resolved.append((slot_offset, segment, index, target))

    out = Path(args.to)
    out.mkdir(parents=True, exist_ok=True)
    (out / "civ2-68k.bin").write_bytes(image)
    (out / "civ2-68k.sym").write_text("".join(f"{name} {value:08x}\n" for name, value in symbols))
    write_elf(out / "civ2-68k.elf", image, symbols)
    (out / "civ2-68k-analysis.bin").write_bytes(analysis)
    write_elf(out / "civ2-68k-analysis.elf", analysis, symbols)
    (out / "civ2-68k-slots.csv").write_text(
        "".join("%08x,%d,%d,%08x\n" % entry for entry in resolved))
    (out / "civ2-68k-traps.csv").write_text(
        "".join("%08x,%04x\n" % (offset, word) for offset, word in traps))
    # The words that take the load base at run time, so the harness adds one base to each
    # and the original's instructions run at whatever address it was given.
    (out / "civ2-68k-a5relocs").write_bytes(
        struct.pack(">I", len(a5relocs))
        + b"".join(struct.pack(">I", offset & 0xFFFFFFFF) for offset in a5relocs))
    # The world words that take the code base instead of A5, with the image address of that base.
    (out / "civ2-68k-coderelocs").write_bytes(
        struct.pack(">II", code_base, len(coderelocs))
        + b"".join(struct.pack(">I", offset) for offset in coderelocs))
    # The jump-table slots: each holds `A9F0` (the _LoadSeg stub) and the target's offset in
    # its segment. Since every segment is in memory already, a slot becomes a plain jump.
    # The instructions that address the Mac's low-memory globals: the opcode's image offset
    # and the word that makes its operand `d16(a4)`. A destination's extension word is not
    # always at +2 (a MOVE has the source's first), so the opcode is what is listed.
    (out / "civ2-68k-lowmem").write_bytes(
        struct.pack(">I", len(lowmem))
        + b"".join(struct.pack(">III", site, word, size) for site, word, size in lowmem))
    # DATA 0 verbatim, so the harness can run the original's own expander against the copy
    # this build produced and settle whether the transcription in mac-pack.py is right.
    (out / "civ2-68k-data").write_bytes(data[0])
    # The resources the original's own loader asks for, verbatim: `(type, id, length, data)`,
    # each padded to an even length so its data starts on an even address, as a Mac block does.
    # GetResource answers out of this file, so the loader sees the bytes the disc shipped.
    # Every resource in the fork: past its start-up the application reads strings, menus,
    # alerts and the rest through GetResource too, and answering NULL is how it fails.
    wanted = [(r.kind.encode("mac_roman"), r.number & 0xFFFF, r.data) for r in resources]
    (out / "civ2-68k-resources").write_bytes(
        struct.pack(">I", len(wanted))
        + b"".join(struct.pack(">4sHI", kind, number, len(body)) + body + b"\0" * (len(body) & 1)
                   for kind, number, body in wanted))
    print(f"low-memory operands: {len(lowmem)} ({lowmem_ambiguous} ambiguous, left alone)")
    if args.packed:
        (out / "civ2-68k-segments").write_bytes(
            struct.pack(">I", len(segments))
            + b"".join(struct.pack(">III", *entry) for entry in segments))
    (out / "civ2-68k-jumps").write_bytes(
        struct.pack(">I", len(resolved))
        + b"".join(struct.pack(">II", slot, target) for slot, _, _, target in resolved))
    print(f"{len(image)} bytes -> {out / 'civ2-68k.bin'}, {len(symbols)} labels, "
          f"{len(traps)} trap candidates, {len(resolved)} resolved slot entries, "
          f"{patched} call operands patched")
    return 0


if __name__ == "__main__":
    sys.exit(main())
