"""Phase 8 check: the tour of tools/tour.py shows English everywhere, nothing else changed, and every sheet was reviewed.

    python -X utf8 tools/qa_check.py [--only NAME]      under a minute; the checks run at the same time

  smoke    build, then a cold boot of build/ganchan_en.sfc
  gate     every sheet has a current ok/fixed verdict, on this very build (qa_gate.py), docs/polish.md is ticked
  text     every box of docs/boxes.tsv with English: all of its letters on a cold-boot shot; every row of the graphics
           survey is covered, or stays Japanese by script/keep_jp.txt
  centre   text that the game centres: the same middle as the Japanese had, within CENTRE pixels
  scenes   outside the redrawn boxes each scene equals the original pixel for pixel, but for the scenes in RANDOM

It reads the tour's shots. After a change to the build: tools/tour.py scenes en, flows en, sheets, then the reviews.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import tour
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools" / "debug"))
import batches  # noqa: E402
import extract  # noqa: E402
import lettering  # noqa: E402
import redraw  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
CENTRE = 1.5            # pixels; an odd gap leaves half a pixel, and three story lines sit one pixel off (docs/boxes.tsv)
# Stages that differ between two runs of the original too: the art unpacks a frame sooner or later, which moves the random
# numbers. A demo replays buttons against that, so it can even end in YOU LOSE (seen on the original with DEMO_CUT).
RANDOM = {"demo_1", "demo_2", "demo_3", "endless", "endless_over"}
SCREEN = 128            # the ending's lines: the middle of the screen (the Japanese ones were 8 pixels left of it)
PLAYFIELD = (4, 16, 132, 166)      # the how-to's little stage scrolls: x, y, right, bottom
STORY_TEXT = (40, 32, 216, 128)     # the ending's text; English and Japanese lines stand in other rows


def command(name, *cmd):
    p = subprocess.run(PY + list(map(str, cmd)), cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        yield f"{name}: exit {p.returncode}\n{(p.stdout + p.stderr)[-1500:]}"


def smoke():
    bad = list(command("build", "build.py"))
    return bad or list(command("smoke", Path(SCRIPTS) / "emu.py", tour.ROMS["en"], "--out", "work/qa/smoke_qa",
                               "--route", "tools/routes/boot.txt", "--smoke"))


def gate():
    return list(command("gate", Path(SCRIPTS) / "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts",
                        "--polish", "docs/polish.md"))


def text():
    """text_places() stops at a box with a hidden letter."""
    rows = {ln.id: ln.row for ln in extract.read_lines()}
    shown = {rows[i] for g, _, _ in tour.text_places() for i in g.lines}
    kept = {rows[i] for i in batches.kept()}
    return [f"text: no shot shows survey row {r}" for r in sorted(set(rows.values()) - shown - kept)]


def centre():
    lines = {ln.id: ln for ln in extract.read_lines()}
    bad = []
    for g in redraw.read_groups():
        english = redraw.english(g, lines)
        if g.box.align != "center" or not english or g.style in redraw.ARTS:
            continue
        style = lettering.STYLES[g.style]._replace(heart=-1)        # a heart counts as part of the line
        paper = [[(style.pal << 4) + style.paper] * 256 for _ in range(256)]
        xs = [x for x, _ in lettering.draw(paper, english, g.box, style)]
        old = [lines[i] for i in g.lines]
        was = SCREEN if g.picture == "story" else (min(ln.x for ln in old) + max(ln.x + ln.w for ln in old)) / 2
        off = (min(xs) + max(xs) + 1) / 2 - was
        if abs(off) > CENTRE:
            bad.append(f"centre: {g.name} is {off:+.1f} px from where the Japanese had its middle")
    return bad


def scenes():
    allowed = {}
    survey = {r[0]: r[1].split() for r in tour.rows("survey_scenes.tsv")}
    rows = {ln.id: ln.row for ln in extract.read_lines()}
    for g, _, place in tour.text_places():
        for scene in survey[rows[g.lines[0]]]:
            allowed.setdefault(scene, []).append(STORY_TEXT if g.picture == "story" else place)
    for scene in survey["howto"]:
        allowed[scene].append(PLAYFIELD)
    bad = []
    for name, *_ in tour.rows("scenes.tsv"):
        if name in RANDOM:
            continue
        en, jp = (np.asarray(tour.load(tour.QA / f"states_{lang}" / f"{name}.png")) for lang in ("en", "jp"))
        changed = (en != jp).any(axis=2)
        for x0, y0, x1, y1 in allowed.get(name, []):
            changed[y0:y1, x0:x1] = False
        if changed.any():
            ys, xs = np.where(changed)
            bad.append(f"scenes: {name} differs outside its text: {changed.sum()} pixels in "
                       f"x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}")
    return bad


CHECKS = {f.__name__: f for f in (smoke, gate, text, centre, scenes)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=CHECKS)
    a = ap.parse_args()
    names = [a.only] if a.only else list(CHECKS)
    if "smoke" in names:                # the build comes first: the gate compares its hash
        bad = smoke()
        print("smoke:", "FAILED" if bad else "ok", flush=True)
        names.remove("smoke")
    else:
        bad = []
    with ThreadPoolExecutor(4) as ex:
        for name, found in zip(names, ex.map(lambda n: CHECKS[n](), names)):
            print(f"{name}:", "FAILED" if found else "ok", flush=True)
            bad += found
    print("\n".join(bad))
    print("QA check:", "FAILED" if bad else "OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
