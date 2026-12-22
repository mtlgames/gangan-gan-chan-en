# Gotchas for the skill (reference file it belongs in: fact)

- setup.md: the template's `.gitignore` has `tools/*/` without `!tools/emu-config/`, so the committed emulator settings
  are ignored until that line is added.
- setup.md: `doctor.py` fails "hook committed" until `tools/hooks/pre-commit` is in git, so commit the wiring first and
  flip phase 0's `passes` in a second commit.
- pipeline.md: a small action game can have no strings at all (every line pre-drawn). Phases 4-6 then mean tile sheets,
  redraw areas and a line list, and `boxes.py`, `textcover.py` and `jp_left.py` have nothing to read.
- graphics.md: `tiles.py sweep` sheets are 128 px wide, one per bank; joining 6 side by side at 2x (`tools/bank_sheets.py`
  here) let one reader survey a 1 MiB ROM in about 20 images. Sprite banks need a pass as WxH-tile cells too.
- emulator-qa.md: a warp can end its own run: log SCENE_OK, wait until the scene has held N frames, then `L.stop()`. The
  state and shot are of a settled screen, `--frames` is only a limit, and 89 scenes took under 4 minutes on shared slots.
- emulator-qa.md: a passing scene flag isn't proof of the picture. Reading all 89 shots in 3 sheets found a message on a
  secret screen and three "different" demos that were one stage; the flags were green for both.
- emulator-qa.md: overlay and effect dispatchers (a jump table indexed by one RAM byte) hide screens a tour never meets:
  warp to every index, not only the ones seen.
- emulator-qa.md: `ppudump.lua` writes nothing, with exit 0, when `DUMP_AT` is past the route's last frame.
- pipeline.md: an identity build that keeps the original bytes of unedited blocks doesn't test the packer or the pointer
  writer. A second build that repacks and moves every block and blanks the old copies, compared shot by shot with the
  original, does (`tools/moved_check.py` here, 13 s).
- emulator-qa.md: a repacked block unpacks at another speed, so a scrolling scene can be a frame off from the original:
  compare such a window at rest, not by exact pixels while it moves.
