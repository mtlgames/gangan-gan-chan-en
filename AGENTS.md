# Gangan Gan-chan (SNES) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` (once per clone; the pre-commit hook runs the check). Emulator and tools: `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" mesen --version qa-3` (also `asar --version v1.91`, `flips --version v198`), then copy `tools/emu-config/mesen-settings.json` to `tools/mesen/settings.json`
- Build:    `python -X utf8 build.py`        -> build/ganchan_en.sfc (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this). Everything at once, with reviews, build and smoke: `python -X utf8 tools/insert_check.py` (10 s)
- ROM diff: `tests/test_writes.py` holds the build to `tools/allowed_ranges.txt`; when a new place must change, add its range there by hand from `docs/re/`
- Rebuild:  `python -X utf8 tools/moved_check.py` after a change to `tools/parts.py` or `tools/lz.py` (all packed blocks moved, screens compared with the original; 15 s)
- Extract:  `python -X utf8 tools/extract.py --boxes` -> `work/gfx/*.png` (originals) and `boxes/`. English copies go in `gfx/`; rules in `docs/re/graphics.md` §Pictures
- Pictures: `python -X utf8 tools/debug/picture_check.py` after a change to `tools/canvas.py` or `tools/pictures.py` (compares with video memory; 70 s)
- Letter:   `python -X utf8 tools/redraw.py` draws the English of `script/lines.tsv` into `gfx/*.png`; text widths: `tools/lettering.py STYLE TEXT`
- Text:     edit `en` with `python -X utf8 tools/batches.py fix FILE` (rows `id<TAB>English`), then Letter, Build, `python -X utf8 tools/review.py batch story` (two reviews, 1 min) and `python -X utf8 tools/translate_check.py`
- Boxes:    `python -X utf8 tools/box_check.py` after a change to `docs/boxes.tsv`, `fonts/`, `tools/redraw.py` or `tools/lettering.py` (marker and stress ROMs, every box seen in the game; about 70 s)
- Tour:     after any change to the build, at the same time `python -X utf8 tools/tour.py scenes en` and `... flows en` (4 minutes on busy slots), then `tools/tour.py sheets`, `tools/tour.py review` (review agent, only new or changed sheets) and `python -X utf8 tools/qa_check.py` (phase-8 check, seconds)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/ganchan_en.sfc --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Doctor:   `python -X utf8 tools/doctor_check.py` (phase-0 check: repo wiring, guard, build + smoke)
- Scenes:   `python -X utf8 tools/debug/regen.py [SCENE ...]` -> state and proof shot in `work/states/` (list: `tools/debug/scenes.tsv`; all 89 take about 4 minutes, so run in the background). Frames of one scene: `tools/debug/explore.py SCENE:FRAMES:EVERY`. Never ask the user to play to a scene.
- Release:  `python -X utf8 tools/release.py --version X.Y` (all gates, then patch + zip in `release/`; about 80 s, `--force` to redo a version; never publish without the user). Playtests: `docs/playtester-brief.md`, findings in `docs/bugs.md`
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Gangan Gan-chan (Japan).sfc` (LoROM + FastROM, 1 MiB, no SRAM, no copier header; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: this repo's own copy in `tools/mesen/` (MesenCE QA fork, release `qa-3`, https://github.com/mtlgames/MesenCE/releases/download/qa-3/Mesen_qa-3_Windows.zip; gitignored; settings in `tools/emu-config/`). Also `tools/asar/`, `tools/flips/`; versions in each `SOURCE.txt`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/lines.tsv` (every Japanese line with its box; no strings, so no `tbl/`); lines that stay Japanese: `script/keep_jp.txt`. Where its English goes: `docs/boxes.tsv`. English pictures: `gfx/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md` (all Japanese is drawn as tiles: survey in `docs/re/graphics.md`). Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Independent emulator runs and test groups go in parallel (separate `--out` folders); keep a check script to about a minute. Emulator slots are shared with other projects on this machine: a run may queue, don't raise `EMU_SLOTS`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
