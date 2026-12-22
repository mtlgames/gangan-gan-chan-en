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
- graphics.md: extract graphics text as the screen shows it, not as a sheet: an indexed PNG with value = palette x 16 +
  colour holds tile and palette of every cell. Re-encoding every cell and comparing video memory proves the way back
  before anything is drawn (`tools/pictures.py`, `tools/debug/picture_check.py` here).
- graphics.md: list the sheet tiles no known map shows. That turned up a second map (the title tagline) recon had missed.
- emulator-qa.md: `L.dump_ppu` right before `L.stop()` in the warp script gives video memory for every scene in the same
  run; dumping from the saved states afterwards took twice as long.
- pipeline.md: with text drawn as tiles, the marker build is a generator plus a table of boxes, and the gate can be
  automatic: compare video memory cell by cell with the marker picture, then find the letters' pixels on the screenshot in
  one colour (`tools/box_check.py` here). 100% found = no frame, sprite or screen edge covers a letter.
- graphics.md: a stage can have a second map that the game copies cells or blocks from while it runs. A redraw that frees
  tiles must change that one too: here one stray tile showed only in the last scene of the how-to demo. Check a picture in
  its last state as well as its first, and look at other records that share the tile sheet before calling a tile free.
- graphics.md: marker texts that all begin "[pause." share tiles, so they don't stress the tile budget; a second ROM with
  different text to the full width does.
- graphics.md: X.org misc-fixed (6x13, 6x13B, 5x7; public domain) trimmed to proportional widths suits the thin 12 px
  lettering of SNES cards; its bold m, w, M, W need redrawing wider.
- emulator-qa.md: a repacked block unpacks at another speed, so a scrolling scene can be a frame off from the original:
  compare such a window at rest, not by exact pixels while it moves.
- translation.md: `batches.py pairs` lists lines by id and drops the note, so a reviewer called an ending "scrambled" whose
  lines are shown in another order. Give reviewers the lines in display order with a "where" note (`tools/review.py`).
- translation.md: no-subagent reviews: one script that builds the prompt (brief, glossary, lines) and records the verdict
  with `qa_gate.py verdict` makes a re-review after each fix cheap.
- platform-snes.md: Super Famicom booklet scans often name every enemy; the game itself may spell a name in Latin letters
  (here GANCHANS on the Option screen). Look there before romanising.
- pipeline.md: `romdiff.py --writes` also accepts changes outside the allowed ranges when a write covers them, so run it
  twice: ranges without the log, then the log without ranges. Pointers that share a bank byte must be logged once, or
  they count as overlapping writes.
- emulator-qa.md: run the tour on both ROMs and compare the shots by program first. Here 52 of 89 scenes were the same
  pixel for pixel, and masks for the text boxes covered most others, so reviewers only had to look at what differs.
- emulator-qa.md: `vqa.py` zooms small sheets but doesn't split large ones. Nine 256x239 frames beside their original came
  back "unreadable at sheet scale" 38 times; two frames at 2x (about 1030x960 a pair) were read letter by letter.
- emulator-qa.md: attract-mode demos replay buttons against a random stage. A patch that shifts unpacking by one frame can
  turn a demo into YOU LOSE; shift the original by a few frames too before calling it a bug.
- emulator-qa.md: plant defects in a few sheets (Japanese pasted back, a clipped word, a wrong tile) and send them with good
  ones under the same brief: a cheap proof that a round of "0 issues" means something.
- graphics.md: misc-fixed's full stop is a 3x3 plus. On a star field it reads as a star; use a 2x2 square.
- emulator-qa.md: `qa_gate.py init --build` can't tell that a sheet was put together from an older build's frames. Stamp
  each folder of frames with the ROM's hash and refuse to make sheets from others (`tools/tour.py` here).
- emulator-qa.md: `qa_gate.py todo` prints CRLF on Windows: `for f in $(... todo)` in Git Bash needs `| tr -d '\r'`.
- emulator-qa.md: a warp from a cold boot has clean memory, a played game what the last stage left there. A redraw that
  writes less than the original (here a shorter line list) shows that junk only in real play: 342 passed sheets missed a
  garbage band the playtester saw at once. Let the warp fill the page buffer with junk before the game builds it.
- emulator-qa.md: a cheat script for `play.py` must keep no state (it starts anew each step from a savestate): hang its
  writes on a routine the stage runs every frame. A cheat that holds a counter also changes it before the stage starts.
- emulator-qa.md: `play.py` and `emu.py` time out (exit 124) when many agents share the slots; the session is unchanged,
  the same call works again. `box_check.py` took 4 minutes instead of 70 s beside seven playtesters: run gates after them.
- pipeline.md: `build.py` that leaves an unchanged file alone lets release gates that build and read it run at once.
