"""Phase 4: parts -> pictures and lines -> parts gives the original bytes, and every Japanese row and tile is covered.

The emulator side (the pictures are what the game shows) is tools/debug/picture_check.py.
"""
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import canvas  # noqa: E402
import extract  # noqa: E402
import parts  # noqa: E402
from pictures import NEIGHBOURS, PICTURES, cells, decode, encode, tile_users  # noqa: E402

SHEETS = {p.sheet: p.bpp for p in PICTURES.values()}
MAPPED = [n for n, p in PICTURES.items() if p.map]
# Drawn areas (x, y, w, h) outside the lines, in pictures that hold text on an empty background.
KEEP = {
    "pw_card": [(0, 41, 96, 23)],                               # password slots
    "area": [(7, 31, 30, 13)],                                  # d-pad
    "password_help": [(12, 8, 33, 15), (19, 26, 18, 28)],       # d-pads
    "pause": [(0, 96, 56, 16)],                                 # colours and arrow
}
CORNERS = [(0, 0, 6, 6), (138, 0, 6, 6), (0, 90, 6, 6), (138, 90, 6, 6)]    # the password panel's frame
KEEP["password_help"] += CORNERS
KEEP["password_wrong"] = CORNERS
ON_ART = {"logo", "tagline", "backdrop", "howto_steps", "howto_buttons", "bubble"}      # text on a drawn background
# Tiles with a drawing that no known map shows: how many, and what they are (all looked at, none Japanese).
LEFTOVER = {
    "backdrop_sheet": (410, "photos and frames of the cards, placed by code"),
    "password_sheet": (1, "small square"),
    "howto_sheet": (16, "panels and a key, placed by code"),
    "bubble_sheet": (33, "pieces of the girl"),
    "story_sheet": (1, "stray strokes"),
    "secret_sprites": (12, "three password slots, sprites"),
}


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module")
def original(rom):
    return parts.unpack(rom)


@pytest.fixture(scope="module")
def lines():
    return extract.read_lines()


