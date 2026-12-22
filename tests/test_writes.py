"""The English build writes nothing it shouldn't: the ROM is compared byte by byte, then picture by picture."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]
import batches  # noqa: E402
import build  # noqa: E402
import canvas  # noqa: E402
import extract  # noqa: E402
import lz  # noqa: E402
import parts  # noqa: E402
import pictures  # noqa: E402
import romdiff  # noqa: E402
from test_extract import SHEETS, redraw_all_maps  # noqa: E402

LZ = [name for name, part in parts.PARTS.items() if part.group]


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module")
def built(rom, tmp_path_factory):
    """(English ROM, its write log)"""
    writes = []
    image = build.build(tmp_path_factory.mktemp("writes") / "out.sfc", writes=writes).read_bytes()
    return image, writes


@pytest.fixture(scope="module")
def allowed():
    out = []
    for ln in (ROOT / "tools" / "allowed_ranges.txt").read_text(encoding="utf-8").splitlines():
        if ln and not ln.startswith("#"):
            lo, _, hi = ln.split()[0].partition("-")
            out.append(range(int(lo, 16), int(hi or lo, 16) + 1))
    return out


@pytest.fixture(scope="module")
def shown(rom, built):
    """(original parts, English parts read back out of the built ROM the way the game finds them)"""
    image, new = built[0], {}
    for name, part in parts.PARTS.items():
        if part.group:
            for places in parts.pointer_bytes(rom, name):
                addr = int.from_bytes(bytes(image[p] for p in places), "little")
                data = lz.decompress(image, addr, part.size)[0]
                assert new.setdefault(name, data) == data, f"{name}: two pointers, two blocks"
        else:
            addr, size = part.addr, part.size
            if part.record:
                r = lz.offset(part.record)
                addr = image[r] << 16 | image[r + 2] | image[r + 3] << 8
                size = image[r + 6] | image[r + 7] << 8
            new[name] = image[lz.offset(addr):lz.offset(addr) + size]
    return parts.unpack(rom), new


def test_only_allowed_bytes_changed(rom, built, allowed):
    errors, changed = romdiff.check(rom, built[0], allowed, [])
    assert errors == [] and changed > 0


def test_every_change_is_a_logged_write(rom, built):
    """Also: each write replaced the bytes it expected, none was overwritten, no two overlap."""
    image, writes = built
    assert writes and romdiff.check(rom, image, [], writes)[0] == []


def test_the_rom_holds_every_part_that_was_put_in(rom, shown):
    original, new = shown
    assert new == original | extract.load_edits(rom)


def test_japanese_pictures_and_all_other_cells_are_untouched(rom, shown):
    """Every cell of every map, and the maps of other screens that use the same tiles."""
    original, new = shown
    english = {f.stem for f in extract.GFX.glob("*.png")}
    kept = {name for name in pictures.PICTURES
            if all(ln.id in batches.kept() for ln in extract.read_lines() if ln.picture == name)}
    assert english | kept == set(pictures.PICTURES) and not english & kept
    for name in pictures.PICTURES:
        assert (pictures.decode(new, name) == pictures.decode(original, name)) == (name in kept), name
    ours = {place for name in english for c in pictures.cells(original, pictures.PICTURES[name]) for place in c.where}
    before, after = redraw_all_maps(rom, original), redraw_all_maps(rom, new)
    assert before.keys() == after.keys()
    assert {k for k in before if before[k] != after[k]} <= ours


def test_tiles_placed_by_code_are_untouched(rom, shown):
    """Drawn tiles that no known map shows (test_extract.LEFTOVER): sprites and stamps, found by number."""
    original, new = shown
    for sheet, bpp in SHEETS.items():
        old, now = canvas.decode_sheet(original[sheet], bpp), canvas.decode_sheet(new[sheet], bpp)
        users = set(pictures.tile_users(rom, original, sheet))
        for p in pictures.PICTURES.values():
            if p.sheet == sheet and not p.map:
                users |= {c.tile for c in pictures.cells(original, p)}
        spare = set(pictures.SPARE.get(sheet, ()))
        assert [i for i, tile in enumerate(old) if i not in users | spare and now[i] != tile] == [], sheet


def test_moved_blocks_leave_no_reader_behind(rom, built):
    """No other full pointer to a moved block's old place, in either bank half ($8C and $0C are the same ROM)."""
    image, writes = built
    moved = {by.removesuffix(" old place") for _, _, _, by in writes if by.endswith(" old place")}
    assert moved and moved <= set(LZ)
    left = []
    for name in moved:
        addr = parts.PARTS[name].addr
        known = {places[0] for places in parts.pointer_bytes(rom, name)}
        for start in (addr, addr & 0x7FFFFF):
            for shape in (start.to_bytes(3, "little"), start.to_bytes(3, "big")):
                at = rom.find(shape)
                while at >= 0:
                    if at not in known and at + 2 not in known:
                        left.append(f"{name}: {at:X}")
                    at = rom.find(shape, at + 1)
    assert left == []


def test_a_stray_write_is_caught(rom, built, allowed):
    """The gate itself: one flipped byte outside the ranges fails both comparisons."""
    image, writes = bytearray(built[0]), built[1]
    image[0x011A85] ^= 1        # secret_oam
    assert romdiff.check(rom, bytes(image), allowed, [])[0] and romdiff.check(rom, bytes(image), [], writes)[0]
    image = bytearray(built[0])
    image[0x0DC000] ^= 1        # inside an allowed range, but not what was written
    assert romdiff.check(rom, bytes(image), [], writes)[0]
