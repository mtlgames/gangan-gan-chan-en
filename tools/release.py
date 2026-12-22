"""Phase 9 check: build, gate and package one release. Never publishes. A bit over a minute.

    python -X utf8 tools/release.py --version 1.0 [--force]

Stops at the first failure and leaves no release files then. --force overwrites this version's files.

  build      build/ganchan_en.sfc, then its checksum: already right in the build, so this must change nothing
  gates      at the same time, logs in work/qa/release/:
               insert_check.py   tests, lint, writes only in the allowed ranges, both text reviews, cold boot
               qa_check.py       every English line seen on screen, no Japanese left but script/keep_jp.txt, every sheet
                                 of the tour reviewed on this very build, docs/polish.md ticked
               box_check.py      every text box measured in the running game (marker and stress ROMs)
  bugs       docs/bugs.md: every line of the playtest reports is ticked, and they were played on this very build
  readme     README.md and docs/patch/README.md have no placeholders left
  patch      BPS, applied again to the clean original and compared with the build, and checked for original data
  zip        release/<GAME>_v<X.Y>.zip = the patch + docs/patch/README.md with sizes and checksums filled in

Steps of the skill's assets/release.py that this game doesn't have: jp_left.py and textcover.py (no strings, all text is
drawn: qa_check.py covers it), debug off (the debug tool is only Lua scripts, nothing of it is in the ROM).
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import check_rom
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(Path(SCRIPTS) / "hooks"))
GAME = "Gangan_Gan-chan_EN"
ORIGINAL = ROOT / "rom" / "Gangan Gan-chan (Japan).sfc"
BUILT = ROOT / "build" / "ganchan_en.sfc"
ZIP_README = ROOT / "docs" / "patch" / "README.md"
BUGS = ROOT / "docs" / "bugs.md"
LOGS = ROOT / "work" / "qa" / "release"
# All at once: the first two build again, but build.py leaves a file that is already right untouched.
GATES = ["tools/insert_check.py", "tools/qa_check.py", "tools/box_check.py"]


def stop(step, why):
    sys.exit(f"release stopped at {step}: {why}")


def python(*cmd, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT, **kw)


def script(name, *args):
    """One of the skill's scripts; True when it passed."""
    return python(Path(SCRIPTS) / name, *args).returncode == 0


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def sums(path):
    data = path.read_bytes()
    return f"{len(data):,} bytes, CRC32 {zlib.crc32(data):08X}, SHA-1 {hashlib.sha1(data).hexdigest()}"


def build():
    if python("build.py").returncode:
        stop("build", "build.py failed")
    before = sha1(BUILT)
    if not script("bps.py", "snes-checksum", BUILT):
        stop("build", "bps.py snes-checksum failed")
    if sha1(BUILT) != before:
        stop("build", "the SNES checksum of the build was wrong: the QA ran on another ROM than this release")
    return before


def gate(tool):
    """Runs one gate; returns what failed."""
    log, start = LOGS / (Path(tool).stem + ".log"), time.monotonic()
    with log.open("w", encoding="utf-8") as f:
        code = python(tool, stdout=f, stderr=subprocess.STDOUT).returncode
    print(f"  {log.stem}: {f'FAILED (exit {code})' if code else 'ok'}, {time.monotonic() - start:.0f} s", flush=True)
    if not code:
        return None
    tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:])
    return f"{tool}, see {log.relative_to(ROOT).as_posix()}\n{tail}"


def gates(built):
    LOGS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(len(GATES)) as ex:
        failed = [f for f in ex.map(gate, GATES) if f]
    if failed:
        stop("gates", "\n".join(failed))
    if sha1(BUILT) != built:
        stop("gates", "the build changed while the gates ran")


def bugs(built):
    text = BUGS.read_text(encoding="utf-8")
    left = re.findall(r"(?m)^\s*- \[ \].*$", text)
    if left:
        stop("bugs", f"{len(left)} open in {BUGS.name}, first: {left[0].strip()}")
    played = re.findall(r"(?m)^Played build: `([0-9a-f]{40})`", text)
    if not played or played[-1] != built:       # one line per round, newest last
        stop("bugs", f"last played build: {played[-1] if played else 'none'}, this is {built}: play what changed, add a line")


def readmes():
    from guard_bash import PLACEHOLDER
    for path in (ROOT / "README.md", ZIP_README):
        left = sorted({m.group(0) for m in PLACEHOLDER.finditer(path.read_text(encoding="utf-8"))})
        if left:
            stop("readme", f"{path.relative_to(ROOT).as_posix()} still has {' '.join(left)}")


def zip_readme(version):
    text = ZIP_README.read_text(encoding="utf-8")
    for key, value in {"{VERSION}": version, "{BASE}": sums(ORIGINAL), "{PATCHED}": sums(BUILT)}.items():
        if key not in text:
            stop("readme", f"{ZIP_README.name} of the zip has no {key}")
        text = text.replace(key, value)
    left = re.findall(r"\{[A-Z][A-Z0-9_]*\}", text)
    if left:
        stop("readme", f"unknown {' '.join(left)}")
    return text


def make(folder, stem, version):
    """The patch and the zip in `folder`, both checked."""
    patch, back = folder / f"{stem}.bps", folder / "back.sfc"
    if not script("bps.py", "make", ORIGINAL, BUILT, patch):
        stop("patch", "bps.py make failed")
    clean = folder / "clean.sfc"
    shutil.copy(ORIGINAL, clean)
    if not script("bps.py", "apply", clean, patch, back):
        stop("patch", "it doesn't apply to a clean original")
    if back.read_bytes() != BUILT.read_bytes():
        stop("patch", "applied to a clean original it doesn't give the build")
    if not script("patchaudit.py", ORIGINAL, patch, "--built", BUILT):
        stop("patch", "it carries original data")
    zipped = folder / f"{stem}.zip"
    with zipfile.ZipFile(zipped, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, patch.name)
        z.writestr("README.md", zip_readme(version))
    with zipfile.ZipFile(zipped) as z:
        if z.namelist() != [patch.name, "README.md"] or z.read(patch.name) != patch.read_bytes():
            stop("zip", "its contents are wrong")
    return patch, zipped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="X.Y, used in the file names")
    ap.add_argument("--force", action="store_true", help="overwrite this version's release files")
    a = ap.parse_args()
    if not re.fullmatch(r"\d+\.\d+", a.version):
        ap.error("--version is X.Y")
    out, stem = ROOT / "release", f"{GAME}_v{a.version}"
    existing = [p.name for p in out.glob(f"{stem}.*")]
    if existing and not a.force:
        sys.exit(f"{', '.join(existing)} already there: pick a new --version, or --force to overwrite")
    check_rom.check()
    print("== build", flush=True)
    built = build()
    print("== bugs, readme", flush=True)
    bugs(built)
    readmes()
    print("== gates", flush=True)
    gates(built)
    print("== patch, zip", flush=True)
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for path in make(Path(tmp), stem, a.version):
            shutil.copy(path, out / path.name)
            print(f"release/{path.name}: {sums(path)}")
    print("release OK, nothing published")


if __name__ == "__main__":
    main()
