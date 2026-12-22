"""Phase 8 tour: every scene and every flow on the English build and the original, as sheets for the visual review.

    python -X utf8 tools/tour.py scenes [en|jp]              the scenes of tools/debug/scenes.tsv -> work/qa/states_<lang>/
    python -X utf8 tools/tour.py flows [en|jp] [NAME ...]       the flows of tools/debug/flows.tsv -> work/qa/flows_<lang>/
    python -X utf8 tools/tour.py sheets                         work/qa/tour/ (English), work/qa/tour_jp/ (same names)
    python -X utf8 tools/tour.py review                         the review agent's verdict on every new or changed sheet

No emulator step depends on another: start scenes and flows of both languages at the same time, then make the sheets.
The original's runs are needed once, and again only after a change to warp.lua, scenes.tsv or flows.tsv.

Sheets: scene/<scene> the whole screen; text/<box> each box of docs/boxes.tsv cut out, 3 times enlarged;
flow/<flow>_<n> two moments of a flow, twice enlarged, wherever the build differs from the original (each difference once);
same/<flow>_<n> nine moments that equal the original pixel for pixel, English build only: is any Japanese left in them?
"""
import argparse
import hashlib
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools" / "debug"))
import box_check  # noqa: E402
import extract  # noqa: E402
import lettering  # noqa: E402
import picture_check  # noqa: E402
import pictures  # noqa: E402
import redraw  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
QA = ROOT / "work" / "qa"
ROMS = {"en": "build/ganchan_en.sfc", "jp": next((ROOT / "rom").glob("*.sfc")).relative_to(ROOT).as_posix()}
AGENT = "claude:claude-opus-5-6:high"      # D8
CHANGED = .015         # share of the pixels that makes a frame worth a place on a flow sheet
STAMP = "rom.sha1"      # in each folder of shots: the ROM they were made on
JOBS = 6              # emulators at once per command; emu.py queues beyond the machine's slots


def rows(name):
    text = (ROOT / "tools" / "debug" / name).read_text(encoding="utf-8")
    return [ln.split("\t") for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]


def rom_hash(lang):
    return hashlib.sha1((ROOT / ROMS[lang]).read_bytes()).hexdigest()


