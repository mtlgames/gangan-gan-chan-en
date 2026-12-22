#!/usr/bin/env python3
"""List the ROM's VRAM upload records: 8 bytes = bank, flags, source, VRAM word address, size (docs/re/graphics.md).

    python -X utf8 tools/dma_records.py ROM [LO HI]     only records whose source overlaps LO..HI (CPU, hex)

Pattern scan of the code banks $80-$83, so a line is a candidate until the emulator's DMA log shows it.
"""
import sys
from pathlib import Path

import lz


def records(rom):
    for p in range(0, 0x20000 - 8):
        bank, flags = rom[p], rom[p + 1]
        src, vram, size = (rom[p + i] | rom[p + i + 1] << 8 for i in (2, 4, 6))
        if (0x84 <= bank <= 0x9F or bank == 0x7F) and flags in (0x80, 0x81, 0x82, 0x83, 0x00, 0x01, 0x02) \
                and (src >= 0x8000 or bank == 0x7F) and not src & 0xF and vram < 0x8000 and not vram & 0xF \
                and 0x20 <= size <= 0x8000 and not size & 0xF and (bank == 0x7F or src + size <= 0x10000):
            yield p, bank << 16 | src, flags, vram, size


def main():
    rom = Path(sys.argv[1]).read_bytes()
    lo, hi = (int(a, 16) for a in sys.argv[2:4]) if len(sys.argv) > 3 else (0, 0xFFFFFF)
    for p, src, flags, vram, size in records(rom):
        if src < hi and src + size > lo:
            print(f"{0x80 | p >> 15:02X}:{0x8000 | p & 0x7FFF:04X}  src {src:06X}-{src + size:06X} vram {vram:04X} flags {flags:02X}")


if __name__ == "__main__":
    main()
