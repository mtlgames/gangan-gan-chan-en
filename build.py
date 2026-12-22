"""Build the English ROM: build/ganchan_en.sfc from rom/Gangan Gan-chan (Japan).sfc.

    python -X utf8 build.py

Checks the dump against rom.sha1, takes out the parts that hold Japanese (tools/parts.py), draws the English pictures of
gfx/ into them (tools/extract.py) and puts everything back. With no edits the output is the original, byte for byte (tests/test_identity.py).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import extract  # noqa: E402
import parts  # noqa: E402

SRC = ROOT / "rom" / "Gangan Gan-chan (Japan).sfc"
OUT = ROOT / "build" / "ganchan_en.sfc"


def build(out=OUT, edits=None, writes=None):
    """edits = {part name: new unpacked bytes}; default: the English pictures in gfx/. writes: see parts.repack."""
    check_rom.check()
    rom = SRC.read_bytes()
    image = parts.repack(rom, parts.unpack(rom) | (extract.load_edits(rom) if edits is None else edits), writes=writes)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.is_file() or out.read_bytes() != image:     # tools/release.py runs checks that build and read it at once
        out.write_bytes(image)
    return out


if __name__ == "__main__":
    path = build()
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
