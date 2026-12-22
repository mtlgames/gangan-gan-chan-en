"""Unpack, repack with no edits: the ROM is the original byte for byte. Edits come back out as they went in."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import lz  # noqa: E402
import parts  # noqa: E402

LZ = [name for name, part in parts.PARTS.items() if part.group]
RAW = [name for name in parts.PARTS if name not in LZ]


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module")
def original(rom):
    return parts.unpack(rom)


def reread(image, name):
    """A compressed part as the game finds it in a rebuilt ROM: through its pointers."""
    found = set()
    for places in parts.pointer_bytes(build.SRC.read_bytes(), name):
        found.add(int.from_bytes(bytes(image[p] for p in places), "little"))
    assert len(found) == 1
    addr = found.pop()
    return addr, lz.decompress(image, addr, parts.PARTS[name].size)[0]


def test_unedited_rom_is_identical(rom, original):
    assert parts.repack(rom, original) == rom


def test_built_rom_without_edits_is_identical(tmp_path):
    image = build.build(tmp_path / "out.sfc", edits={}).read_bytes()
    lines = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
    assert [hashlib.sha1(image).hexdigest()] == [ln.split()[0].lower() for ln in lines if ln and not ln.startswith("#")]


def test_parts_do_not_overlap(rom):
    spans = []
    for name, part in parts.PARTS.items():
        used = lz.decompress(rom, part.addr, part.size)[1] if part.group else part.size
        spans.append((lz.offset(part.addr), lz.offset(part.addr) + used, name))
    spans.sort()
    for (_, end, a), (start, _, b) in zip(spans, spans[1:]):
        assert end <= start, f"{a} runs into {b}"


def test_story_line_table_is_whole(original):
    table = original["story_lines"]
    assert table[-1] == 0xFF and 0xFF not in table[:-1]
    offsets = [table[i + 1] | table[i + 2] << 8 for i in range(0, len(table) - 1, 3)]
    assert max(offsets) + 0x80 == len(original["story_map"])


def test_every_part_moved_and_read_back(rom, original):
    image = parts.repack(rom, original, move_all=True)
    assert len(image) == 0x200000 and image[parts.SIZE_BYTE] == 0x0B
    for name in LZ:
        addr, data = reread(image, name)
        assert addr >= 0xA08000 and data == original[name], name


@pytest.mark.parametrize("name", RAW)
def test_raw_edit_stays_in_its_place(rom, original, name):
    data = bytes(b ^ 0x5A for b in original[name])
    image = parts.repack(rom, original | {name: data})
    at = lz.offset(parts.PARTS[name].addr)
    allowed = set(range(at, at + len(data))) | set(range(parts.CHECKSUM, parts.CHECKSUM + 4))
    assert image[at:at + len(data)] == data
    assert len(image) == len(rom) and {i for i in range(len(rom)) if image[i] != rom[i]} <= allowed


@pytest.mark.parametrize("name", LZ)
def test_lz_edit_that_fits_and_one_that_does_not(rom, original, name):
    small, size = bytes(parts.PARTS[name].size), parts.PARTS[name].size
    image = parts.repack(rom, original | {name: small})
    assert len(image) == len(rom) and reread(image, name) == (parts.PARTS[name].addr, small)

    noise = b"".join(hashlib.sha1(bytes([i & 0xFF, i >> 8])).digest() for i in range(size // 20 + 1))
    big = (noise[:0x2000] + bytes(size))[:size]
    image = parts.repack(rom, original | {name: big})
    addr, data = reread(image, name)
    assert addr >= 0xA08000 and data == big
    for other in LZ:            # a moved bank byte must not strand the blocks that share it
        if other != name:
            assert reread(image, other)[1] == original[other]


def test_wrong_size_is_refused(rom, original):
    with pytest.raises(ValueError, match="must stay"):
        parts.repack(rom, original | {"area": original["area"] + b"\0"})