def scenes(langs):
    """Both languages at once, half the emulators each."""
    def run(lang):
        out, rom = QA / f"states_{lang}", rom_hash(lang)
        out.mkdir(parents=True, exist_ok=True)
        (out / STAMP).unlink(missing_ok=True)
        code = subprocess.run(PY + ["tools/debug/regen.py", "--rom", ROMS[lang], "--out", str(out.relative_to(ROOT)),
                                    "--jobs", str(10 // len(langs))], cwd=ROOT).returncode
        if not code:
            (out / STAMP).write_text(rom)
        return code
    with ThreadPoolExecutor(2) as ex:
        return max(ex.map(run, langs))


def flow(lang, row):
    name, scene, first, last, every, route = row
    out, rom = QA / f"flows_{lang}" / name, rom_hash(lang)
    for old in (*out.glob("f*.png"), *out.glob(STAMP)):
        old.unlink()
    shots = ",".join(map(str, range(int(first), int(last) + 1, int(every))))
    cmd = [str(Path(SCRIPTS) / "emu.py"), ROMS[lang], "--out", str(out), "--frames", last, "--shots", shots]
    if route != "-":
        cmd += ["--route-str", f"{route};{last} -"]
    if scene != "-":
        cmd += ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'"]
    p = subprocess.run(PY + cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    got = len(list(out.glob("f*.png")))
    print(f"{lang} {name}: exit {p.returncode}, {got} shots", flush=True)
    if p.returncode:
        print(p.stdout[-400:], p.stderr[-400:], flush=True)
    if p.returncode or not got:
        return 1
    (out / STAMP).write_text(rom)
    return 0


def flows(langs, names):
    todo = [r for r in rows("flows.tsv") if not names or r[0] in names]
    if names and len(todo) != len(names):
        sys.exit("not in flows.tsv: " + ", ".join(set(names) - {r[0] for r in todo}))
    with ThreadPoolExecutor(JOBS) as ex:
        return max(ex.map(lambda job: flow(*job), [(lang, r) for r in todo for lang in langs]))


def load(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def differs(a, b, share=CHANGED):
    a, b = (np.asarray(x).astype(int) for x in (a, b))
    return (np.abs(a - b).max(axis=2) > 24).mean() > share


def save(image, lang, kind, name):
    path = QA / {"en": "tour", "jp": "tour_jp"}[lang] / kind / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def around(b, ox, oy, wide=256, high=239):
    """The box and a margin, on the screenshot, for a picture whose corner is at ox, oy."""
    return max(0, ox + b.x - 24), max(0, oy + b.y - 12), min(wide, ox + b.x + b.w + 24), min(high, oy + b.y + b.h + 12)


def text_places():
    """(box, scene, crop on the screenshot) of each box with English, found by the letters the build draws. The scene is the
    one of docs/boxes.tsv, but the ending shows its lines in another order in English. Big letters in many colours can't
    be found that way (STAGE CLEAR!!): their place follows from the lines before them in the same picture."""
    lines, origin = {ln.id: ln for ln in extract.read_lines()}, {}
    for g in redraw.read_groups():
        text = redraw.english(g, lines)
        if not text:
            continue
        if g.style not in lettering.STYLES:
            yield g, g.scene, around(g.box, *origin[g.picture])
            continue
        ink = box_check.ink_of(g, text, pictures.PICTURES[g.picture].bpp)
        best = (0, 0, 0, "")
        for scene in dict.fromkeys([g.scene, *(picture_check.STORY if g.picture == "story" else [])]):
            data = np.asarray(load(QA / "states_en" / f"{scene}.png")).astype(np.int64)
            best = max(best, (*box_check.find_ink(data[..., 0] << 16 | data[..., 1] << 8 | data[..., 2], ink), scene))
            if best[0] == 1:
                break
        share, ox, oy, scene = best
        if share < 1:
            raise SystemExit(f"{g.name}: only {share:.1%} of its letters are visible in {scene}")
        origin[g.picture] = ox, oy
        yield g, scene, around(g.box, ox, oy)


def grid(images, cols):
    w, h = images[0].width + 4, images[0].height + 4
    sheet = Image.new("RGB", (cols * w - 4, -(-len(images) // cols) * h - 4), (90, 0, 90))
    for k, image in enumerate(images):
        sheet.paste(image, (k % cols * w, k // cols * h))
    return sheet


def flow_sheets(name):
    files = sorted(f.name for f in (QA / "flows_en" / name).glob("f*.png"))
    if not files or files != sorted(f.name for f in (QA / "flows_jp" / name).glob("f*.png")):
        raise ValueError(f"{name}: the two languages have other frames: run `tour.py flows {name}`")
    changed, same, seen = [], [], set()
    for f in files:
        pair = [load(QA / f"flows_{lang}" / name / f) for lang in ROMS]
        en, jp = map(np.asarray, pair)
        where = (en != jp).any(axis=2)
        if not where.any():
            if not same or differs(pair[0], same[-1][0]):
                same.append(pair)
            continue
        look = hashlib.sha1(where.tobytes() + en[where].tobytes() + jp[where].tobytes()).digest()
        # when the two runs are a frame apart, a blinking cursor makes every shot new; the smallest text, one line in the
        # password window, is 1.4% of the screen
        if look not in seen and (not changed or differs(pair[0], changed[-1][0], .008)):
            changed.append(pair)
        seen.add(look)
    for n in range(0, len(changed), 2):
        for i, lang in enumerate(ROMS):
            save(grid([pair[i].resize((512, 478), Image.Resampling.NEAREST) for pair in changed[n:n + 2]], 1),
                 lang, "flow", f"{name}_{n // 2 + 1}")
    for n in range(0, len(same), 9):
        save(grid([pair[0] for pair in same[n:n + 9]], 3), "en", "same", f"{name}_{n // 9 + 1}")


def sheets():
    old = [str(d.relative_to(ROOT)) for lang in ROMS
           for d in (QA / f"states_{lang}", *(QA / f"flows_{lang}" / r[0] for r in rows("flows.tsv")))
           if not (d / STAMP).exists() or (d / STAMP).read_text() != rom_hash(lang)]
    if old:
        raise SystemExit("not shot on the ROM as it is now, run `tour.py scenes` or `flows`: " + ", ".join(old))
    for folder in (QA / "tour", QA / "tour_jp"):
        for old in folder.rglob("*.png"):
            old.unlink()
    for name, *_ in rows("scenes.tsv"):
        for lang in ROMS:
            save(load(QA / f"states_{lang}" / f"{name}.png"), lang, "scene", name)
    for g, scene, place in text_places():
        for lang in ROMS:
            cut = load(QA / f"states_{lang}" / f"{scene}.png").crop(place)
            save(cut.resize((cut.width * 3, cut.height * 3), Image.Resampling.NEAREST), lang, "text", g.name)
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(flow_sheets, [r[0] for r in rows("flows.tsv")]))
    print("sheets:", {kind: len(list((QA / "tour" / kind).glob("*.png"))) for kind in ("scene", "text", "flow", "same")})
    return 0


def review():
    """Sends every sheet without a current verdict to the review agent, in sets that run at the same time; then the gate."""
    gate, manifest, verdicts = str(Path(SCRIPTS) / "qa_gate.py"), "work/qa/manifest.tsv", "work/qa/verdicts"
    if subprocess.run(PY + [gate, "init", manifest, "work/qa/tour", "--glob", "*.png", "--build", ROMS["en"]], cwd=ROOT).returncode:
        return 1
    p = subprocess.run(PY + [gate, "todo", manifest, verdicts, "--size", "50", "--out-dir", "work/qa/chunks"], cwd=ROOT,
                       stdout=subprocess.PIPE, text=True, encoding="utf-8")
    chunks = [ln.strip() for ln in p.stdout.splitlines() if ln.strip().endswith(".txt")]

    def send(chunk):
        return subprocess.run(PY + [str(Path(SCRIPTS) / "vqa.py"), AGENT, chunk, "--verdicts", verdicts, "--brief",
                                    "docs/visual-qa-brief.md", "--glossary", "glossary.md", "--jp", "work/qa/tour_jp",
                                    "--jobs", "4"], cwd=ROOT).returncode
    with ThreadPoolExecutor(3) as ex:
        failed = p.returncode or any(list(ex.map(send, chunks)))
    return int(bool(failed)) or subprocess.run(PY + [gate, "check", manifest, verdicts, "--polish", "docs/polish.md"], cwd=ROOT).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("scenes", "flows", "sheets", "review"))
    ap.add_argument("names", nargs="*", help="en or jp (default: both), and flow names")
    a = ap.parse_args()
    langs = [n for n in a.names if n in ROMS] or list(ROMS)
    if a.what == "scenes":
        return scenes(langs)
    if a.what == "flows":
        return flows(langs, [n for n in a.names if n not in ROMS])
    return review() if a.what == "review" else sheets()


if __name__ == "__main__":
    sys.exit(main())
