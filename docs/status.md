# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (not started). Last build: unmodified copy of the original ROM (2026-12-23).
- **Done:**
  - Phase 0, setup (2026-12-23). Check: `tools/doctor_check.py`.
  - Phase 1, recon (2026-12-23): notes in `docs/re/` (start with `graphics.md`). Check: `tools/check.py`, which tests
    the notes' addresses against the ROM. No earlier English patch exists (web search; Data Crystal lists the game only
    as a translation request).
  - Phase 2, debug tool (2026-12-23): 89 scenes from a cold boot, each with a state and proof shot in `work/states/`.
    Check: `tools/debug/regen.py`. How to use it, and every variable: `docs/re/scenes.md`. All proof shots read by eye:
    no Japanese beyond the 16 survey rows; every result banner and the bonus results are already English.
- **What recon changes for the plan:** the game has no text strings and no Japanese font. All Japanese is pre-drawn
  tiles, 16 redraw jobs, so:
  - no string viewer: `tools/debug/survey_scenes.tsv` maps each redraw job to the scenes that show it;
  - phase 4 extracts tile sheets and maps (plus a table of the Japanese lines), not a script;
  - phase 5 needs no VWF or text engine: the spike is one redrawn card through the build, and "boxes" are the redraw areas;
  - phase 6 is a short line list to translate and 16 drawings; the credits are already English.
- **Next:** phase 3: unpack the text blocks and sheets, repack them unchanged, and test that the ROM comes out
  byte-identical (`tools/lz.py` packs differently from the original, so keep the original bytes of an unedited block).
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Start independent runs in parallel, put many shots or probes into one run, and never wrap `emu.py` in `timeout`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. For phase 6, D5 keeps the Japanese logo only if there is no official
  English version: an auction listing spells it "GANGAN GANCHAN" in Latin letters, so check the box art first.
