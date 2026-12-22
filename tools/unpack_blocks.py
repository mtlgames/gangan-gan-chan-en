#!/usr/bin/env python3
"""Unpack every compressed block the ROM's tables name into work/blocks/<address>.bin (docs/re/compression.md).

    python -X utf8 tools/unpack_blocks.py ROM [OUTDIR]
"""
import sys
from pathlib import Path

import lz

STAGES = 0x908000       # 32 stage records of 8 entries: address (bank, high, low), then FF = compressed / 00 = raw
STAGE_SIZE = {0: 0x6000, 2: 0x8000, 3: 0x8000, 4: 0x4800}      # sizes passed at $82:80CE-814C and $82:8A1E on
CARD_TEXT = {0x8CC130: 0xF00, 0x8CC869: 0xF00, 0x8CCF51: 0xF00, 0x8CD4A7: 0xF00, 0x8CDB44: 0xF00, 0x8CDE3E: 0xF00}
OTHER = {0x84A0C0: 0x6000, 0x84B6A2: 0x8000}       # loaded at $82:8354


def stage_records(rom):
    base = lz.offset(STAGES)
    for stage in range(32):
        for entry in range(8):
            p = base + stage * 32 + entry * 4
            yield stage, entry, int.from_bytes(rom[p:p + 3], "big"), rom[p + 3]


def blocks(rom):
    """{address: largest output size the game asks for}"""
    out = dict(CARD_TEXT) | OTHER
    for _, entry, addr, flag in stage_records(rom):
        if flag == 0xFF:
            out.setdefault(addr, STAGE_SIZE[entry])
    return out


def main():
    rom = Path(sys.argv[1]).read_bytes()
    outdir = Path(sys.argv[2] if len(sys.argv) > 2 else "work/blocks")
    outdir.mkdir(parents=True, exist_ok=True)
    for addr, size in sorted(blocks(rom).items()):
        data, used = lz.decompress(rom, addr, size)
        (outdir / f"{addr:06X}.bin").write_bytes(data)
        print(f"{addr:06X}-{addr + used:06X} {len(data):04X}")


if __name__ == "__main__":
    main()
