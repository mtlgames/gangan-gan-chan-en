"""Phase 5: text into pictures. The emulator side (every box seen in the game) is tools/box_check.py."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import extract  # noqa: E402
import lettering  # noqa: E402
import lz  # noqa: E402
import parts  # noqa: E402
import pictures  # noqa: E402
import redraw  # noqa: E402
from lettering import ARTS, STYLES, Box  # noqa: E402


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module")
def original(rom):
    return parts.unpack(rom)


@pytest.fixture(scope="module")
def marker(rom):
    return redraw.marker_pictures(rom)


@pytest.fixture(scope="module")
def torture(rom, original):
    return original | pictures.encode(rom, original, redraw.torture_pictures(rom))


GROUPS = redraw.read_groups()


# --- lettering ---

@pytest.mark.parametrize("name", ["6x13", "6x13B", "5x7"])
def test_fonts_have_every_letter_and_no_two_alike(name):
    glyphs = lettering.font(name).glyphs
    used = [chr(c) for c in range(0x21, 0x7F)] + ["\u2665", "\u2026"]
    assert [c for c in used if c not in glyphs or not glyphs[c].ink] == []
    assert len({glyphs[c].ink for c in used}) == len(used)


def test_width_counts_ink_gaps_and_outline():
    plain = lettering.Style("6x13", 0, 1)
    one = lettering.font("6x13").glyphs["n"].width
    assert lettering.width("n", plain) == one
    assert lettering.width("nn", plain) == 2 * one + 1
    assert lettering.width("n n", plain) == 2 * one + 2 + lettering.SPACE
    assert lettering.width("n", plain._replace(edge=2)) == one + 2
    assert lettering.width("n", plain._replace(shadow=2)) == one + 1


def blank(w=64, h=32, value=0x40):
    return [[value] * w for _ in range(h)]


def test_text_stays_in_its_box():
    px, box = blank(), Box(8, 8, 48, 16)
    lettering.draw(px, ["Jumpy"], box, STYLES["card"])
    ink = [(x, y) for y, row in enumerate(px) for x, v in enumerate(row) if v != 0x40]
    assert ink and all(8 <= x < 56 and 8 <= y < 24 for x, y in ink)


def test_a_heart_can_have_its_own_colour():
    px = blank()
    letters = lettering.draw(px, ["Hi♥"], Box(8, 8, 48, 16), STYLES["password_wrong"])
    colour = {v: [(x, y) for y, row in enumerate(px) for x, w in enumerate(row) if w == v] for v in (0x4E, 0x4F)}
    assert set(colour[0x4F]) == letters
    assert len(colour[0x4E]) == len(lettering.font("6x13").glyphs["♥"].ink)
    assert min(x for x, _ in colour[0x4E]) > max(x for x, _ in letters)


@pytest.mark.parametrize("lines, message", [(["far too wide for this box"], "px wide"), (["a", "b"], "the box holds"),
                                            (["\u3042"], "has no")])
def test_text_that_does_not_fit_is_an_error(lines, message):
    with pytest.raises(ValueError, match=message):
        lettering.draw(blank(), lines, Box(8, 8, 48, 16), STYLES["card"])


def test_drawing_over_other_art_is_an_error():
    px = blank()
    px[12] = [0x55] * 64                # palette 5, not paper
    for y in range(8, 16):
        px[y] = [v if v == 0x55 else 0x50 for v in px[y]]
    with pytest.raises(ValueError, match="over art"):
        lettering.draw(px, ["Hi"], Box(8, 8, 48, 16), STYLES["card"])


# --- boxes ---

def test_every_line_is_in_one_box():
    ids = [i for g in GROUPS for i in g.lines]
    assert sorted(ids) == sorted(ln.id for ln in extract.read_lines())


def test_boxes_are_sound():
    lines = {ln.id: ln for ln in extract.read_lines()}
    scenes = {ln.split("\t")[0] for ln in (ROOT / "tools" / "debug" / "scenes.tsv").read_text(encoding="utf-8").splitlines()}
    for g in GROUPS:
        crop = pictures.PICTURES[g.picture].crop
        assert {lines[i].picture for i in g.lines} == {g.picture}, g.name
        assert g.style in STYLES or g.style in ARTS, g.name
        assert g.scene in scenes and int(g.line_max) == g.box.w, g.name
        assert g.box.x + g.box.w <= crop[2] * 8 and g.box.y + g.box.h <= crop[3] * 8, g.name


def test_english_cells():
    group = next(g for g in GROUPS if g.name == "hint-2")
    line = extract.read_lines()[0]

    def text(*cells):
        return redraw.english(group, {i: line._replace(en=en) for i, en in zip(group.lines, cells)})
    assert text("One", "", "Three") is None
    assert text("One\\nTwo", "-", "Three") == ["One", "Two", "Three"]


# --- into the ROM ---

def test_marker_redraws_every_picture(rom, original, marker):
    assert set(marker) == set(pictures.PICTURES)
    new = original | pictures.encode(rom, original, marker)
    assert {n: pictures.decode(new, n) for n in marker} == marker


def test_english_in_lines_tsv_reaches_the_rom(rom, monkeypatch, tmp_path):
    lines = [ln._replace(en="Test!") if ln.picture == "hint_1" else ln._replace(en="") for ln in extract.read_lines()]
    monkeypatch.setattr(extract, "read_lines", lambda: lines)
    drawn = redraw.english_pictures(rom)
    assert list(drawn) == ["hint_1"]
    extract.to_image(rom, "hint_1", drawn["hint_1"]).save(tmp_path / "hint_1.png")
    new = parts.unpack(rom) | extract.load_edits(rom, tmp_path)
    assert pictures.decode(new, "hint_1") == drawn["hint_1"]


def test_the_full_pause_list_makes_its_sheet_grow(rom, original, torture):
    sheet = torture["pause_sheet"]
    assert len(original["pause_sheet"]) < len(sheet) <= parts.PARTS["pause_sheet"].most
    image = parts.repack(rom, torture)
    at = lz.offset(parts.PARTS["pause_sheet"].record)
    source, size = image[at] << 16 | image[at + 2] | image[at + 3] << 8, image[at + 6] | image[at + 7] << 8
    assert source >> 16 in parts.EXTRA_BANKS and size == len(sheet)
    assert image[at + 1] == rom[at + 1] and image[at + 4:at + 6] == rom[at + 4:at + 6]      # flags, place in video memory
    start = parts.ROM_SIZE + ((source >> 16) - parts.EXTRA_BANKS[0]) * 0x8000 + (source & 0x7FFF)
    assert image[start:start + size] == sheet


def test_a_part_without_an_upload_record_cannot_grow(rom, original):
    with pytest.raises(ValueError, match="must stay"):
        parts.repack(rom, original | {"story_sheet": original["story_sheet"] + bytes(32)})


def test_story_stress_text_uses_the_spare_tiles(original, torture):
    first = pictures.SPARE["story_sheet"][0] * 32
    assert original["story_sheet"][first:first + 32] != torture["story_sheet"][first:first + 32]


def test_the_ending_shows_every_line_once_inside_its_screens(rom, original, tmp_path):
    table, row, seen = extract.story_table(), 0, []
    assert len(table) == len(original["story_lines"]) and table[-1] == 0xFF
    for at in range(0, table.index(0xFF), 3):
        assert table[at] >= 1       # the game draws 256 blank rows for a 0
        row += table[at]
        if row != 62:               # the last line, below the last screen, only blanks the rows above it
            assert any(a <= row <= b - 1 for a, b in ((4, 5), (11, 18), (21, 31), (36, 37), (43, 50), (54, 58)))
            seen.append((table[at + 1] | table[at + 2] << 8) // 0x80)
        row += 2
    assert sorted(seen) == list(range(13))
    assert row == 64                # rows the list doesn't write show what the last stage left in memory
    extract.to_image(rom, "story", pictures.decode(original, "story")).save(tmp_path / "story.png")
    assert "story_lines" not in extract.load_edits(rom, tmp_path)       # the Japanese picture keeps the game's order


def test_howto_maps_change_together(rom, original, marker):
    new = original | pictures.encode(rom, original, {n: marker[n] for n in ("howto_steps", "howto_buttons")})
    for page in range(7):
        a, b = page * 0x1000, page * 0x1000 + 0x800
        assert new["howto_map"][a:b] == new["howto_map2"][a:b] != original["howto_map"][a:b]
    # the block the game stamps on the panel at "stage clear": it must be what the panel shows there
    corner = 26 * 64 + 4
    assert original["howto_map2"][0x7000:0x7006] == original["howto_map"][corner:corner + 6]
    assert new["howto_map2"][0x7000:0x7006] == new["howto_map"][corner:corner + 6]
