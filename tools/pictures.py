#!/usr/bin/env python3
"""The pictures that hold Japanese: parts of the ROM <-> pixels, both ways (survey: docs/re/graphics.md).

A picture is a crop of a screen as the game shows it, put together from a tile sheet and a tilemap (tools/parts.py), or
from a sheet alone when code places the tiles in order. decode() gives its pixels (values: tools/canvas.py), encode()
puts edited pixels back: cells that didn't change keep their bytes, changed cells of a mapped picture get tiles that no
unchanged cell needs, then the SPARE ones. Only the pause sheet can get longer. Files: tools/extract.py.
"""
from collections import Counter
from typing import NamedTuple

import canvas
import lz
from canvas import Entry


class Picture(NamedTuple):
    rows: tuple         # survey ids it shows
    sheet: str
    crop: tuple         # x, y, w, h in cells
    palettes: dict      # palette number: CPU address of its colours
    map: str = ""       # "" = no map: cells are tiles in order
    at: int = 0         # first byte of the map page
    base: int = 0       # map entry of the sheet's first tile
    bpp: int = 4
    entry: int = 2      # bytes per map cell; 1 = low byte only: no flips, always tile_pal
    copies: int = 1     # identical map pages, 0x1000 bytes apart
    twin: str = ""      # second map with the same pages, except the last: that has 3x3 blocks the game stamps on the screen
    tile_pal: int = 0   # palette of a picture whose map has none
    pitch: int = 32     # tiles per row of the map, or of a sheet without one
    blank: int = -1     # map tile number of an empty tile outside the sheet


CARD = dict(crop=(0, 0, 12, 10), pitch=12, tile_pal=4)
PASSWORD = dict(sheet="password_sheet", map="password_map", palettes={
    2: 0x8CA040, 3: 0x8CA060, 4: 0x8CA100, 5: 0x8CA080, 6: 0x8CA0A0, 7: 0x8CA0C0})
HOWTO = dict(rows=("howto",), sheet="howto_sheet", map="howto_map", copies=8, twin="howto_map2", palettes={
    2: 0x97E8CA, 3: 0x97E76A, 4: 0x97E78A, 5: 0x97E7AA, 6: 0x97E7CA, 7: 0x97E7EA})

PICTURES = {
    "logo": Picture(("logo",), "logo_sheet", (1, 5, 30, 8), {2: 0x8DBC40}, "logo_map", entry=1, tile_pal=2),
    "tagline": Picture(("tagline",), "logo_sheet", (6, 0, 20, 2), {4: 0x8DBC80}, "tagline_map"),
    "backdrop": Picture(("logo-bg",), "backdrop_sheet", (0, 0, 32, 32), {2: 0x8EEE40, 3: 0x8EEE60}, "backdrop_map",
                        base=0x80),
    "hint_0": Picture(("hint-0",), "hint_0", palettes={4: 0x8EEE80}, **CARD),
    "hint_1": Picture(("hint-1",), "hint_1", palettes={4: 0x8EEE80}, **CARD),
    "hint_2": Picture(("hint-2",), "hint_2", palettes={4: 0x8EEE80}, **CARD),
    "hint_3": Picture(("hint-3",), "hint_3", palettes={4: 0x8EEE80}, **CARD),
    "pw_card": Picture(("pw-card",), "pw_card", palettes={4: 0x8EEE80}, **CARD),
    "area": Picture(("area",), "area", palettes={4: 0x8EEF00}, **CARD),
    "password_help": Picture(("pw-help",), crop=(2, 14, 18, 12), **PASSWORD),
    "password_wrong": Picture(("pw-wrong",), crop=(2, 14, 18, 12), at=0x800, **PASSWORD),
    "pause": Picture(("pause",), "pause_sheet", (13, 2, 18, 14), {p: 0x8CB610 + (p - 4) * 8 for p in range(4, 8)},
                     "pause_map", base=0xC0, bpp=2, blank=0x80),
    "howto_steps": Picture(crop=(16, 1, 16, 25), **HOWTO),
    "howto_buttons": Picture(crop=(2, 20, 11, 7), **HOWTO),
    "bubble": Picture(("bubble",), "bubble_sheet", (3, 14, 14, 10), {2: 0x8CEEF4, 3: 0x8CEF14}, "bubble_map"),
    "story": Picture(("story",), "story_sheet", (0, 0, 32, 26), {5: 0x9BBFE0}, "story_map"),
    "secret": Picture(("secret",), "secret_sprites", (6, 0, 8, 2), {4: 0x84A080}, pitch=16, tile_pal=4),
}

