#!/usr/bin/env python3
"""Draw text into the pictures: the English of script/lines.tsv, or markers, in the boxes of docs/boxes.tsv.

    python -X utf8 tools/redraw.py [--out gfx]          English pictures; build.py puts gfx/*.png into the ROM
    python -X utf8 tools/redraw.py --marker ROM         a ROM where every Japanese line shows its id instead
    python -X utf8 tools/redraw.py --torture ROM        a ROM with every glyph on the hint cards, and a crowded pause list and
                                                        story that need the spare tiles

A box (docs/boxes.tsv) covers one or more Japanese lines and holds as many English lines as fit: the `en` cells of its
lines, joined; "\\n" in a cell starts another line, "-" says the cell is meant to be empty. A picture is redrawn when all its
lines have an `en`.
"""
import argparse
import sys
from pathlib import Path
from typing import NamedTuple

import extract
import lettering
import parts
import pictures
from lettering import ARTS, STYLES, Box

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs" / "boxes.tsv"
FILLER = "The quick brown fox jumps over the lazy dog, then naps. "
ARROW = 4               # columns between a button and its name in the how-to; they held a small arrow
PILL_CAP = 12         # columns of the tagline's round ends
LOGO_AT = [(1, 0, 2), (17, 6, 3), (0, 17, 3), (16, 23, 2)]     # the backdrop's logos: x, y in cells, palette
LOGO_CELLS = 14         # each is a square of cells


class Group(NamedTuple):
    name: str
    wrap: str           # the first five columns belong to the skill's boxes.py
    line_max: str
    shot: str
    note: str
    lines: list         # ids in script/lines.tsv
    picture: str
    scene: str          # shows it, in tools/debug/scenes.tsv
    box: Box
    style: str
    fill: int           # width of the marker text


def read_groups(path=BOXES):
    out = []
    for n, row in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not row or row.startswith("#"):
            continue
        c = row.split("\t")
        if len(c) != 16:
            raise ValueError(f"{path.name}:{n}: {len(c)} columns instead of 16")
        box = Box(*map(int, c[8:13]), c[13])
        out.append(Group(*c[:5], c[5].split(","), c[6], c[7], box, c[14], box.w if c[15] == "-" else int(c[15])))
    return out


def english(group, lines):
    """The lines to draw, or None while one of them has no English."""
    cells = [lines[i].en for i in group.lines]
    if not all(cells):
        return None
    return [t for cell in cells if cell != "-" for t in cell.split("\\n")]


def in_font(text, style):
    """text, or for a font without small letters its capitals, less what the font lacks"""
    have = lettering.font(style.font).glyphs
    return text if "a" in have else "".join(c for c in text.upper() if c == " " or c in have)


def fill_up(text, style, w):
    """text plus filler, to within a few pixels of w; it starts elsewhere for each text, so lines don't share tiles"""
    start = sum(map(ord, text)) * 5 % len(FILLER)
    text = in_font(text, style)
    for char in in_font((FILLER * 9)[start:].lstrip(), style):
        if lettering.width((text + char).rstrip(), style) > w:
            break
        text += char
    while lettering.width(text.rstrip() + ".", style) <= w:
        text = text.rstrip() + "."
    return text.rstrip()


def marker(group):
    if group.style in ARTS:
        return [f"[{group.name}]"]
    style = STYLES[group.style]
    rows = max(lettering.capacity(group.box.h, group.box.pitch, style), len(group.lines))
    heads = [f"[{i}] " for i in group.lines] + [f"+{n + 1} " for n in range(len(group.lines), rows)]
    return [fill_up(head, style, group.fill) for head in heads]


def erase(pixels, lines, group):
    """Paint the Japanese of a group over with its paper, and the small arrow left of a button's name."""
    bpp, (x, y, w, h) = pictures.PICTURES[group.picture].bpp, group.box[:4]
    for area in [lines[i][3:7] for i in group.lines] + ([(x - ARROW, y, w + ARROW, h)] if group.style == "button" else []):
        for y in range(area[1], area[1] + area[3]):
            for x in range(area[0], area[0] + area[2]):
                pal = pixels[y][x] >> bpp       # the cell keeps its palette, so pictures beside the text do too
                pixels[y][x] = (pal << bpp) + STYLES[group.style].paper


def widen_pill(pixels, width):
    """The tagline's yellow pill, emptied and stretched to width, centred."""
    wide, ink = len(pixels[0]), {STYLES["tagline"].pal * 16 + v for v in (1, 2, 3)}     # black and its smoothing
    for row in pixels:
        middle = max(set(row[24:136]) - ink, key=row[24:136].count)
        left, right = ([middle if v in ink else v for v in row[a:a + PILL_CAP]] for a in (12, 148 - PILL_CAP))
        pill = left + [middle] * (width - 2 * PILL_CAP) + right
        at, clear = (wide - width) // 2, STYLES["tagline"].pal * 16
        row[:] = [clear] * at + pill + [clear] * (wide - width - at)


def draw_logo(pixels, text, group):
    style, box, pal = ARTS[group.style], group.box, ARTS[group.style].pal
    lettering.fill(pixels, (box.x, box.y, box.w, box.h), pal * 16)
    for (x, y), v in lettering.art(text, style, box.w, box.h).items():
        pixels[box.y + y][box.x + x] = pal * 16 + v


