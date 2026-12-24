# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done: v1.0 published on GitHub (2026-12-24, D13), after a human QA session with no reports.
  Last build: `build/ganchan_en.sfc`, 2 MiB, CRC32 and SHA-1 in the zip's README, sha1 `55667364...`.
- **Done:**
  - Phase 0, setup (2026-12-23). Check: `tools/doctor_check.py`.
  - Phase 1, recon (2026-12-23): notes in `docs/re/` (start with `graphics.md`). Check: `tools/check.py`, which tests
    the notes' addresses against the ROM. No earlier English patch exists (web search; Data Crystal lists the game only
    as a translation request).
  - Phase 2, debug tool (2026-12-23): 89 scenes from a cold boot, each with a state and proof shot in `work/states/`.
    Check: `tools/debug/regen.py`. How to use it, and every variable: `docs/re/scenes.md`. All proof shots read by eye:
    no Japanese beyond the 16 survey rows; every result banner and the bonus results are already English.
  - Phase 3, identity build (2026-12-23): `tools/parts.py` takes out the 24 parts that hold Japanese (sheets, maps, story
    line table, sprite list) and puts them back; `build.py` uses it. Unedited = the original ROM, byte for byte. Check:
    `tests/test_identity.py`, which also covers edits in place and moves to the second MiB. In the emulator:
    `tools/moved_check.py` (every packed block repacked and moved, eight screens the same as the original).
  - Phase 4, extract (2026-12-23): 17 pictures as PNGs in the game's colours (`tools/extract.py`, `tools/pictures.py`)
    and 63 Japanese lines with their boxes in `script/lines.tsv`; English pictures in `gfx/` go into the build. Rules for
    a redraw: `docs/re/graphics.md` §Pictures. Check: `tests/test_extract.py` (PNGs back to the original ROM, every
    survey row, part and tile accounted for). In the emulator: `tools/debug/picture_check.py`.
  - Phase 5, lettering and marker build (2026-12-23): four free fonts (`docs/fonts.md`), `tools/lettering.py` (text to
    pixels), `tools/redraw.py` (the `en` column of `script/lines.tsv` into the pictures) and 45 measured boxes in
    `docs/boxes.tsv`. Check: `tools/box_check.py`: every line shows its id in the running game, no letter covered, and a
    stress ROM with every glyph and a crowded pause list. The pause sheet can now grow; the how-to stage's second map is
    handled (`docs/re/graphics.md`).
  - Phase 6, translate (2026-12-23): 57 lines in English, 15 pictures redrawn in `gfx/`; the logo (title and card backdrop,
    6 lines, 2 pictures) stays Japanese (D10). Names: D11 and `glossary.md`. The ending's line order changed (D12). Check:
    `tools/translate_check.py` (lint, both reviews passed on this text, pictures up to date and in the build). Reviews:
    `tools/review.py batch story`; small findings and their rulings: `docs/polish.md`.
  - Phase 7, insert and check (2026-12-23): `parts.repack` logs every write with the bytes it replaces, and
    `tests/test_writes.py` compares the build with the original: no byte outside `tools/allowed_ranges.txt`, no unlogged
    or doubled write, every part read back through the game's own pointers, the Japanese logo and all other cells and
    tiles unchanged. Check: `tools/insert_check.py` (`tools/check.py`, `tools/translate_check.py`, cold boot; 10 s).
    It doesn't look at the English on the screens: that is phase 8.
  - Phase 8, QA in the emulator (2026-12-23): `tools/tour.py` shoots all 89 scenes and 17 played-out flows
    (`tools/debug/flows.tsv`: password typed by hand, retry, ending) on the build and the original. Check:
    `tools/qa_check.py`: cold boot; every English line fully visible; centred text in the middle; every scene equal to the
    original pixel for pixel outside its text (but for the random stages: demos, Endless); a verdict `ok` from the review
    agent on each of 342 sheets. The agent found all four defects planted as a test, with no false alarm. Fixed on the
    way: speech bubble 4 px off centre, wrong-password line 2 px off and its heart no longer yellow, a full stop that
    looked like a star. No save files and no variable text in this game, so no stress saves; `textcover.py` has no
    strings to read.
  - Phase 9, release (2026-12-23): seven agent playtesters played all 16 stages, the three bonus stages, 2 Players, both
    endings and every menu in one go, not by warp (`docs/bugs.md`). One bug, fixed: a band of garbage tiles under the last
    line of the second ending, which the tour's warps could not show; `warp.lua` now makes them show it. Tour repeated
    on the fixed build. Check: `tools/release.py --version 1.0 --force`. The zip's README is `docs/patch/README.md`, the
    project page's pictures are in `docs/screenshots/`.
- **What recon changes for the plan:** the game has no text strings and no Japanese font. All Japanese is pre-drawn
  tiles, 16 redraw jobs, so there is no string viewer: `tools/debug/survey_scenes.tsv` maps each redraw job to the scenes
  that show it.
- **Next:** player reports (`gh issue list --label bug`). `tools/clean.py` removed the emulator, `build/` and the shots in
  `work/`: fetch the tools again with AGENTS.md, line Setup. If the build changes: AGENTS.md, line Tour, then play what changed and add
  a round to `docs/bugs.md`, then `tools/release.py` with a new version. The original's shots
  (`work/qa/states_jp/`, `work/qa/flows_jp/`) went with the cleanup: shoot them again first, `tools/tour.py scenes jp` and
  `... flows jp`.
- **Tight spots when a line changes:** the story sheet is full (213 of 213 tiles), the tagline too (144 px);
  `tools/redraw.py` and `build.py` say what doesn't fit.
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Start independent runs in parallel, put many shots or probes into one run, and never wrap `emu.py` in `timeout`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Good to know: the logo stays Japanese by D5, as no official English version
  turned up (D10 says where was looked and how to switch to an English one). An enemy of the bonus stages wears a helmet
  with an emblem that looks like a swastika: the original's art, left alone. The patch was tested in Mesen only, not on a
  console.
