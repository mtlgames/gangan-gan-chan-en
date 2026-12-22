"""Proof that tools/pictures.py describes the running game: every picture, cell by cell, against video memory.

    python -X utf8 tools/debug/picture_check.py [--keep]

Warps to the scenes that show the pictures (--keep reuses the last dumps), on two ROMs at once:
  work/pictures/original/   the original
  work/pictures/redone/     all mapped pictures taken apart and re-encoded, so their tiles are renumbered: proves encode()
Checks on both:
  1. each picture decoded from the original ROM equals what the game put in video memory, tile pixels and palettes;
  2. no other background cell on those screens shows a tile that encode() may give new pixels.
Exit 0 only when all of it holds. Run it after a change to tools/canvas.py or tools/pictures.py.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import canvas  # noqa: E402
import parts  # noqa: E402
import pictures  # noqa: E402

SRC = next((ROOT / "rom").glob("*.sfc"))
# picture: scene, layer, VRAM word of the sheet, screen map cell of map cell (0, 0) or of the first tile without a map
PLACES = {
    "logo": ("title", 1, 0x4000, 0, 0),
    "tagline": ("title", 1, 0x4000, 0, 3),
    "backdrop": ("card_0", 2, 0x0800, 0, 0),
    "hint_0": ("card_0", 1, 0x3000, 5, 14),
    "hint_1": ("card_1", 1, 0x3000, 5, 14),
    "hint_2": ("card_2", 1, 0x3000, 5, 14),
    "hint_3": ("card_3", 1, 0x3000, 5, 14),
    "pw_card": ("card_pw_0", 1, 0x3000, 5, 14),
    "area": ("area_0", 1, 0x3000, 5, 14),
    "password_help": ("password", 2, 0x1000, 0, 0),
    "password_wrong": ("password_wrong", 2, 0x1000, 32, 0),
    "pause": ("pause", 3, 0x3600, 0, 8),
    "howto_steps": ("howto", 1, 0x0000, 0, 0),
    "howto_buttons": ("howto", 1, 0x0000, 0, 0),
    "bubble": ("bubble", 1, 0x0000, 0, 0),
}
ALSO = [("howto_steps", "howto_clear"), ("howto_buttons", "howto_clear"),       # the game changes map cells in between
        ("tagline", "title_newgame"), ("tagline", "title_other")]              # other menus over the same sheet
STORY = [f"story_{i}" for i in range(1, 7)]


class Dump:
    def __init__(self, folder):
        self.vram = next(folder.glob("*.vram.bin")).read_bytes()
        self.oam = next(folder.glob("*.oam.bin")).read_bytes()
        text = next(folder.glob("*.ppu.txt")).read_text()
        self.layers = []
        for n in range(3):
            info = dict(re.findall(rf"ppu\.layers\[{n}\]\.(\w+)=(\w+)", text))
            self.layers.append((int(info["tilemapAddress"]), int(info["chrAddress"]), 1 + (info["doubleWidth"] == "true"),
                                1 + (info["doubleHeight"] == "true"), 2 if n == 2 else 4))

    def entry(self, layer, x, y):
        at, _, wide, _, _ = self.layers[layer - 1]
        p = (at + (x // 32 + y // 32 * wide) * 0x400 + y % 32 * 32 + x % 32) * 2 & 0xFFFF
        return canvas.Entry.unpack(self.vram[p] | self.vram[p + 1] << 8)

    def tile_word(self, layer, entry):
        _, chr_, _, _, bpp = self.layers[layer - 1]
        return chr_ + entry.tile * bpp * 4 & 0x7FFF

    def cell(self, layer, x, y):
        """(palette, pixels) as the game shows the cell"""
        e, bpp = self.entry(layer, x, y), self.layers[layer - 1][4]
        p = self.tile_word(layer, e) * 2
        return e.pal, canvas.flip(canvas.decode_tile(self.vram[p:p + bpp * 8], bpp), e.h, e.v)

    def every_cell(self):
        for layer, (_, _, wide, high, _) in enumerate(self.layers, 1):
            for y in range(32 * high):
                for x in range(32 * wide):
                    yield layer, x, y


def picture_cells(pixels, bpp):
    for y in range(len(pixels) // 8):
        for x in range(len(pixels[0]) // 8):
            yield x, y, canvas.cell(pixels, x, y, bpp)


def redrawable(rom, original, sheet):
    """Tiles encode() may overwrite if every picture on the sheet is redrawn."""
    ours = {place for p in pictures.PICTURES.values() if p.sheet == sheet for c in pictures.cells(original, p) for place in c.where}
    return {t for t, who in pictures.tile_users(rom, original, sheet).items() if who <= ours} | set(pictures.SPARE.get(sheet, ()))


def check_mapped(rom, original, want, dumps, places=PLACES):
    everywhere = [(name, place) for name, place in places.items()]
    everywhere += [(name, (scene, *places[name][1:])) for name, scene in ALSO if name in places]
    for name, (scene, layer, sheet_word, ox, oy) in everywhere:
        pic, dump = pictures.PICTURES[name], dumps[scene]
        x0, y0 = (pic.crop[0] + ox, pic.crop[1] + oy) if pic.map else (ox, oy)
        bad = [(x, y) for x, y, cell in picture_cells(want[name], pic.bpp) if dump.cell(layer, x0 + x, y0 + y) != cell]
        yield not bad, f"{name}: {len(bad)} cells differ in {scene} {bad[:4]}"
        if not pic.map:
            continue
        mine = {(layer, ox + x, oy + y) for p, (_, _, _, ox, oy) in PLACES.items() if pictures.PICTURES[p].sheet == pic.sheet
                for x in range(pictures.PICTURES[p].crop[0], sum(pictures.PICTURES[p].crop[::2]))
                for y in range(pictures.PICTURES[p].crop[1], sum(pictures.PICTURES[p].crop[1::2]))}
        if pic.copies > 1:      # the screen map is the same page over and over
            mine = {(la, x + dx, y + dy) for la, x, y in mine for dx in (0, 32) for dy in (0, 32)}
        words = {sheet_word + t * pic.bpp * 4 for t in redrawable(rom, original, pic.sheet) if t >= 0}
        other = [c for c in dump.every_cell() if c not in mine and dump.tile_word(c[0], dump.entry(*c)) in words]
        yield not other, f"{name}: {len(other)} other cells of {scene} use its tiles {other[:4]}"


def check_story(want, dumps):
    rows = want["story"]
    for line in range(13):
        cells = [c for _, _, c in picture_cells(rows[line * 16:line * 16 + 16], 4)]
        shown = [s for s in STORY if any(
            all(dumps[s].cell(2, i % 32, y + i // 32) == cell for i, cell in enumerate(cells)) for y in range(63))]
        yield bool(shown), f"story line {line + 1}: not shown by any story scene"


def check_secret(want, dumps):
    dump = dumps["finale_end"]
    shown = set()
    for i in range(128):
        x, y, tile, attr = dump.oam[i * 4:i * 4 + 4]
        if y == 0xC0 and tile in (6, 8, 10, 12) and attr >> 1 & 7 == 4:
            shown.add(tile)
    yield shown == {6, 8, 10, 12}, f"secret: sprites {sorted(shown)} on screen instead of 6, 8, 10, 12"
    bad = [(x, y) for x, y, (_, tile) in picture_cells(want["secret"], 4)
           if canvas.decode_tile(dump.vram[(0x7000 + (y * 16 + x + 6) * 16) * 2:][:32], 4) != tile]
    yield not bad, f"secret: {len(bad)} cells differ {bad[:4]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    rom = SRC.read_bytes()
    original = parts.unpack(rom)
    want = {name: pictures.decode(original, name) for name in pictures.PICTURES}
    new = pictures.encode(rom, original, want, everything=True)
    print("re-encoded:", ", ".join(n for n in new if new[n] != original[n]))
    redone = ROOT / "build" / "redone.sfc"
    redone.parent.mkdir(exist_ok=True)
    redone.write_bytes(parts.repack(rom, original | new))
    scenes = sorted({p[0] for p in PLACES.values()} | {s for _, s in ALSO} | set(STORY) | {"finale_end"})

    def run(job):
        """-> (exit code, report) for one ROM"""
        name, path = job
        out = f"work/pictures/{name}"
        if not a.keep:
            p = subprocess.run([sys.executable, "-X", "utf8", "tools/debug/regen.py", *scenes, "--rom", str(path), "--out", out],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if p.returncode:
                return 1, f"{name}: scenes not reached\n{(p.stdout + p.stderr)[-1500:]}"
        dumps = {s: Dump(ROOT / out / "_run" / s) for s in scenes}
        # On the re-encoded ROM other tile numbers are free, but the same rule holds: read its own maps.
        now = parts.unpack(rom) | (new if path == redone else {})
        results = [*check_mapped(rom, now, want, dumps), *check_story(want, dumps), *check_secret(want, dumps)]
        bad = [text for ok, text in results if not ok]
        return int(bool(bad)), "\n".join([f"FAIL {name}: {t}" for t in bad] +
                                         [f"{name}: {len(results) - len(bad)} of {len(results)} checks ok"])

    with ThreadPoolExecutor(2) as ex:
        reports = list(ex.map(run, [("original", SRC), ("redone", redone)]))
    print("\n".join(text for _, text in reports))
    return max(code for code, _ in reports)


if __name__ == "__main__":
    sys.exit(main())
