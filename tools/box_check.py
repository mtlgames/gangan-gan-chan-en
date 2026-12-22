"""Phase 5 check, the width gate: every box of docs/boxes.tsv, seen in the running game with marker text in it.

    python -X utf8 tools/box_check.py [--keep]          --keep reuses the last emulator runs; about a minute without it

Makes two ROMs (tools/redraw.py) and warps to the scenes that show the pictures:
  work/boxes/marker/    every Japanese line replaced by its id and filler to the full width of its box
  work/boxes/torture/   every glyph of the three fonts, and text that needs the spare tiles
Checks, on both:
  1. every redrawn picture is in video memory cell by cell, and nothing else on screen uses its tiles (picture_check.py);
  2. the letters of every text box are on the screenshot, all of them, so no frame, sprite or screen edge covers any;
  3. marker only: every Japanese line is in exactly one box, and the skill's boxes.py passes. It wants a shot for each box:
     work/qa/boxes/<box>.png, three times enlarged.
Logos have more than one colour: check 2 skips them, look at their shots.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools" / "debug")]
import extract  # noqa: E402
import lettering  # noqa: E402
import parts  # noqa: E402
import picture_check  # noqa: E402
import pictures  # noqa: E402
import redraw  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
OUT = ROOT / "work" / "boxes"
SHOTS = ROOT / "work" / "qa" / "boxes"


def find_ink(shot, ink):
    """(x, y) on the shot of the picture's corner where every ink pixel has one colour -> (share of the ink, x, y)"""
    dots = np.array(sorted(ink))
    x0, y0 = dots.min(axis=0)
    xs, ys = (dots - (x0, y0)).T
    high, wide = shot.shape[0] - ys.max(), shot.shape[1] - xs.max()
    best = (0.0, 0, 0)
    beside = np.array(sorted({(x, y) for a, b in zip(xs, ys) for x, y in ((a - 1, b), (a, b - 1), (a + 1, b), (a, b + 1))
                              if 0 <= x <= xs.max() and 0 <= y <= ys.max()} - set(zip(xs, ys))))

    def samples(points):
        """The whole shot, moved by each of about 24 of the points."""
        return [shot[y:y + high, x:x + wide] for x, y in points[::max(1, len(points) // 24)]]

    # Whole shot at once: where do the ink samples have one colour, and the pixels beside them another (else: plain area)?
    first, *others = samples(np.stack((xs, ys), axis=1))
    alike = sum((o == first).astype(int) for o in others) / len(others)
    around = samples(beside)
    plain = sum((o == first).astype(int) for o in around) / len(around)
    for y, x in np.argwhere((alike > .7) & (plain < .5)):
        share = np.unique(shot[y + ys, x + xs], return_counts=True)[1].max() / len(xs)
        if share > best[0]:
            best = (float(share), int(x - x0), int(y - y0))
    return best


def ink_of(group, text, bpp):
    """The letters' pixels in the picture."""
    size = lettering.STYLES[group.style]
    pixels = [[(size.pal << bpp) + size.paper] * 256 for _ in range(256)]
    return lettering.draw(pixels, text, group.box, size, bpp, group.name)


def check_shots(name, texts, folder):
    """Check 2; also cuts out the marker shots."""
    for g in redraw.read_groups():
        if g.name not in texts:
            continue
        pic = pictures.PICTURES[g.picture]
        image = Image.open(folder / f"{g.scene}.png").convert("RGB")
        if g.style in lettering.STYLES:
            data = np.asarray(image).astype(np.int64)
            share, ox, oy = find_ink(data[..., 0] << 16 | data[..., 1] << 8 | data[..., 2], ink_of(g, texts[g.name], pic.bpp))
            yield share == 1, f"{g.name}: {share:.1%} of the letters visible in {g.scene}"
            b = g.box
            place = (ox + b.x - 24, oy + b.y - 12, ox + b.x + b.w + 24, oy + b.y + b.h + 12)
        else:
            place = (0, 0, *image.size)
        if name == "marker":
            cut = image.crop((max(0, place[0]), max(0, place[1]), min(image.width, place[2]), min(image.height, place[3])))
            cut.resize((cut.width * 3, cut.height * 3), Image.Resampling.NEAREST).save(ROOT / g.shot)


def run(job):
    """-> [failed checks], number of checks"""
    name, rom, drawn, new, texts, keep = job
    folder, path = OUT / name, ROOT / "build" / f"{name}.sfc"
    places = {p: v for p, v in picture_check.PLACES.items() if p in drawn}
    scenes = {g.scene for g in redraw.read_groups() if g.picture in drawn} | {v[0] for v in places.values()}
    scenes |= {s for p, s in picture_check.ALSO if p in drawn}
    if not keep:
        p = subprocess.run(PY + ["tools/debug/regen.py", *sorted(scenes), "--rom", str(path), "--out", str(folder.relative_to(ROOT))],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode:
            return [f"{name}: scenes not reached\n{(p.stdout + p.stderr)[-1500:]}"], 1
    dumps = {s: picture_check.Dump(folder / "_run" / s) for s in scenes}
    results = list(picture_check.check_mapped(rom, new, drawn, dumps, places))
    if "story" in drawn:
        results += picture_check.check_story(drawn, dumps)
    if "secret" in drawn:
        results += picture_check.check_secret(drawn, dumps)
    results += check_shots(name, texts, folder)
    return [f"{name}: {text}" for ok, text in results if not ok], len(results)


def write_text(path):
    """The skill's TEXT.tsv: id, box, Japanese, English."""
    lines = extract.read_lines()
    where = {}
    for g in redraw.read_groups():
        for i in g.lines:
            if i in where:
                raise ValueError(f"{i} is in two boxes")
            where[i] = g.name
    if set(where) - {ln.id for ln in lines}:
        raise ValueError("docs/boxes.tsv names a line that isn't in script/lines.tsv")
    path.write_text("".join(f"{ln.id}\t{where.get(ln.id, 'NO BOX')}\t{ln.jp}\t{ln.en}\n" for ln in lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    for folder in (OUT, SHOTS):
        folder.mkdir(parents=True, exist_ok=True)
    for old in SHOTS.glob("*.png"):
        old.unlink()
    rom = picture_check.SRC.read_bytes()
    original, jobs = parts.unpack(rom), []
    (ROOT / "build").mkdir(exist_ok=True)
    for name, drawn, texts in (
            ("marker", redraw.marker_pictures(rom), {g.name: redraw.marker(g) for g in redraw.read_groups()}),
            ("torture", redraw.torture_pictures(rom), redraw.torture_texts())):
        new = original | pictures.encode(rom, original, drawn)      # both ROMs first: a text that doesn't fit stops here
        (ROOT / "build" / f"{name}.sfc").write_bytes(parts.repack(rom, new))
        jobs.append((name, rom, drawn, new, texts, a.keep))
    with ThreadPoolExecutor(2) as ex:
        reports = list(ex.map(run, jobs))
    bad = [text for failed, _ in reports for text in failed]
    for text in bad:
        print("FAIL", text)
    print(f"box check: {sum(n for _, n in reports) - len(bad)} of {sum(n for _, n in reports)} checks ok")
    write_text(OUT / "text.tsv")
    gate = subprocess.run(PY + [str(Path(SCRIPTS) / "boxes.py"), str(OUT / "text.tsv"), "docs/boxes.tsv"], cwd=ROOT).returncode
    return 1 if bad or gate else 0


if __name__ == "__main__":
    sys.exit(main())
