"""The debug tool's lists agree with each other: every Japanese graphics row has a scene that shows it."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEBUG = ROOT / "tools" / "debug"


def rows(path):
    return [ln.rstrip("\n").split("\t") for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]


def survey_ids():
    text = (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8")
    table = text.split("| Id | Screen |", 1)[1].split("\n\n", 1)[0]
    return [m.group(1) for m in re.finditer(r"^\| ([a-z][a-z0-9-]*) \|", table, re.M)]


def test_scene_rows_are_well_formed():
    scenes = rows(DEBUG / "scenes.tsv")
    names = [r[0] for r in scenes]
    assert len(names) == len(set(names))
    for r in scenes:
        assert len(r) == 3 and re.fullmatch(r"7E[0-9A-F]{4}=[0-9A-F]{2}", r[1]) and r[2].isdigit(), r


def test_every_survey_row_has_a_scene():
    names = {r[0] for r in rows(DEBUG / "scenes.tsv")}
    shown = {r[0]: r[1].split() for r in rows(DEBUG / "survey_scenes.tsv")}
    ids = survey_ids()
    assert len(ids) == 16
    assert set(shown) == set(ids)
    for row, scenes in shown.items():
        assert scenes and set(scenes) <= names, row
