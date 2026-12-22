"""Shoot warp scenes along their whole run, several at once, and join each into a contact sheet.

    python -X utf8 tools/debug/explore.py SCENE[:FRAMES[:EVERY]] ... [--rom build/ganchan_en.sfc] [--out work/qa/explore]
                                          [--var GOD=1] [--jobs 4]

For finding what a scene shows and when: the pass/fail library is scene_states.py (AGENTS.md). Exit 1 if a run failed.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402


def run(a, spec):
    name, frames, every = (spec.split(":") + ["1500", "100"])[:3] if spec.count(":") != 1 else spec.split(":") + ["100"]
    out = Path(a.out) / name
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), a.rom, "--out", str(out), "--script",
           "tools/debug/warp.lua", "--var", f"SCENE='{name}'", "--frames", frames, "--shot-every", every, "--sheet"]
    for v in a.var:
        cmd += ["--var", v]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        return f"{name}: exit {p.returncode} " + " | ".join((p.stdout + p.stderr).strip().splitlines()[-3:])
    log = (ROOT / out / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    return f"{name}: ok; " + "; ".join(ln for ln in log if ln.startswith(("SCREEN", "WARP", "NOTE")))[:600]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--rom", default="build/ganchan_en.sfc")
    ap.add_argument("--out", default="work/qa/explore")
    ap.add_argument("--var", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda s: run(a, s), a.scenes))
    print("\n".join(res))
    return int(any(": exit " in r for r in res))


if __name__ == "__main__":
    sys.exit(main())
