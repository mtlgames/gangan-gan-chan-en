#!/usr/bin/env python3
"""Render 4bpp sprite cells stored one after another (default 3x3 tiles, row by row), many per image (Pillow).

    python -X utf8 tools/cell_sheet.py ROM OUT.png OFFSET LENGTH [--w 3] [--h 3] [--cols 32] [--zoom 2]
"""
import argparse
from pathlib import Path

from PIL import Image

RAMP = [0, 90, 60, 120, 150, 180, 210, 255, 40, 80, 110, 140, 170, 200, 230, 250]


def tile(data, at):
    out = []
    for y in range(8):
        a, b, c, d = data[at + y * 2], data[at + y * 2 + 1], data[at + 16 + y * 2], data[at + 17 + y * 2]
        out += [RAMP[a >> x & 1 | (b >> x & 1) << 1 | (c >> x & 1) << 2 | (d >> x & 1) << 3] for x in range(7, -1, -1)]
    im = Image.new("L", (8, 8))
    im.putdata(out)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("offset", type=lambda s: int(s, 16))
    ap.add_argument("length", type=lambda s: int(s, 16))
    ap.add_argument("--w", type=int, default=3)
    ap.add_argument("--h", type=int, default=3)
    ap.add_argument("--cols", type=int, default=32)
    ap.add_argument("--zoom", type=int, default=2)
    args = ap.parse_args()
    data = args.rom.read_bytes()
    per = args.w * args.h * 32
    count = args.length // per
    rows = -(-count // args.cols)
    page = Image.new("L", (args.cols * (args.w * 8 + 1), rows * (args.h * 8 + 1)), 30)
    for n in range(count):
        for t in range(args.w * args.h):
            at = args.offset + n * per + t * 32
            if at + 32 <= len(data):
                page.paste(tile(data, at), (n % args.cols * (args.w * 8 + 1) + t % args.w * 8,
                                            n // args.cols * (args.h * 8 + 1) + t // args.w * 8))
    page.resize((page.width * args.zoom, page.height * args.zoom), Image.NEAREST).save(args.out)
    print(f"{count} cells -> {args.out}")


if __name__ == "__main__":
    main()
