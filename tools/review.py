"""Independent reviews of the English by the review agent of docs/decisions.md (D8), and their verdicts.

    python -X utf8 tools/review.py batch|story ...      run these reviews, at the same time (about a minute)
    python -X utf8 tools/review.py check                exit 0 only if both passed on the English as it is now

batch = line by line (docs/reviewer-brief.md), story = straight through (docs/story-reviewer-brief.md). Reports go to
work/review/, verdicts to work/qa/<kind>/, where the skill's qa_gate.py ties each one to the text it was given. The agent
can't open files, so its prompt holds the brief, the rules and the lines.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
GATE = Path(SCRIPTS) / "qa_gate.py"
AGENT = "claude:claude-opus-5-6:high"
BRIEFS = {"batch": "reviewer-brief.md", "story": "story-reviewer-brief.md"}
CHAPTER = "01_the_whole_game"
CONTEXT = """The game has no strings: each id is one line of a picture, and the lines of one picture (same name before the
dot) are read together. A sentence is spread over them, so judge the lines of a picture as one text. The file lists them in
the order the player reads them in English; ids can be out of order (the ending), and that is right. Format:
`>> id | note: where it is shown | JP`, English below; "\\n" is a line break. Each line must fit a width in pixels, and
most are near it: letters are about 6 px wide, a line on a card holds about 17. Prefer suggestions no longer than the
line they replace. Lines in keep_jp.txt have no English on purpose. docs/polish.md lists small points already ruled on."""


def run(*cmd, **kw):
    return subprocess.run(PY + list(map(str, cmd)), cwd=ROOT, text=True, encoding="utf-8", **kw).returncode


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def write_lines(kind):
    return run("tools/batches.py", "chapters", "--out", f"work/qa/{kind}/chapters")


def review(kind):
    folder, report = f"work/qa/{kind}", f"work/review/{kind}.md"
    if write_lines(kind) or run(GATE, "init", f"{folder}/manifest.tsv", f"{folder}/chapters", "--glob", "*.txt"):
        return 1
    rules = ["glossary.md", "docs/synopsis.md", "docs/style-reference.md", "script/keep_jp.txt", "docs/polish.md"]
    prompt = "\n\n".join([read(f"docs/{BRIEFS[kind]}"), "Everything you need is below; don't open files.", CONTEXT,
                          *(f"# {path}\n{read(path)}" for path in rules),
                          "# The lines\n" + read(f"{folder}/chapters/{CHAPTER}.txt")])
    (ROOT / report).parent.mkdir(parents=True, exist_ok=True)
    return (run(Path(SCRIPTS) / "review_agent.py", AGENT, "--out", report, input=prompt)
            or run(GATE, "verdict", report, f"{folder}/verdicts/{CHAPTER}.tsv"))


def check():
    """The lines are written again first, so an edit after the review shows as a changed sheet."""
    return max(write_lines(kind) or run(GATE, "check", f"work/qa/{kind}/manifest.tsv", f"work/qa/{kind}/verdicts",
                                        "--polish", "docs/polish.md") for kind in BRIEFS)


def main():
    kinds = sys.argv[1:]
    if kinds == ["check"]:
        return check()
    if not kinds or set(kinds) - set(BRIEFS):
        sys.exit(__doc__)
    with ThreadPoolExecutor(2) as ex:
        return max(ex.map(review, kinds))


if __name__ == "__main__":
    sys.exit(main())
