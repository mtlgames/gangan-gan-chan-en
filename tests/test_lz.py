"""The block compression (tools/lz.py) against the original ROM's own blocks."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import lz  # noqa: E402
import unpack_blocks  # noqa: E402

ROM = ROOT / "rom" / "Gangan Gan-chan (Japan).sfc"


@pytest.fixture(scope="module")
def rom():
    return ROM.read_bytes()


def test_blocks_are_stored_back_to_back(rom):
    """A wrong command length would end a block early or late, not exactly where the next one starts."""
    starts = set(unpack_blocks.blocks(rom))
    ends = [a + lz.decompress(rom, a, n)[1] for a, n in unpack_blocks.blocks(rom).items()]
    assert sum(end in starts for end in ends) >= 30


@pytest.mark.parametrize("addr", [*unpack_blocks.CARD_TEXT, 0x9898C0])
def test_roundtrip_of_the_text_blocks(rom, addr):
    size = unpack_blocks.blocks(rom)[addr]
    data, _ = lz.decompress(rom, addr, size)
    packed = lz.compress(data)
    image = bytes(packed).ljust(0x8000, b"\xff")
    assert lz.decompress(image, 0x808000, size) == (data, len(packed) - 1)     # the caller's size stops it first


def test_long_literals_and_overlapping_copies():
    for data in (bytes(range(256)) * 2, b"\x07" * 5000, bytes(i * i >> 3 & 0xFF for i in range(700))):
        assert lz.decompress(lz.compress(data).ljust(0x8000, b"\0"), 0x808000, len(data) + 9)[0] == data
