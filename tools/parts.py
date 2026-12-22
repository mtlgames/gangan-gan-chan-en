#!/usr/bin/env python3
"""Every piece of the ROM that holds Japanese, taken out and put back (sources: docs/re/graphics.md, compression.md).

    python -X utf8 tools/parts.py ROM [OUTDIR]     unpack all parts to OUTDIR/<name>.bin (default work/parts)

unpack(rom) gives {name: bytes}; repack(rom, parts) gives the new ROM. With nothing edited the result is the original
byte for byte. An edited part goes back like this:
  raw   same place, same size (the upload records and the code hold its size); one with a known record may grow, and then
        moves to the second MiB
  lz    packed over the old block if it fits, else its whole pointer group moves to the second MiB
The original packer isn't reproduced: lz.compress makes other (valid) bytes, so an unedited block keeps its original ones.
"""
import sys
from pathlib import Path
from typing import NamedTuple

import lz
import unpack_blocks

ROM_SIZE = 0x100000
EXTRA_BANKS = range(0xA0, 0xC0)     # the second MiB
SIZE_BYTE, CHECKSUM = 0x7FD7, 0x7FDC


class Part(NamedTuple):
    addr: int           # CPU address
    size: int           # unpacked size
    group: str = ""     # lz only: blocks that share a bank byte, so they move together
    record: int = 0     # raw only: its upload record (bank, flags, source, VRAM, size); the part may then grow
    most: int = 0       # size it can grow to in video memory


PARTS = {
    "logo_sheet": Part(0x8D8000, 0x2000),
    "logo_map": Part(0x8DBD20, 0x400),              # one byte a tile
    "tagline_map": Part(0x8DC120, 0x80),            # two tile rows of the title map
    "backdrop_sheet":Part(0x8E8000, 0x5000),
    "backdrop_map": Part(0x8EE600, 0x800),
    "hint_0": Part(0x8CC130, 0xF00, "hints"),
    "hint_1": Part(0x8CC869, 0xF00, "hints"),
    "hint_2": Part(0x8CCF51, 0xF00, "hints"),
    "hint_3": Part(0x8CD4A7, 0xF00, "hints"),
    "pw_card": Part(0x8CDB44, 0xF00, "pw_card"),
    "area": Part(0x8CDE3E, 0xF00, "area"),
    "password_sheet": Part(0x8C8000, 0x2000),
    "password_map": Part(0x85CC80, 0x2000),
    "pause_sheet": Part(0x8CAE10, 0x800, record=0x82CEA7, most=0xC00),      # 2bpp
    "pause_map": Part(0x8CB630, 0x600),
    "howto_sheet": Part(0x9898C0, 0x6000, "howto_sheet"),
    "howto_map": Part(0x97E90A, 0x8000, "howto_map"),
    "howto_map2": Part(0x97F0B6, 0x8000, "howto_map2"),     # the stage's second map: cells the game writes as it runs
    "bubble_sheet": Part(0x9B8000, 0x3700),
    "bubble_map": Part(0x9BB700, 0x800),
    "story_sheet": Part(0x9BC000, 0x3000),
    "story_map": Part(0x84F390, 0x680),             # 13 text lines of two tile rows
    "story_lines": Part(0x829F20, 0x2E),            # blank rows before a line, offset of the line in story_map; FF ends
    "secret_sprites": Part(0x8CEFB4, 0x400),
    "secret_oam": Part(0x829A85, 0x20),
}

# Card pointers: where the 16-bit address is, and the LDA #bank operand that goes with it.
CARD_POINTERS = {
    "hint_0": (0x82B6D5, 0x82B03B),
    "hint_1": (0x82B6D7, 0x82B03B),
    "hint_2": (0x82B6D9, 0x82B03B),
    "hint_3": (0x82B6DB, 0x82B03B),
    "pw_card": (0x82B020, 0x82B01E),
    "area": (0x82B120, 0x82B11E),
}


def pointer_bytes(rom, name):
    """File offsets of every (low, high, bank) byte triple that points at a compressed part."""
    if name in CARD_POINTERS:
        word, bank = map(lz.offset, CARD_POINTERS[name])
        return [(word, word + 1, bank)]
    base = lz.offset(unpack_blocks.STAGES)
    entries = [base + stage * 32 + entry * 4 for stage, entry, addr, _ in unpack_blocks.stage_records(rom)
               if addr == PARTS[name].addr]
    return [(p + 2, p + 1, p) for p in entries]


def unpack(rom):
    out = {}
    for name, part in PARTS.items():
        at = lz.offset(part.addr)
        out[name] = lz.decompress(rom, part.addr, part.size)[0] if part.group else bytes(rom[at:at + part.size])
        if len(out[name]) != part.size:
            raise ValueError(f"{name}: {len(out[name]):X} bytes instead of {part.size:X}")
    return out