@pytest.fixture(scope="module")
def survey():
    """{id: whole table line} of docs/re/graphics.md"""
    text = (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8")
    table = text[text.index("| Id | Screen |"):text.index("Exact extents")]
    return {ln.split("|")[1].strip(): ln for ln in table.splitlines()[2:] if ln.startswith("|")}


# --- roundtrip ---

@pytest.mark.parametrize("sheet", SHEETS)
def test_sheet_roundtrip(original, sheet):
    data, bpp = original[sheet], SHEETS[sheet]
    assert canvas.encode_sheet(canvas.decode_sheet(data, bpp), bpp) == data


def test_map_word_roundtrip():
    assert all(canvas.Entry.unpack(w).pack() == w for w in range(0x10000))


def test_png_files_roundtrip_to_the_original_rom(rom, original, tmp_path):
    for name in PICTURES:
        extract.to_image(rom, name, decode(original, name)).save(tmp_path / f"{name}.png")
    edits = extract.load_edits(rom, tmp_path)
    assert set(SHEETS) <= set(edits)
    assert parts.repack(rom, original | edits) == rom


def redraw_all_maps(rom, part_set):
    """Every cell of every map as pixels, also outside the pictures."""
    out = {}
    for sheet, bpp in SHEETS.items():
        tiles = canvas.decode_sheet(part_set[sheet], bpp)
        for (m, base, size) in {(p.map, p.base, p.entry) for p in PICTURES.values() if p.sheet == sheet and p.map}:
            data = part_set[m]
            for at in range(0, len(data), size):
                e = canvas.Entry.unpack(int.from_bytes(data[at:at + size], "little"))
                inside = 0 <= e.tile - base < len(tiles)
                out[m, at] = (e.pal, canvas.flip(tiles[e.tile - base], e.h, e.v) if inside else e.tile)
        for tile in {t for t, who in tile_users(rom, part_set, sheet).items() if any(isinstance(m, int) for m, _ in who)}:
            out[sheet, "neighbour", tile] = tiles[tile]
    return out


def test_every_cell_encoded_again_shows_the_same(rom, original):
    pixels = {name: decode(original, name) for name in PICTURES}
    new = original | encode(rom, original, pixels, everything=True)
    assert any(new[p] != original[p] for p in SHEETS)          # tiles really were renumbered
    assert {name: decode(new, name) for name in PICTURES} == pixels
    before, after = redraw_all_maps(rom, original), redraw_all_maps(rom, new)
    assert [k for k in before if before[k] != after[k]] == []


@pytest.mark.parametrize("name", PICTURES)
def test_an_edit_changes_only_its_picture(rom, original, lines, name):
    """Blank out its lines (all: the backdrop's logos share tiles): only that shows, in every map and picture."""
    pixels, size = decode(original, name), 1 << PICTURES[name].bpp
    for ln in lines:
        if ln.picture == name:
            for y in range(ln.y, ln.y + ln.h):
                for x in range(ln.x, ln.x + ln.w):
                    pixels[y][x] = pixels[y][x] // size * size
    new = original | encode(rom, original, {name: pixels})
    assert decode(new, name) == pixels and new != original
    for other in PICTURES:
        if other != name:
            assert decode(new, other) == decode(original, other), other
    ours = {(PICTURES[name].map, p) for c in cells(original, PICTURES[name]) for p in c.where}
    before, after = redraw_all_maps(rom, original), redraw_all_maps(rom, new)
    assert {k for k in before if before[k] != after[k]} <= ours


def test_too_many_tiles_is_an_error(rom, original):
    rng = random.Random(1)
    noise = [[v & ~15 | rng.randrange(16) for v in row] for row in decode(original, "password_wrong")]
    with pytest.raises(ValueError, match="has room for"):
        encode(rom, original, {"password_wrong": noise})


def test_two_palettes_in_a_cell_is_an_error(rom, original):
    pixels = decode(original, "story")
    pixels[0][0] ^= 0x10
    with pytest.raises(ValueError, match="mixes palettes"):
        encode(rom, original, {"story": pixels})


def test_a_png_that_lost_its_palette_is_refused(rom, original, tmp_path):
    extract.to_image(rom, "area", decode(original, "area")).convert("RGB").save(tmp_path / "area.png")
    with pytest.raises(ValueError, match="indexed"):
        extract.load_edits(rom, tmp_path)


# --- coverage ---

def test_every_survey_row_has_pictures_and_lines(survey, lines):
    assert len(survey) == 16
    assert {r for p in PICTURES.values() for r in p.rows} == set(survey)
    assert {ln.row for ln in lines} == set(survey)
    assert {ln.picture for ln in lines} == set(PICTURES)
    assert all(ln.row in PICTURES[ln.picture].rows for ln in lines)


def test_every_part_is_in_a_picture():
    placing = {"story_lines", "secret_oam"}         # where the lines go, not what they look like
    assert {p.sheet for p in PICTURES.values()} | {PICTURES[n].map for n in MAPPED} | placing == set(parts.PARTS)


def test_lines_say_what_the_survey_says(lines):
    text = (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8")
    flat = re.sub(r"\s", "", text)
    assert [ln.id for ln in lines if re.sub(r"\s", "", ln.jp) not in flat] == []


def test_line_ids_and_boxes(lines, original):
    assert len({ln.id for ln in lines}) == len(lines)
    for ln in lines:
        w, h = PICTURES[ln.picture].crop[2] * 8, PICTURES[ln.picture].crop[3] * 8
        assert ln.jp and 0 <= ln.x < ln.x + ln.w <= w and 0 <= ln.y < ln.y + ln.h <= h, ln.id
        for other in lines:
            if other.picture == ln.picture and other.id > ln.id:
                assert ln.x + ln.w <= other.x or other.x + other.w <= ln.x or ln.y + ln.h <= other.y \
                    or other.y + other.h <= ln.y, f"{ln.id} and {other.id} overlap"


@pytest.mark.parametrize("name", [n for n in PICTURES if n not in ON_ART])
def test_no_ink_outside_the_lines(original, lines, name):
    pixels, size = decode(original, name), 1 << PICTURES[name].bpp
    boxes = [(ln.x, ln.y, ln.w, ln.h) for ln in lines if ln.picture == name]
    ink = {(x, y) for y, row in enumerate(pixels) for x, v in enumerate(row) if v % size}
    for x, y, w, h in boxes:
        assert any((a, b) in ink for a in range(x, x + w) for b in range(y, y + h))
    left = {(a, b) for a, b in ink
            if not any(x <= a < x + w and y <= b < y + h for x, y, w, h in boxes + KEEP.get(name, []))}
    assert left == set()


@pytest.mark.parametrize("sheet", SHEETS)
def test_no_unexplained_tiles(rom, original, sheet):
    tiles = canvas.decode_sheet(original[sheet], SHEETS[sheet])
    shown = set(tile_users(rom, original, sheet))
    for p in PICTURES.values():
        if p.sheet == sheet and not p.map:
            shown |= {c.tile for c in cells(original, p)}
    left = [i for i, t in enumerate(tiles) if i not in shown and len({v for r in t for v in r}) > 1]
    assert len(left) == LEFTOVER.get(sheet, (0,))[0]


def test_neighbours_name_real_sheets():
    assert set(NEIGHBOURS) <= set(SHEETS)
