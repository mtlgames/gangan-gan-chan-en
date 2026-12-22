#!/usr/bin/env python3
"""Tiles and tilemaps <-> pixels: the codec under the picture files (what each picture is: tools/pictures.py).

Pixels are lists of rows. A pixel value is palette * colours + index (colours = 16 at 4bpp, 4 at 2bpp), so one indexed
PNG holds the tile data and the palette choice of every cell, and shows the game's own colours.
"""
from functools import lru_cache

BLANK = -1      # pixel of a cell whose tile isn't in the sheet


@lru_cache(maxsize=None)
def decode_tile(data, bpp):
    """SNES planar tile (8 * bpp bytes) -> 8 rows of 8 indices."""
    return tuple(tuple(sum((data[plane // 2 * 16 + y * 2 + plane % 2] >> 7 - x & 1) << plane for plane in range(bpp))
                       for x in range(8)) for y in range(8))


@lru_cache(maxsize=None)
def encode_tile(rows, bpp):
    out = bytearray(8 * bpp)
    for y, row in enumerate(rows):
        for x, index in enumerate(row):
            if not 0 <= index < 1 << bpp:
                raise ValueError(f"colour {index} in a {bpp}bpp tile")
            for plane in range(bpp):
                out[plane // 2 * 16 + y * 2 + plane % 2] |= (index >> plane & 1) << 7 - x
    return bytes(out)


def decode_sheet(data, bpp):
    size = 8 * bpp
    if len(data) % size:
        raise ValueError(f"{len(data):X} bytes isn't a whole number of tiles")
    return [decode_tile(data[i:i + size], bpp) for i in range(0, len(data), size)]


def encode_sheet(tiles, bpp):
    return b"".join(encode_tile(t, bpp) for t in tiles)


def flip(tile, h, v):
    rows = tile[::-1] if v else tile
    return tuple(r[::-1] for r in rows) if h else tuple(rows)


class Entry:
    """One map word, vhopppcc cccccccc."""
    __slots__ = ("tile", "pal", "prio", "h", "v")

    def __init__(self, tile, pal, prio=0, h=0, v=0):
        self.tile, self.pal, self.prio, self.h, self.v = tile, pal, prio, h, v

    @classmethod
    def unpack(cls, word):
        return cls(word & 0x3FF, word >> 10 & 7, word >> 13 & 1, word >> 14 & 1, word >> 15)

    def pack(self):
        if not (0 <= self.tile < 0x400 and 0 <= self.pal < 8):
            raise ValueError(f"tile {self.tile:X}, palette {self.pal} don't fit a map word")
        return self.tile | self.pal << 10 | self.prio << 13 | self.h << 14 | self.v << 15


def colours(rom, sources, bpp):
    """RGB list for a PNG: sources = {palette number: file offset of its BGR555 colours}. The rest is grey."""
    size = 1 << bpp
    out = []
    for pal in range(8):
        for i in range(size):
            if pal in sources and i:
                at = sources[pal] + i * 2
                word = rom[at] | rom[at + 1] << 8
                out.append(tuple((word >> s & 31) * 255 // 31 for s in (0, 5, 10)))
            else:
                out.append((64, 64, 64) if i == 0 else (i * 255 // size,) * 3)
    return out


def blit(pixels, x, y, tile, pal, bpp):
    for dy in range(8):
        for dx in range(8):
            pixels[y + dy][x + dx] = BLANK if tile is None else (pal << bpp) + tile[dy][dx]


def cell(pixels, cx, cy, bpp):
    """The 8x8 cell at (cx, cy) -> (palette, tile). Raises if it mixes palettes."""
    rows = [row[cx * 8:cx * 8 + 8] for row in pixels[cy * 8:cy * 8 + 8]]
    if any(v == BLANK for r in rows for v in r):
        raise ValueError(f"cell {cx},{cy}: its tile isn't in the sheet")
    pals = {v >> bpp for r in rows for v in r}
    if len(pals) != 1:
        raise ValueError(f"cell {cx},{cy} mixes palettes {sorted(pals)}: one 8x8 cell can use only one")
    mask = (1 << bpp) - 1
    return pals.pop(), tuple(tuple(v & mask for v in r) for r in rows)