class Extra:
    """Hands out space in the second MiB. A group never crosses a bank: the unpacker's source index can't."""

    def __init__(self):
        self.size = 0
        self.blocks = []        # (file offset, bytes, name)

    def add(self, blocks):
        """{name: packed bytes} -> {name: CPU address}"""
        total = sum(map(len, blocks.values()))
        if total > 0x8000:
            raise ValueError(f"{', '.join(blocks)}: {total:X} bytes don't fit in one bank")
        if self.size % 0x8000 + total > 0x8000:
            self.size += -self.size % 0x8000
        out = {}
        for name, packed in blocks.items():
            bank = EXTRA_BANKS[self.size >> 15]
            out[name] = bank << 16 | 0x8000 | self.size & 0x7FFF
            self.blocks.append((ROM_SIZE + self.size, packed, name))
            self.size += len(packed)
        return out


def checksum(rom):
    """The four header bytes: complement, sum. They always add up to 2 x FF, whatever they hold."""
    total = sum(rom[:CHECKSUM]) + 0x1FE + sum(rom[CHECKSUM + 4:]) & 0xFFFF
    return (total ^ 0xFFFF).to_bytes(2, "little") + total.to_bytes(2, "little")


def repack(rom, parts, move_all=False, writes=None):
    """The original ROM plus parts -> the new ROM. move_all moves every compressed part and blanks its old place: a
    screen that still works then proves the packer, the pointers and the second MiB (tools/moved_check.py).
    writes: a list that gets every write as (offset, original bytes, new bytes, name), for tools/romdiff.py."""
    if len(rom) != ROM_SIZE or parts.keys() != PARTS.keys():
        raise ValueError("needs the original 1 MiB ROM and exactly the parts of unpack()")
    original, out, extra, groups = unpack(rom), bytearray(rom), Extra(), {}
    log = {}

    def put(at, data, by):
        """Every change of the ROM goes through here."""
        entry = (bytes(rom[at:at + len(data)]).ljust(len(data), b"\xff"), bytes(data))
        if log.setdefault(at, (*entry, by))[:2] != entry:       # the same again is fine: cards share a bank byte
            raise ValueError(f"{by}: file offset {at:X} was already written by {log[at][2]}")
        out[at:at + len(data)] = data

    for name, part in PARTS.items():
        if len(parts[name]) != part.size and not part.size < len(parts[name]) <= part.most:
            raise ValueError(f"{name}: {len(parts[name]):X} bytes, must stay {part.size:X}")
        if part.group:
            groups.setdefault(part.group, []).append(name)
        elif len(parts[name]) > part.size:
            at, new = lz.offset(part.record), extra.add({name: parts[name]})[name]
            if out[at] << 16 | out[at + 2] | out[at + 3] << 8 != part.addr or out[at + 6] | out[at + 7] << 8 != part.size:
                raise ValueError(f"{name}: {part.record:X} isn't its upload record")
            put(at, bytes([new >> 16]), f"{name} bank")
            put(at + 2, (new & 0xFFFF).to_bytes(2, "little"), f"{name} source")
            put(at + 6, len(parts[name]).to_bytes(2, "little"), f"{name} size")
        elif parts[name] != original[name]:
            put(lz.offset(part.addr), parts[name], name)

    for names in groups.values():
        packed, room = {}, {}
        for name in names:
            at, room[name] = lz.offset(PARTS[name].addr), lz.decompress(rom, PARTS[name].addr, PARTS[name].size)[1]
            same = parts[name] == original[name] and not move_all
            packed[name] = bytes(rom[at:at + room[name]]) if same else lz.compress(parts[name])
        move = move_all or any(len(packed[name]) > room[name] for name in names)
        where = extra.add(packed) if move else {name: PARTS[name].addr for name in names}
        for name in names:
            at = lz.offset(PARTS[name].addr)
            if move:
                put(at, b"\xff" * room[name], f"{name} old place")
            elif parts[name] != original[name]:
                put(at, packed[name], name)
            pointers = pointer_bytes(rom, name)
            if not pointers:
                raise ValueError(f"{name}: no pointer found")
            for places in pointers:
                if bytes(rom[p] for p in places) != PARTS[name].addr.to_bytes(3, "little"):
                    raise ValueError(f"{name}: the pointer at file offset {places[0]:X} isn't the documented one")
                if move:
                    for place, value in zip(places, where[name].to_bytes(3, "little")):
                        put(place, bytes([value]), f"{name} pointer")

    if extra.blocks:
        out += b"\xff" * ROM_SIZE
        for at, data, name in extra.blocks:
            put(at, data, f"{name} moved")
        put(SIZE_BYTE, b"\x0b", "ROM size: 2 MiB")
    if log:
        put(CHECKSUM, checksum(out), "checksum")
    if writes is not None:
        writes += [(at, *entry) for at, entry in sorted(log.items())]
    return bytes(out)


def main():
    outdir = Path(sys.argv[2] if len(sys.argv) > 2 else "work/parts")
    outdir.mkdir(parents=True, exist_ok=True)
    for name, data in unpack(Path(sys.argv[1]).read_bytes()).items():
        (outdir / f"{name}.bin").write_bytes(data)
        print(f"{name}: {PARTS[name].addr:06X}, {len(data):X} bytes{' unpacked' if PARTS[name].group else ''}")


if __name__ == "__main__":
    main()
