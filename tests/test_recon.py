"""The facts docs/re/ rests on, checked against the original ROM."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import dma_records  # noqa: E402
import lz  # noqa: E402
import unpack_blocks  # noqa: E402

ROM = ROOT / "rom" / "Gangan Gan-chan (Japan).sfc"
SURVEY = (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8")
ROWS = ["logo", "tagline", "logo-bg", "hint-0", "hint-1", "hint-2", "hint-3", "pw-card", "area", "pw-help", "pw-wrong",
        "pause", "howto", "bubble", "story", "secret"]


@pytest.fixture(scope="module")
def rom():
    return ROM.read_bytes()


def test_story_step_table(rom):
    at = lz.offset(0x8096D2)
    assert rom[at:at + 24].hex() == "80010203041581050607081682090a0b0c17830d0e0f10ff"


def test_hint_cards_come_from_the_word_table(rom):
    at = lz.offset(0x82B6D5)
    words = [int.from_bytes(rom[at + i:at + i + 2], "little") for i in range(0, 8, 2)]
    assert words == [0xC130, 0xC869, 0xCF51, 0xD4A7]
    assert rom[lz.offset(0x82B03A):lz.offset(0x82B03A) + 5].hex() == "a98cbed5b6"      # LDA #$8C / LDX $B6D5,y
    assert rom[lz.offset(0x82B01F):lz.offset(0x82B01F) + 3].hex() == "a244db"          # password card
    assert rom[lz.offset(0x82B11F):lz.offset(0x82B11F) + 3].hex() == "a23ede"          # area card


def test_how_to_play_is_in_stage_records_24_and_31(rom):
    assert [s for s, e, addr, _ in unpack_blocks.stage_records(rom) if e == 0 and addr == 0x9898C0] == [24, 31]


@pytest.mark.parametrize("source, vram", [(0x8D8000, 0x4000), (0x8C8000, 0x1000), (0x8CAE10, 0x3600), (0x8CB630, 0x3D00),
                                          (0x9B8000, 0x0000), (0x9BB700, 0x4000), (0x8E8000, 0x0800), (0x8EE600, 0x4C00)])
def test_raw_text_sheets_have_an_upload_record(rom, source, vram):
    assert any(src == source and to == vram for _, src, _, to, _ in dma_records.records(rom))


def test_password_table(rom):
    at = lz.offset(0x838BFB)
    entries = [tuple(rom[at + i:at + i + 4]) for i in range(0, 36, 4)]
    assert entries[1:4] == [(1, 1, 1, 3), (2, 2, 2, 0), (3, 3, 3, 1)]  # Hawaii BBBG, China RRRY, Egypt GGGB
    assert entries[8] == (2, 0, 1, 0xFF)                               # the secret one: R Y B and an empty slot
    assert rom[at + 36] == 0xFF
    assert rom[lz.offset(0x839586):lz.offset(0x839586) + 9].hex() == "00060c1240464c5280"


def test_every_survey_row_is_documented():
    found = re.findall(r"^\| ([a-z][\w-]*) \|", SURVEY, re.M)
    assert found == ROWS
    for name in ("text.md", "compression.md", "scenes.md"):
        assert name in (ROOT / "docs" / "re" / "README.md").read_text(encoding="utf-8")
