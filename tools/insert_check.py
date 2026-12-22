"""Phase 7 check: the English is in the ROM, fits, is reviewed, and nothing else changed. Under a minute.

    python -X utf8 tools/insert_check.py

At the same time: tools/check.py (tests, lint, ROM compared with tools/allowed_ranges.txt and the write log), and
tools/translate_check.py (builds build/ganchan_en.sfc; both reviews, docs/polish.md ticked, pictures up to date) followed
by a cold boot of that build. Logs: work/qa/insert/. Exit 0 only when every step passes.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "work" / "qa" / "insert"
CHECK = ("check", ["tools/check.py"])
TRANSLATE = ("translate", ["tools/translate_check.py"])
SMOKE = ("smoke", [str(Path(SCRIPTS) / "emu.py"), "build/ganchan_en.sfc", "--out", "work/qa/smoke",
                   "--route", "tools/routes/boot.txt", "--smoke"])


def chain(steps):
    """Runs steps in order, stops at the first that fails."""
    for name, cmd in steps:
        log = LOGS / f"{name}.log"
        with log.open("w", encoding="utf-8") as f:
            code = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
        print(f"{name}: {'ok' if code == 0 else f'FAILED (exit {code}), see {log.relative_to(ROOT)}'}", flush=True)
        if code:
            return code
    return 0


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as ex:
        failed = any(list(ex.map(chain, ([CHECK], [TRANSLATE, SMOKE]))))
    print("insert check:", "FAILED" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
