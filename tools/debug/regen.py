"""Phase 2 check: build, then reach every scene of scenes.tsv from a cold boot (a state and a proof shot each).

    python -X utf8 tools/debug/regen.py [SCENE ...] [--rom ROM] [--out work/states] [--jobs 10]

No SCENE = the whole list, and survey_scenes.tsv must cover every Japanese row (tests/test_debug_scenes.py). With names,
only those are redone. Exit 0 only when every scene passed. A plain `python` command, so it runs the same from cmd.exe,
PowerShell and sh.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

DEBUG = ROOT / "tools" / "debug"
PY = [sys.executable, "-X", "utf8"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--rom", help="a ROM to use as it is (default: run build.py, then build/ganchan_en.sfc)")
    ap.add_argument("--out", default="work/states")
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    if not a.rom and subprocess.run(PY + ["build.py"], cwd=ROOT).returncode:
        return 1
    listing = DEBUG / "scenes.tsv"
    if a.scenes:
        rows = {ln.split("\t")[0]: ln for ln in listing.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.startswith("#")}
        missing = [s for s in a.scenes if s not in rows]
        if missing:
            sys.exit("not in scenes.tsv: " + ", ".join(missing))
        listing = ROOT / a.out / "scenes_some.tsv"      # in --out, so two runs at once don't share it
        listing.parent.mkdir(parents=True, exist_ok=True)
        listing.write_text("".join(rows[s] + "\n" for s in a.scenes), encoding="utf-8")
    elif subprocess.run(PY + ["-m", "pytest", "-q", "tests/test_debug_scenes.py"], cwd=ROOT).returncode:
        return 1
    return subprocess.run(PY + [str(Path(SCRIPTS) / "scene_states.py"), "regen", str(listing), "--rom",
                                a.rom or "build/ganchan_en.sfc", "--warp", "tools/debug/warp.lua", "--out", a.out,
                                "--jobs", str(a.jobs)], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
