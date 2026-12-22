#!/usr/bin/env python3
"""Where a dumped screen's tilemaps come from: match each BG map row (64 bytes) against the ROM and unpacked blocks.

    python -X utf8 tools/find_maps.py ROM DUMP_PREFIX [BLOCKDIR]     DUMP_PREFIX = .../ppu_000960 (probes/ppudump.lua)
"""
import re
import sys
from pathlib import Path


def main():
    rom = Path(sys.argv[1]).read_bytes()
    prefix = sys.argv[2]
    blocks = {"ROM": rom}
    if len(sys.argv) > 3:
        blocks |= {p.stem: p.read_bytes() for p in Path(sys.argv[3]).glob("*.bin")}
    vram = Path(prefix + ".vram.bin").read_bytes()
    text = Path(prefix + ".ppu.txt").read_text()
    main_layers = re.search(r"ppu\.mainScreenLayers=(\d+)", text)
    print("mode", re.search(r"ppu\.bgMode=(\d+)", text)[1], "main layers", main_layers and main_layers[1])
    for n in range(4):
        info = {k: v for k, v in re.findall(rf"ppu\.layers\[{n}\]\.(\w+)=(\w+)", text)}
        at = int(info["tilemapAddress"]) * 2
        pages = (2 if info["doubleWidth"] == "true" else 1) * (2 if info["doubleHeight"] == "true" else 1)
        print(f"BG{n + 1} map ${at // 2:04X} x{pages} chr ${int(info['chrAddress']):04X} "
              f"scroll {info['hscroll']},{info['vscroll']}")
        runs = []
        for row in range(32 * pages):
            data = vram[at + row * 64:at + row * 64 + 64]
            if len(set(data[i:i + 2] for i in range(0, len(data), 2))) < 4:
                continue        # blank or one repeated tile: matches anywhere
            for name, blob in blocks.items():
                pos = blob.find(data)
                if pos >= 0:
                    if runs and runs[-1][0] == name and pos - runs[-1][1] == (row - runs[-1][2]) * 64:
                        runs[-1][3] = row
                    else:
                        runs.append([name, pos, row, row])
                    break
            else:
                if runs and runs[-1][0] == "?" and runs[-1][3] == row - 1:
                    runs[-1][3] = row
                else:
                    runs.append(["?", 0, row, row])
        for name, pos, first, last in runs:
            where = f"${0x80 | pos >> 15:02X}:{0x8000 | pos & 0x7FFF:04X}" if name == "ROM" else f"{name}+{pos:04X}"
            print(f"   rows {first}-{last}: {where if name != '?' else 'no match'}")


if __name__ == "__main__":
    main()
