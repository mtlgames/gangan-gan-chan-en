#!/usr/bin/env python3
"""Pictures that hold Japanese <-> PNG files (what they are: tools/pictures.py; the words: script/lines.tsv).

    python -X utf8 tools/extract.py [--out work/gfx] [--boxes]

Writes OUT/<picture>.png, the original art: never edit these in place. An English picture is a copy with the same name in
gfx/, which build.py puts into the ROM. --boxes also writes OUT/boxes/<picture>.png: enlarged, with a frame round each
line of script/lines.tsv.

The PNGs are indexed: value = palette * 16 + colour (palette * 4 + colour for 2bpp pictures). Keep the palette, use its
colours only, and use one palette per 8x8 cell. Magenta cells use a tile outside the sheet and can't be redrawn.
"""
import argparse
import sys
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw

import canvas
import lz
import parts
import pictures

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
LINES = ROOT / "script" / "lines.tsv"
COLUMNS = ["id", "row", "picture", "x", "y", "w", "h", "jp", "en", "note"]
FOREIGN = 255


class Line(NamedTuple):
    id: str
    row: str            # survey id in docs/re/graphics.md
    picture: str
    x: int              # pixels in the picture
    y: int
    w: int
    h: int
    jp: str
    en: str
    note: str


def read_lines(path=LINES):
    rows = [ln.split("\t") for ln in path.read_text(encoding="utf-8").splitlines() if ln]
    if rows[0] != COLUMNS:
        raise ValueError(f"{path.name}: the header must be {COLUMNS}")
    for r in rows[1:]:
        if len(r) != len(COLUMNS):
            raise ValueError(f"{path.name}: {r[0]} has {len(r)} columns instead of {len(COLUMNS)}")
    return [Line(*r[:3], *map(int, r[3:7]), *r[7:]) for r in rows[1:]]


def to_image(rom, name, pixels):
    pic = pictures.PICTURES[name]
    image = Image.new("P", (len(pixels[0]), len(pixels)))
    table = canvas.colours(rom, {p: lz.offset(a) for p, a in pic.palettes.items()}, pic.bpp)
    table += [(255, 0, 255)] * (256 - len(table))
    image.putpalette([v for rgb in table for v in rgb])
    image.putdata([FOREIGN if v == canvas.BLANK else v for row in pixels for v in row])
    return image


def from_image(image, name):
    if image.mode != "P":
        raise ValueError(f"{name}: the PNG must stay indexed (mode P), this one is {image.mode}")
    data, w = image.tobytes(), image.width
    top = 8 << pictures.PICTURES[name].bpp
    bad = {v for v in data if v >= top and v != FOREIGN}
    if bad:
        raise ValueError(f"{name}: colour values {sorted(bad)} are outside the picture's palettes")
    return [[canvas.BLANK if v == FOREIGN else v for v in data[y * w:y * w + w]] for y in range(image.height)]


def load_edits(rom, folder=GFX):
    """English pictures in gfx/ -> {part: new bytes} for parts.repack()."""
    files = sorted(Path(folder).glob("*.png"))
    unknown = [f.name for f in files if f.stem not in pictures.PICTURES]
    if unknown:
        raise ValueError(f"no such picture: {', '.join(unknown)}")
    edits = {}
    for f in files:
        with Image.open(f) as image:
            edits[f.stem] = from_image(image, f.stem)
    original = parts.unpack(rom)
    out = pictures.encode(rom, original, edits)
    if out.get("story_map", original["story_map"]) != original["story_map"]:
        out["story_lines"] = story_table()
    return out


# The ending in English: (tile row in the game's 64-row text page, line of the story picture). The six screens show rows
# 4-5, 11-18, 21-31, 36-37, 43-50 and 54-58. The Japanese shows its last line (12) twice; the English has two lines
# there, and line 6 of the third screen moved for it. 2 and 3, 4 and 5 changed places for the English word order.
STORY_ROWS = [(4, 0), (11, 1), (14, 3), (17, 2), (22, 5), (25, 4), (28, 7), (36, 8), (43, 9), (46, 10), (49, 11),
              (54, 6), (57, 12)]


# The game writes only the rows up to the last line of the list and never clears the page, so the rows after it keep what the
# last stage left in memory; the last screen shows rows 59-61. The original has a line in rows 62-63, below that screen,
# for this reason. So must every list.
STORY_PAGE = 64
STORY_CLOSER = (STORY_PAGE - 2, 12)


def story_table():
    """STORY_ROWS and STORY_CLOSER as the game's list: blank rows before each line, offset of the line in story_map; FF ends."""
    out, row = bytearray(), 0
    for at, line in STORY_ROWS + [STORY_CLOSER]:
        if at <= row:
            raise ValueError(f"story row {at}: the game needs a blank row before every line")
        out += bytes([at - row]) + (line * 0x80).to_bytes(2, "little")
        row = at + 2
    if row != STORY_PAGE or len(out) >= parts.PARTS["story_lines"].size:
        raise ValueError(f"story rows: the list must fill the page of {STORY_PAGE} rows and leave room for FF")
    return bytes(out).ljust(parts.PARTS["story_lines"].size, b"\xFF")


def boxes(image, lines, zoom=4):
    big = image.convert("RGB").resize((image.width * zoom, image.height * zoom), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(big)
    for ln in lines:
        draw.rectangle([ln.x * zoom, ln.y * zoom, (ln.x + ln.w) * zoom - 1, (ln.y + ln.h) * zoom - 1], outline=(0, 255, 0))
        draw.text((ln.x * zoom + 2, ln.y * zoom), ln.id, fill=(0, 255, 0))
    return big


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "gfx")
    ap.add_argument("--boxes", action="store_true")
    a = ap.parse_args()
    rom = next((ROOT / "rom").glob("*.sfc")).read_bytes()
    original = parts.unpack(rom)
    lines = read_lines() if a.boxes else []
    (a.out / "boxes").mkdir(parents=True, exist_ok=True)
    for name in pictures.PICTURES:
        image = to_image(rom, name, pictures.decode(original, name))
        image.save(a.out / f"{name}.png")
        if a.boxes:
            boxes(image, [ln for ln in lines if ln.picture == name]).save(a.out / "boxes" / f"{name}.png")
        print(f"{name}: {image.width} x {image.height}")


if __name__ == "__main__":
    sys.exit(main())
