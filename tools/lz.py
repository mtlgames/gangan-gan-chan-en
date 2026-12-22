#!/usr/bin/env python3
"""The game's block compression (routine $80:8BB5). Format notes: docs/re/compression.md.

    python -X utf8 tools/lz.py ROM 8CC130 F00 OUT.bin     decompress one block (CPU address, output size in hex)

A block is a run of commands; the caller gives the output size, so a copy is cut there and the end code is optional:
  0nnnnnnn                 n literal bytes follow (n = 0: a 16-bit count follows)
  10nnnnnn oooo            copy n bytes from offset oooo of the output buffer (n = 0: 16-bit count before oooo)
  110nnnnn aaaaaa          copy n bytes from ROM address aaaaaa, 24 bits (n = 0: 16-bit count before the address)
  111xxxxx                 end
"""
import sys
from pathlib import Path


def offset(addr):
    """LoROM CPU address -> file offset."""
    if not addr & 0x8000:
        raise ValueError(f"${addr:06X} is not a ROM address")
    return (addr & 0x7F0000) >> 1 | addr & 0x7FFF


def decompress(rom, addr, size):
    """-> (output bytes, number of compressed bytes read). The output is shorter than size if the end code comes first."""
    start = pos = offset(addr)
    out = bytearray()

    def word():
        nonlocal pos
        pos += 2
        return rom[pos - 2] | rom[pos - 1] << 8

    while len(out) < size:
        code = rom[pos]
        pos += 1
        if code >= 0xE0:
            break
        left = size - len(out)
        if code < 0x80:
            n = min(code & 0x7F or word(), left)
            out += rom[pos:pos + n]
            pos += n
        elif code < 0xC0:
            n, src = min(code & 0x3F or word(), left), word()
            if src >= len(out):
                raise ValueError(f"${addr:06X}: copy from ${src:04X}, but only ${len(out):04X} bytes are out")
            for i in range(n):
                out.append(out[src + i])
        else:
            n, src = min(code & 0x1F or word(), left), word()
            src = offset(src | rom[pos] << 16)
            pos += 1
            out += rom[src:src + n]
    return bytes(out), pos - start


def compress(data):
    """Greedy packer: literals and copies from the output (never from ROM), closed with the end code."""
    out, literal, seen, pos = bytearray(), bytearray(), {}, 0

    def flush():
        for i in range(0, len(literal), 0x7F):
            part = literal[i:i + 0x7F]
            out.append(len(part))
            out.extend(part)
        literal.clear()

    while pos < len(data):
        best, where = 0, 0
        for src in reversed(seen.get(data[pos:pos + 4], [])[-64:]):
            n = 4
            while pos + n < len(data) and data[src + n] == data[pos + n]:
                n += 1
            if n > best:
                best, where = n, src
        step = 1
        if best:
            flush()
            out.extend([0x80 | best] if best < 0x40 else [0x80, best & 0xFF, best >> 8])
            out.extend([where & 0xFF, where >> 8])
            step = best
        else:
            literal.append(data[pos])
        for i in range(pos, pos + step):
            if i + 4 <= len(data):
                seen.setdefault(data[i:i + 4], []).append(i)
        pos += step
    flush()
    out.append(0xE0)
    return bytes(out)


def main():
    rom_path, addr, size, out = sys.argv[1:5]
    data, used = decompress(Path(rom_path).read_bytes(), int(addr, 16), int(size, 16))
    Path(out).write_bytes(data)
    print(f"${addr}: {used} bytes -> {len(data)}")


if __name__ == "__main__":
    main()