# Other maps in the ROM that show tiles of a sheet: address, cells, base, compressed? Their tiles must stay.
NEIGHBOURS = {
    "story_sheet": [(0x87C800, 14 * 32, 0, False)],     # finale: the bed picture and END
    "howto_sheet": [(0x99B784, 0x4000, 0, True)],       # the Endless stage
}


# Tiles no screen shows, for pictures that need more room than the Japanese gave back: empty tiles inside a sheet, or video
# memory behind a sheet that can grow (parts.Part.most). Checked on dumps of all 89 scenes: docs/re/graphics.md.
SPARE = {
    "logo_sheet": range(219, 224),
    "password_sheet": range(208, 256),
    "bubble_sheet": range(429, 440),
    "story_sheet": range(376, 384),
    "pause_sheet": range(128, 192),
}


class Cell(NamedTuple):
    x: int              # in the picture
    y: int
    tile: int           # in the sheet; may be out of range (blank cells that use another sheet's tile)
    entry: Entry
    where: tuple        # (map, offset in it), one per copy; () without a map


def stamped(parts, pic):
    """{map word: its places in the twin's last page}, for words that stand for one cell of the panel only."""
    if not pic.twin:
        return {}
    page = parts[pic.map][:0x1000]
    count = Counter(page[i:i + 2] for i in range(0, 0x1000, 2))
    places = {}
    for at in range((pic.copies - 1) * 0x1000, pic.copies * 0x1000, 2):
        word = bytes(parts[pic.twin][at:at + 2])
        if count[word] == 1:
            places[word] = places.get(word, ()) + ((pic.twin, at),)
    return places


def cells(parts, pic):
    x0, y0, w, h = pic.crop
    out, stamps = [], stamped(parts, pic)
    for y in range(h):
        for x in range(w):
            index = (y0 + y) * pic.pitch + x0 + x
            if not pic.map:
                out.append(Cell(x, y, index, Entry(index, pic.tile_pal), ()))
                continue
            pages = [(m, pic.at + 0x1000 * c) for m, n in ((pic.map, pic.copies), (pic.twin, pic.copies - 1)) if m
                     for c in range(n)]
            where = tuple((m, page + index * pic.entry) for m, page in pages)
            words = {bytes(parts[m][p:p + pic.entry]) for m, p in where}
            if len(words) != 1:
                raise ValueError(f"{pic.map}: the copies differ at {where[0][1]:X}")
            word = words.pop()
            entry = Entry.unpack(int.from_bytes(word, "little"))
            if pic.entry == 1:
                entry.pal = pic.tile_pal
            out.append(Cell(x, y, entry.tile - pic.base, entry, where + stamps.get(word, ())))
    return out


EMPTY = ((0,) * 8,) * 8


def decode(parts, name):
    pic = PICTURES[name]
    tiles = canvas.decode_sheet(parts[pic.sheet], pic.bpp)
    pixels = [[0] * (pic.crop[2] * 8) for _ in range(pic.crop[3] * 8)]
    for c in cells(parts, pic):
        tile = canvas.flip(tiles[c.tile], c.entry.h, c.entry.v) if 0 <= c.tile < len(tiles) else None
        if pic.map and c.entry.tile == pic.blank:
            tile = EMPTY
        canvas.blit(pixels, c.x * 8, c.y * 8, tile, c.entry.pal, pic.bpp)
    return pixels


def maps_on(sheet):
    """{(map part, first tile's map entry, bytes per cell)}"""
    return {(m, p.base, p.entry) for p in PICTURES.values() if p.sheet == sheet for m in (p.map, p.twin) if m}


