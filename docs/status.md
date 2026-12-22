# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started). Last build: byte-identical to the original ROM, as no line has English yet (2026-12-23).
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
- **What recon changes for the plan:** the game has no text strings and no Japanese font. All Japanese is pre-drawn
  tiles, 16 redraw jobs, so:
  - no string viewer: `tools/debug/survey_scenes.tsv` maps each redraw job to the scenes that show it;
  - phase 6 is a short line list to translate and 16 drawings; the credits are already English.
- **Next:** phase 6. Research names first (Kaoru, Gan-chan, Tsutan, Kage, Hyby, Sheishei, Poyoyon; box art and the
  official spelling for the logo, D5), fill `glossary.md`, then the `en` column (rules: top of `tools/redraw.py`), run
  `tools/redraw.py` and look at the result in the game. It needs `tools/batches.py` for the phase check. 63 lines are one
  batch: no parallel translators, but do run the reviewer. To decide or draw:
  - tagline: "SUPER COMICAL ACTION GAME" is 161 px in the bold font, the pill has 144. Draw narrow capitals (5 px wide,
    10 high, 2 px strokes, like the Japanese), which come to about 143;
  - logo: `ARTS["logo"]` is a plain ringed version; make it livelier (slant, bounce, dots) like the original;
  - backdrop: at most 73 different tiles; `encode()` says when it is too much;
  - how-to buttons: "Gan-Gan Guard" is 87 px in bold, the box 75: it fits in the plain 6x13 font (75);
  - pause line 5 has only 80 px; story lines share about 850 px (`docs/re/graphics.md` §Boxes).
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Start independent runs in parallel, put many shots or probes into one run, and never wrap `emu.py` in `timeout`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. For phase 6, D5 keeps the Japanese logo only if there is no official
  English version: an auction listing spells it "GANGAN GANCHAN" in Latin letters, so check the box art first.
