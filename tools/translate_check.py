"""Phase 6 check: the translation is complete, reviewed and drawn. A few seconds, no emulator.

    python -X utf8 tools/translate_check.py

  1. every Japanese line has English that fits its box and follows glossary.md, or a reason in script/keep_jp.txt;
  2. both reviews (tools/review.py) passed on exactly this English, and docs/polish.md has no open line;
  3. every picture of the survey is in gfx/ as tools/redraw.py draws it from this English, or all its lines are in
     keep_jp.txt, and build/ganchan_en.sfc, built here, holds those pictures.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
import batches  # noqa: E402
import build  # noqa: E402
import extract  # noqa: E402
import parts  # noqa: E402
import pictures  # noqa: E402
import redraw  # noqa: E402
from PIL import Image  # noqa: E402


def check_pictures():
    rom, kept = build.SRC.read_bytes(), batches.kept()
    japanese = {name for name in pictures.PICTURES if all(ln.id in kept for ln in extract.read_lines() if ln.picture == name)}
    drawn = redraw.english_pictures(rom)
    files = {f.stem for f in extract.GFX.glob("*.png")}
    for name in pictures.PICTURES:
        if (name in japanese) == (name in files) or (name in files) != (name in drawn):
            yield f"{name}: kept Japanese {name in japanese}, in gfx/ {name in files}, has English {name in drawn}"
    new = parts.unpack(rom) | extract.load_edits(rom)
    if build.build().read_bytes() != parts.repack(rom, new):
        yield "the build doesn't hold the pictures of gfx/"
    for name in sorted(files & set(drawn)):
        with Image.open(extract.GFX / f"{name}.png") as image:
            if extract.from_image(image, name) != drawn[name]:
                yield f"{name}: gfx/{name}.png is not what tools/redraw.py draws now"
        if pictures.decode(new, name) != drawn[name]:
            yield f"{name}: the ROM shows something else"
    print(f"pictures: {len(files)} English, {len(japanese)} kept Japanese ({', '.join(sorted(japanese))})")


def main():
    bad = list(check_pictures())
    for text in bad:
        print("FAIL", text)
    steps = [["tools/batches.py", "lint"], ["tools/review.py", "check"]]
    codes = [subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT).returncode for step in steps]
    failed = bool(bad) or any(codes)
    print("translation check:", "FAILED" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