def tile_users(rom, parts, sheet):
    """{tile: set of places that show it}: every cell of every map on this sheet, not only the pictures' crops."""
    users = {}
    for map_name, base, size in maps_on(sheet):
        data = parts[map_name]
        for at in range(0, len(data), size):
            tile = Entry.unpack(int.from_bytes(data[at:at + size], "little")).tile - base
            users.setdefault(tile, set()).add((map_name, at))
    for addr, count, base, packed in NEIGHBOURS.get(sheet, []):
        at = lz.offset(addr)
        data = lz.decompress(rom, addr, count * 2)[0] if packed else rom[at:at + count * 2]
        for i in range(count):
            users.setdefault((data[i * 2] | data[i * 2 + 1] << 8 & 0x300) - base, set()).add((addr, i))
    return users


def encode(rom, parts, edits, everything=False):
    """{picture: pixels} -> {part: new bytes}. everything = redo all cells, changed or not (tests)."""
    out = {}
    for sheet in dict.fromkeys(PICTURES[name].sheet for name in edits):
        names = [n for n in edits if PICTURES[n].sheet == sheet]
        bpp = PICTURES[names[0]].bpp
        tiles = canvas.decode_sheet(parts[sheet], bpp)
        maps = {m: bytearray(parts[m]) for n in names for m in (PICTURES[n].map, PICTURES[n].twin) if m}
        todo = []       # (picture, cell, palette, tile pixels)
        for name in names:
            pic, old, new = PICTURES[name], decode(parts, name), edits[name]
            if [len(r) for r in new] != [len(r) for r in old]:
                raise ValueError(f"{name}: must stay {len(old[0])} x {len(old)} pixels")
            for c in cells(parts, pic):
                def part_of(px, c=c):
                    return [r[c.x * 8:c.x * 8 + 8] for r in px[c.y * 8:c.y * 8 + 8]]
                if part_of(new) == part_of(old) and not everything:
                    continue
                try:
                    pal, tile = canvas.cell(new, c.x, c.y, bpp)
                except ValueError as e:
                    raise ValueError(f"{name}: {e}") from None
                if pic.map and pic.entry == 2:
                    todo.append((pic, c, pal, tile))
                elif pal != pic.tile_pal:
                    raise ValueError(f"{name}: cell {c.x},{c.y} must keep palette {pic.tile_pal}")
                elif pic.map:
                    todo.append((pic, c, pal, tile))
                else:
                    tiles[c.tile] = tile

        redone = {place for _, c, _, _ in todo for place in c.where}
        users = tile_users(rom, parts, sheet)
        free = sorted(t for t, who in users.items() if who <= redone and 0 <= t < len(tiles))
        known = {}      # tile pixels: (number, h, v), of tiles that stay
        for number, tile in enumerate(tiles):
            if number in users and number not in free:
                known.setdefault(tile, (number, 0, 0))
        free += [t for t in SPARE.get(sheet, ()) if t not in users and (t >= len(tiles) or tiles[t] == EMPTY)]
        blank = PICTURES[names[0]].blank
        if blank >= 0:
            known[EMPTY] = (blank - PICTURES[names[0]].base, 0, 0)
        budget, short = len(free), 0
        for pic, c, pal, tile in todo:
            flips = [(0, 0), (1, 0), (0, 1), (1, 1)] if pic.entry == 2 else [(0, 0)]
            for h, v in flips:
                found = known.get(canvas.flip(tile, h, v))
                if found:
                    number = found[0]
                    break
            else:
                if not free:
                    short += 1
                    known[tile] = (0, 0, 0)
                    continue
                number, h, v = free.pop(0), 0, 0
                tiles += [EMPTY] * (number + 1 - len(tiles))
                tiles[number] = tile
                known[tile] = (number, 0, 0)
            word = Entry(number + pic.base, pal if pic.entry == 2 else 0, c.entry.prio, h, v).pack()
            for m, p in c.where:
                maps[m][p:p + pic.entry] = word.to_bytes(2, "little")[:pic.entry]
        if short:
            raise ValueError(f"{', '.join(names)}: needs {budget + short} different tiles, {sheet} has room for {budget}")
        out[sheet] = canvas.encode_sheet(tiles, bpp)
        out |= {m: bytes(data) for m, data in maps.items()}
    return out