def draw_backdrop(pixels, text, group):
    """One slanted logo, stamped over the four Japanese ones."""
    side = LOGO_CELLS * 8
    flat = lettering.art(text, ARTS[group.style], 134, 40)
    plain = [r[8 * 8:9 * 8] for r in pixels[:8]]        # a cell of the pattern
    stamp = [[plain[y % 8][x % 8] % 16 for x in range(side)] for y in range(side)]
    for y in range(side):
        for x in range(side):
            a, b = x - side / 2 + .5, y - side / 2 + .5         # turned 45 degrees
            v = flat.get((round(67 + (a + b) * .7071), round(20 + (b - a) * .7071)))
            if v is not None:
                stamp[y][x] = v
    high, wide = len(pixels), len(pixels[0])
    for cx, cy, pal in LOGO_AT:
        for y in range(side):
            for x in range(side):
                pixels[(cy * 8 + y) % high][(cx * 8 + x) % wide] = pal * 16 + stamp[y][x]


def compose(rom, texts):
    """{group name: lines to draw} -> {picture: pixels}. Every group of a picture must be there."""
    original, lines = parts.unpack(rom), {ln.id: ln for ln in extract.read_lines()}
    groups = read_groups()
    out = {}
    for name in dict.fromkeys(g.picture for g in groups if g.name in texts):
        mine = [g for g in groups if g.picture == name]
        missing = [g.name for g in mine if g.name not in texts]
        if missing:
            raise ValueError(f"{name}: no text for {', '.join(missing)}")
        px = pictures.decode(original, name)
        if name == "tagline":
            widen_pill(px, 158)
        else:
            for g in mine:
                if g.style in STYLES:
                    erase(px, lines, g)
        for g in mine:
            text = texts[g.name]
            if g.style == "backdrop":
                draw_backdrop(px, text[0], g)
            elif g.style == "logo":
                draw_logo(px, text[0], g)
            elif g.style in ARTS:
                pal, paper, box = ARTS[g.style].pal, 1, g.box
                lettering.fill(px, box[:4], pal * 16 + paper)
                dots = {(box.x + x, box.y + y): v for (x, y), v in lettering.art(text[0], ARTS[g.style], box.w, box.h).items()}
                lettering.paint(px, dots, pal, paper, 4, g.name)
            else:
                style = g.style if isinstance(g.style, lettering.Style) else STYLES[g.style]
                lettering.draw(px, text, g.box, style, pictures.PICTURES[name].bpp, g.name)
        out[name] = px
    return out


def english_pictures(rom):
    lines = {ln.id: ln for ln in extract.read_lines()}
    groups = read_groups()
    texts = {g.name: english(g, lines) for g in groups}
    waiting = {g.picture for g in groups if texts[g.name] is None}
    return compose(rom, {g.name: texts[g.name] for g in groups if g.picture not in waiting})


def marker_pictures(rom):
    return compose(rom, {g.name: marker(g) for g in read_groups()})


def torture_texts():
    """Text that takes the spare tiles (pictures.SPARE): the pause list full from edge to edge, the story with one line
    of full width."""
    texts, seed = {}, ["The five", "boxing", "wizards", "jump", "quickly", "while", "my grand","pianos", "makes","vexing"]
    for i, g in enumerate(g for g in read_groups() if g.picture in ("pause", "story")):
        if g.picture == "pause":
            texts[g.name] = [fill_up(FILLER[i * 9 + 4:i * 9 + 9].strip() + " ", STYLES[g.style], g.box.w)]
        else:
            full = fill_up("Sphinx of black quartz, judge my vow: ", STYLES[g.style], g.box.w)
            texts[g.name] = [full if g.name == "story.1" else f"{seed[i % len(seed)]} {i}"]
    return texts


def torture_pictures(rom):
    """torture_texts(), and every printable character of each font on the hint cards."""
    out = compose(rom, torture_texts())
    original = parts.unpack(rom)
    for name, base, first, last in (("hint_0", "6x13", " ", "\uffff"), ("hint_1", "6x13B", " ", "R"),
                                    ("hint_2", "5x7", " ", "\uffff"), ("hint_3", "6x13B", "S", "\uffff")):
        style, rows = lettering.Style(base, 4, 15, edge=1), [""]
        for char in sorted(c for c, g in lettering.font(base).glyphs.items() if g.ink and first <= c <= last):
            if lettering.width(rows[-1] + char, style) > 96:
                rows.append("")
            rows[-1] += char
        rows.append("Two  gaps a-b")
        px = pictures.decode(original, name)
        lettering.fill(px, (0, 0, 96, 80), 4 * 16)
        pitch = min(13, (80 - lettering.font(base).height) // (len(rows) - 1))
        lettering.draw(px, rows, Box(0, 0, 96, 80, pitch), style, 4, name)
        out[name] = px
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=extract.GFX)
    ap.add_argument("--marker", type=Path, metavar="ROM")
    ap.add_argument("--torture", type=Path, metavar="ROM")
    a = ap.parse_args()
    rom = next((ROOT / "rom").glob("*.sfc")).read_bytes()
    for path, make in ((a.marker, marker_pictures), (a.torture, torture_pictures)):
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            original = parts.unpack(rom)
            path.write_bytes(parts.repack(rom, original | pictures.encode(rom, original, make(rom))))
            print(f"wrote {path}")
    if a.marker or a.torture:
        return
    a.out.mkdir(parents=True, exist_ok=True)
    drawn = english_pictures(rom)
    for name, px in drawn.items():
        extract.to_image(rom, name, px).save(a.out / f"{name}.png")
    print(f"{len(drawn)} of {len(pictures.PICTURES)} pictures drawn in {a.out}")


if __name__ == "__main__":
    sys.exit(main())
