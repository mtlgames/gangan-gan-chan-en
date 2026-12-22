"""List code that touches a low-RAM variable (absolute addressing), or that calls a routine.

    python -X utf8 tools/find_refs.py 017C 02FC          # LDA/STA/... $017C
    python -X utf8 tools/find_refs.py --call 8288F7      # JSL $82:88F7, and JSR/JMP in its own bank

Reads banks $80-$83 (all the code). A plain byte search: a hit inside data or an operand is possible, so confirm with
dis65816.py.
"""
import sys
from pathlib import Path

ROM = Path(__file__).resolve().parents[1] / "rom" / "Gangan Gan-chan (Japan).sfc"
OPS = {0x8D: "STA", 0x9C: "STZ", 0xAD: "LDA", 0xCD: "CMP", 0xEE: "INC", 0xCE: "DEC", 0x8E: "STX", 0x2C: "BIT",
       0xAE: "LDX", 0xAC: "LDY", 0x8C: "STY", 0x0C: "TSB", 0x1C: "TRB", 0x0D: "ORA", 0x2D: "AND", 0x6D: "ADC",
       0x9D: "STA,x", 0xBD: "LDA,x", 0x99: "STA,y", 0xB9: "LDA,y"}
CODE_END = 0x20000


def cpu(off):
    return f"{0x80 + (off >> 15):02X}:{0x8000 + (off & 0x7FFF):04X}"


def find(rom, pattern):
    at = rom.find(pattern, 0, CODE_END)
    while at >= 0:
        yield at
        at = rom.find(pattern, at + 1, CODE_END)


def main(args):
    rom = ROM.read_bytes()
    call = args[0] == "--call"
    for a in args[1:] if call else args:
        v = int(a.replace(":", "").replace("$", ""), 16)
        low = (v & 0xFFFF).to_bytes(2, "little")
        if call:
            bank = v >> 16 & 0xFF
            hits = [f"{n} {cpu(o)}" for n, op in (("JSL", 0x22), ("JML", 0x5C))
                    for o in find(rom, bytes([op]) + low + bytes([bank]))]
            hits += [f"{n} {cpu(o)}" for n, op in (("JSR", 0x20), ("JMP", 0x4C))
                     for o in find(rom, bytes([op]) + low) if 0x80 + (o >> 15) == bank | 0x80]
        else:
            hits = [f"{OPS[rom[o - 1]]} {cpu(o - 1)}" for o in find(rom, low) if o and rom[o - 1] in OPS]
        print(f"{a}: " + "; ".join(hits))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
