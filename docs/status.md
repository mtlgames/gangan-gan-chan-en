# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started). Last build: byte-identical to the original ROM, smoke ok (2026-12-23).
- **Done:**
  - Phase 0, setup (2026-12-23). Check: `tools/doctor_check.py`.
  - Phase 1, recon (2026-12-23): notes in `docs/re/` (start with `graphics.md`). Check: `tools/check.py`, which tests
    the notes' addresses against the ROM. No earlier English patch exists (web search; Data Crystal lists the game only
    as a translation request).
  - Phase 2, debug tool (2026-12-23): 89 scenes from a cold boot, each with a state and proof shot in `work/states/`.
    Check: `tools/debug/regen.py`. How to use it, and every variable: `docs/re/scenes.md`. All proof shots read by eye:
    no Japanese beyond the 16 survey rows; every result banner and the bonus results are already English.
  - Phase 3, identity build (2026-12-23): `tools/parts.py` takes out the 23 parts that hold Japanese (sheets, maps, story
    line table, sprite list) and puts them back; `build.py` uses it. Unedited = the original ROM, byte for byte. Check:
    `tests/test_identity.py`, which also covers edits in place and moves to the second MiB. In the emulator:
    `tools/moved_check.py` (every packed block repacked and moved, eight screens the same as the original).
- **What recon changes for the plan:** the game has no text strings and no Japanese font. All Japanese is pre-drawn
  tiles, 16 redraw jobs, so:
  - no string viewer: `tools/debug/survey_scenes.tsv` maps each redraw job to the scenes that show it;
  - phase 4 extracts tile sheets and maps (plus a table of the Japanese lines), not a script;
  - phase 5 needs no VWF or text engine: the spike is one redrawn card through the build, and "boxes" are the redraw areas;
  - phase 6 is a short line list to translate and 16 drawings; the credits are already English.
- **Next:** phase 4: turn the parts into editable files (PNG sheets, maps, a table of the Japanese lines per survey row)
  with a roundtrip test (encode(decode(part)) = the part's bytes) and a test that all 16 survey rows are covered. Feed
  edited files to the build through `load_edits()` in `build.py`. The palettes aren't parts yet: a PNG needs them only
  for display. Code-built card maps (`hint-*`, `pw-card`, `area`) have no map in ROM: read their layout from the state.
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Start independent runs in parallel, put many shots or probes into one run, and never wrap `emu.py` in `timeout`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. For phase 6, D5 keeps the Japanese logo only if there is no official
  English version: an auction listing spells it "GANGAN GANCHAN" in Latin letters, so check the box art first.
