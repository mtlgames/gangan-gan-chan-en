"""Emulator proof of the rebuild code: every compressed text block repacked, moved to the second MiB, old place blanked.

    python -X utf8 tools/moved_check.py

Builds build/moved.sfc from unedited parts, warps to every scene that shows a moved block on it and on the original ROM
(tools/debug/regen.py), and compares the proof shots. Exit 0 when every scene is reached and its shot matches. Shots go
to work/qa/moved/ and work/qa/moved_ref/. Run it after a change to tools/parts.py or tools/lz.py.
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
import build  # noqa: E402
import parts  # noqa: E402

SCENES = ["card_0", "card_1", "card_2", "card_3", "card_pw_0", "area_0", "howto", "howto_clear"]
MOVED = ROOT / "build" / "moved.sfc"
# The demo scrolls here, and a repacked block unpacks at another speed, so the shot can be a frame off. howto_clear
# shows the same window at rest and is compared whole.
SKIP = {"howto": (6, 20, 130, 163)}


def main():
    rom = build.SRC.read_bytes()
    MOVED.parent.mkdir(exist_ok=True)
    MOVED.write_bytes(parts.repack(rom, parts.unpack(rom), move_all=True))
    runs = [(image, subprocess.Popen([sys.executable, "-X", "utf8", "tools/debug/regen.py", *SCENES, "--rom",
                                      str(image), "--out", out, "--jobs", "5"], cwd=ROOT))      # 2 x 5 = one regen's 10
            for image, out in ((build.SRC, "work/qa/moved_ref"), (MOVED, "work/qa/moved"))]
    missed = [image.name for image, run in runs if run.wait()]      # list: wait for both before leaving
    if missed:
        print(f"moved_check: FAILED, a scene wasn't reached on {', '.join(missed)}")
        return 1
    failed = False
    for scene in SCENES:
        a, b = (Image.open(ROOT / "work" / "qa" / d / f"{scene}.png").convert("RGB") for d in ("moved_ref", "moved"))
        if scene in SKIP:
            for image in (a, b):
                image.paste((0, 0, 0), SKIP[scene])
        box = ImageChops.difference(a, b).getbbox() if a.size == b.size else "size"
        print(f"{scene}: {'same' if box is None else f'differs in {box}'}")
        failed |= box is not None
    print("moved_check:", "FAILED" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
