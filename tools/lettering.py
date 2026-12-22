#!/usr/bin/env python3
"""Text -> pixels in the game's own colours. Fonts and their licences: docs/fonts.md. Who calls it: tools/redraw.py.

    python -X utf8 tools/lettering.py STYLE TEXT...     width in pixels of each text

Two kinds of lettering:
  Style   small text in a bitmap font (.bdf), each glyph trimmed to its ink so the spacing is proportional
  Art     big letters from a TrueType font, drawn without smoothing, with rings round them and a colour ramp inside
Pixels are lists of rows as in tools/canvas.py: value = palette * colours + index.
"""
import sys
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

FONTS = Path(__file__).resolve().parents[1] / "fonts"
SPACE = 3           # pixels between two words, plus the pixel after each glyph
AROUND = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]


class Glyph(NamedTuple):
    ink: frozenset      # (x, y); x from the first column with ink, y from the top of the line
    width: int          # columns with ink


class Font(NamedTuple):
    glyphs: dict
    height: int         # ascent + descent
    ascent: int


class Style(NamedTuple):
    font: str
    pal: int
    ink: int
    paper: int = 0      # colour under the text; the Japanese is painted over with it
    edge: int = -1      # colour of a 1 px outline
    shadow: int = -1    # colour of a drop shadow, 1 px right and down
    heart: int = -1     # colour of a heart, where it isn't the ink's


STYLES = {
    "card": Style("6x13", 4, 15, edge=1),
    "card_start": Style("6x13", 4, 13, edge=1),
    "password": Style("6x13", 4, 15, edge=1),
    "password_start": Style("6x13", 4, 14, edge=1),
    "password_wrong": Style("6x13", 4, 15, edge=1, heart=14),
    "pause": Style("6x13B", 5, 3, edge=1),
    "step_1": Style("6x13", 6, 5, paper=1),         # each how-to step has its own colour: the game lights them in turn
    "step_2": Style("6x13", 6, 6, paper=1),
    "step_3": Style("6x13", 6, 7, paper=1),
    "button": Style("6x13", 3, 15, paper=1),        # in bold "Gangan Guard" is 5 px too wide
    "bubble": Style("6x13B", 3, 3, paper=15, shadow=2),
    "story": Style("6x13", 5, 15, edge=11),
    "secret": Style("5x7", 4, 15, edge=1),
    "tagline": Style("gangan-narrow", 4, 1, paper=4),
}


@lru_cache(maxsize=None)
def font(name):
    """A .bdf file of fonts/."""
    lines = iter((FONTS / f"{name}.bdf").read_text(encoding="ascii").splitlines())
    glyphs, ascent, descent = {}, 0, 0
    for line in lines:
        key, _, value = line.partition(" ")
        if key == "FONT_ASCENT":
            ascent = int(value)
        elif key == "FONT_DESCENT":
            descent = int(value)
        elif key == "ENCODING":
            char = chr(int(value))
        elif key == "BBX":
            w, h, x0, y0 = map(int, value.split())
        elif key == "BITMAP":
            ink = set()
            for y in range(h):
                row = next(lines)
                bits = int(row, 16) << 32 >> len(row) * 4
                ink |= {(x0 + x, ascent - y0 - h + y) for x in range(w) if bits >> 31 - x & 1}
            left = min((x for x, _ in ink), default=0)
            glyphs[char] = Glyph(frozenset((x - left, y) for x, y in ink), max((x - left + 1 for x, _ in ink), default=0))
    return Font(glyphs, ascent + descent, ascent)


def line_ink(text, name):
    """-> (set of (x, y), width) of one line."""
    face, ink, x = font(name), set(), 0
    for char in text:
        if char == " ":
            x += SPACE + 1
            continue
        if char not in face.glyphs or not face.glyphs[char].ink:
            raise ValueError(f"{text!r}: font {name} has no {char!r}")
        ink |= {(x + gx, gy) for gx, gy in face.glyphs[char].ink}
        x += face.glyphs[char].width + 1
    return ink, max(x - 1, 0)


def margins(style):
    """Pixels the outline or shadow adds: (left and top, right and bottom)."""
    return (1, 1) if style.edge >= 0 else (0, 1) if style.shadow >= 0 else (0, 0)


def width(text, style):
    return line_ink(text, style.font)[1] + sum(margins(style)) if text else 0


