"""The build starts from the supported dump and gives a ROM with a valid LoROM header and checksum."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

import build  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="needs the ROM dump in rom/")


@pytest.fixture(scope="module")
def image(tmp_path_factory):
    return build.build(tmp_path_factory.mktemp("build") / "out.sfc").read_bytes()


def test_header(image):
    assert image[0x7FC0:0x7FD5].decode("shift_jis").rstrip() == "ｶﾞﾝｶﾞﾝｶﾞﾝﾁｬﾝ"
    assert image[0x7FD5] == 0x30  # LoROM, FastROM


def test_checksum(image):
    complement, checksum = (int.from_bytes(image[o:o + 2], "little") for o in (0x7FDC, 0x7FDE))
    assert checksum ^ complement == 0xFFFF
    assert sum(image) & 0xFFFF == checksum
