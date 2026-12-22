#!/usr/bin/env python3
"""Join tiles.py sweep sheets side by side, so a survey reads several banks per image (needs Pillow; analysis only).

    python -X utf8 tools/bank_sheets.py SWEEPDIR OUTDIR --fmt snes4 [--zoom 2] [--height 512] [--cols 4]

Every sweep sheet is cut into columns of --height pixels; each column is labelled with its source and file offset.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--fmt", default="snes4")
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--height", type=int, default=512)
    ap.add_argument("--cols", type=int, default=4)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    columns = []
    for line in (args.sweep / "index.tsv").read_text(encoding="utf8").splitlines()[1:]:
        sheet, source, offset, _, fmt, tile_bytes, cols = line.split("\t")
        if fmt != args.fmt:
            continue
        im = Image.open(args.sweep / sheet).convert("RGB")
        for y in range(0, im.height, args.height):
            piece = im.crop((0, y, im.width, min(y + args.height, im.height)))
            if len(piece.getcolors(1 << 16) or [0, 0]) < 2:
                continue        # one flat colour: nothing drawn here
            at = int(offset, 16) + y // 8 * int(cols) * int(tile_bytes)
            columns.append((f"{Path(source).stem[:8]} {at:05X}", piece))
    label = 12
    for n in range(0, len(columns), args.cols):
        part = columns[n:n + args.cols]
        w = max(p.width for _, p in columns) * args.zoom + 6
        page = Image.new("RGB", (w * len(part), args.height * args.zoom + label), (90, 0, 90))
        draw = ImageDraw.Draw(page)
        for i, (name, piece) in enumerate(part):
            draw.text((i * w + 2, 0), name, fill=(255, 255, 0))
            page.paste(piece.resize((piece.width * args.zoom, piece.height * args.zoom), Image.NEAREST), (i * w, label))
        page.save(args.out / f"p{n // args.cols + 1:03}.png")
    print(f"{len(columns)} columns -> {-(-len(columns) // args.cols)} pages in {args.out}")


if __name__ == "__main__":
    main()