def capacity(h, pitch, style):
    """Lines that fit in a box h pixels high."""
    return max(0, (h - font(style.font).height) // pitch + 1)


class Box(NamedTuple):
    x: int
    y: int
    w: int
    h: int
    pitch: int = 16
    align: str = "left"


def draw(pixels, lines, box, style, bpp=4, what="text"):
    """Put lines in the box, centred from top to bottom. Raises when a line is too wide or there are too many. The
    outline may run off the picture, the letters may not. -> the pixels in the ink's colour"""
    face, (before, after) = font(style.font), margins(style)
    if len(lines) > capacity(box.h, box.pitch, style):
        raise ValueError(f"{what}: {len(lines)} lines, the box holds {capacity(box.h, box.pitch, style)}")
    top = box.y + max(0, (box.h - (len(lines) - 1) * box.pitch - face.height)) // 2
    ink, hearts = set(), set()
    for n, text in enumerate(lines):
        dots, _ = line_ink(text, style.font)
        size = width(text, style)
        if size > box.w:
            raise ValueError(f"{what}: {text!r} is {size} px wide, the box {box.w}")
        left = box.x + before + ((box.w - size) // 2 if box.align == "center" else 0)
        ink |= {(left + x, top + n * box.pitch + y) for x, y in dots}
        for i, char in enumerate(text):
            if char == "♥" and style.heart >= 0:
                one = line_ink(text[:i + 1], style.font)[0] - line_ink(text[:i], style.font)[0]
                hearts |= {(left + x, top + n * box.pitch + y) for x, y in one}
    under = {}
    if style.shadow >= 0:
        under |= {(x + 1, y + 1): style.shadow for x, y in ink}
    if style.edge >= 0:
        under |= {(x + dx, y + dy): style.edge for x, y in ink for dx, dy in AROUND}
    colours = dict.fromkeys(ink, style.ink) | dict.fromkeys(hearts, style.heart)
    paint(pixels, under | colours, style.pal, style.paper, bpp, what, must=ink)
    return ink - hearts


def paint(pixels, dots, pal, paper, bpp, what, must=()):
    """dots = {(x, y): colour}. A cell with another palette is switched only when it is plain paper: anything else is art."""
    high, wide, size = len(pixels), len(pixels[0]), 1 << bpp
    lost = [p for p in must if not (0 <= p[0] < wide and 0 <= p[1] < high)]
    if lost:
        raise ValueError(f"{what}: runs off the picture at {min(lost)}")
    dots = {(x, y): v for (x, y), v in dots.items() if 0 <= x < wide and 0 <= y < high}
    for cx, cy in sorted({(x // 8, y // 8) for x, y in dots}):
        rows = [pixels[cy * 8 + i][cx * 8:cx * 8 + 8] for i in range(8)]
        if rows[0][0] >> bpp != pal:
            if {v % size for r in rows for v in r} - {paper}:
                raise ValueError(f"{what}: draws over art with another palette in cell {cx},{cy}")
            fill(pixels, (cx * 8, cy * 8, 8, 8), pal * size + paper)
    for (x, y), v in dots.items():
        pixels[y][x] = pal * size + v


def fill(pixels, rect, value):
    x, y, w, h = rect
    for row in pixels[y:y + h]:
        row[x:x + w] = [value] * w


# --- big letters ---

class Art(NamedTuple):
    font: str
    pal: int
    ramp: tuple         # face colours, top to bottom
    rings: tuple        # (colour, radius) round the face, the widest first
    drop: int = 0       # pixels every ring also reaches down, for a solid look
    letters: bool = False   # one ramp colour per letter instead of per row


ARTS = {
    "logo": Art("LilitaOne-Regular.ttf", 2, (2, 2, 3, 4, 5, 6, 7, 7, 9, 9, 9, 9), ((1, 6), (2, 5), (15, 3), (1, 1)), 3),
    "backdrop": Art("LilitaOne-Regular.ttf", 2, (4, 4, 5, 6, 7, 7, 7, 7), ((3, 3), (15, 2), (2, 1)), 1),
    "clear": Art("LilitaOne-Regular.ttf", 7, tuple(range(7, 15)), (), letters=True),
}


def letters(text, name, size):
    """-> [set of (x, y) per character], y from the top of the ink, all without smoothing"""
    from PIL import Image, ImageDraw, ImageFont     # only the art needs Pillow
    face = ImageFont.truetype(str(FONTS / name), size)
    out = []
    for i, char in enumerate(text):
        if char == " ":
            continue
        image = Image.new("1", (int(face.getlength(text)) + size * 2, size * 2))
        pen = ImageDraw.Draw(image)
        pen.fontmode = "1"
        pen.text((size // 2 + round(face.getlength(text[:i])), size // 4), char, font=face, fill=1)
        data = image.load()
        out.append({(x, y) for y in range(image.height) for x in range(image.width) if data[x, y]})
    left = min(x for s in out for x, _ in s)
    top = min(y for s in out for _, y in s)
    return [{(x - left, y - top) for x, y in s} for s in out]


def extent(dots):
    return max(x for x, _ in dots) + 1, max(y for _, y in dots) + 1


def art(text, style, w, h):
    """The biggest size of text that fits w x h, rings included -> {(x, y): colour}, centred in w x h."""
    ring = max((r for _, r in style.rings), default=0)
    from PIL import ImageFont
    for size in range(h * 2, 6, -1):
        left, top, right, bottom = ImageFont.truetype(str(FONTS / style.font), size).getbbox(text)
        if right - left + 2 * ring > w + 6 or bottom - top + 2 * ring + style.drop > h + 6:
            continue            # far too big: don't draw it
        parts = letters(text, style.font, size)
        wide, high = extent(set().union(*parts))
        if wide + 2 * ring <= w and high + 2 * ring + style.drop <= h:
            break
    else:
        raise ValueError(f"{text!r} doesn't fit {w} x {h}")
    dx, dy = (w - wide) // 2, (h - high - style.drop) // 2
    face = {(x + dx, y + dy) for s in parts for x, y in s}
    out = {}
    for colour, radius in style.rings:
        disc = [(a, b) for a in range(-radius, radius + 1) for b in range(-radius, radius + 1)
                if a * a + b * b <= radius * radius + 1]
        for a, b in set(disc) | {(a, b + d) for a, b in disc for d in range(1, style.drop + 1)}:
            out.update(dict.fromkeys(((x + a, y + b) for x, y in face), colour))
    for i, s in enumerate(parts):
        for x, y in s:
            out[x + dx, y + dy] = style.ramp[i % len(style.ramp) if style.letters else y * len(style.ramp) // high]
    return out


def main():
    style = STYLES[sys.argv[1]]
    for text in sys.argv[2:]:
        print(width(text, style), text)


if __name__ == "__main__":
    main()
