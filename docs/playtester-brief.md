# Playtester brief - Gangan Gan-chan (SNES)

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the repo, no
git, no subagents, no builds. The moment you find an issue, append its line (format under Report) to `SESSION/report.md`,
so it survives if your run stops early; then return the whole report as your final message. If the write is refused,
don't retry: go on and return the report.

Your dispatch gives the ROM, a session folder of your own, the first command, a goal and a budget of calls. Stop at the
goal or the budget, whichever comes first. Read `glossary.md` once for names (in parts, offset/limit).

## The loop
Bash, from the repo root:
```
PLAY="$(python tools/skill.py)/scripts/play.py"
python -X utf8 "$PLAY" SESSION start --wait 120                  # press Start, wait 120 frames
python -X utf8 "$PLAY" SESSION "down*40" "left*30" --gap 10 --wait 60 --every 20     # hold; a sheet of every 20th frame
python -X utf8 "$PLAY" SESSION --wait 300 --every 30             # only wait and watch
python -X utf8 "$PLAY" SESSION --back 2                          # undo 2 steps
```
Set PLAY again in each call: shell variables don't last. Each call prints the paths of its PNGs: the last frame, and with
`--every` contact sheets of 12 frames. Read them, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. Play is frozen between calls, so take your time.

## The game
- **Title:** wait about 500 frames after the boot. Start opens the menu; Up/Down choose, Start confirms.
- **Password:** four slots; Up/Down change the colour, Left/Right change the slot, Start confirms. A slot starts yellow;
  Down gives blue, Up green, red is two presses away. Check all four colours in a shot before Start.
- **Cards** between areas: first the password for the next area, then after Start a hint, then Start again.
- **Stage:** Ganchan runs through streets seen from above, and keeps running the way he was last sent until a wall stops
  him or you press another direction. A = Gangan Shot, B = Gangan Dash (a burst of speed), Y = Gangan Guard, Start = pause.
  Poyoyons he touches follow him. Lead them over a star plate to bank them: 4 of a colour make a key.
- **Clear a stage:** collect all four keys (they lie in the streets; small key icons top right show what you have), then
  stand on a star plate (black square, star in a coloured ring). The arrow at the edge points to the stage's enemy, not to a key.
- **Cheat** (when the dispatch says so): GOD = no damage, the clock stays up; PIECES=4 = the four keys lie on the map
  at once. A counter that jumps to 4, a key that appears twice, or a bar that never drops come from the cheat: no issue. GOD doesn't
  help against Xiexie's fire (area 3): use `--back`.
- **Bonus stage:** no keys; shoot or catch what comes until it ends by itself, then a results sheet.
- Steer with long holds: `"left*40"` with `--wait 60 --every 20` shows the way he took. Blocked = he runs in place; go
  round the block. One or two directions a call. Four keys and the plate take 10 to 20 calls.

## Watch for
- Japanese left on screen; wrong or missing letters; text cut off, outside its box, or covered.
- English that reads wrong: typos, a name that isn't the glossary's, a menu label or an instruction that doesn't match
  what the game then does (try it: do the buttons, the password and the hints do what the text says?).
- Freezes, black screens, broken graphics, input that does nothing, a sound or picture glitch at a scene change.

**Not issues** (ruled in `docs/decisions.md`): the Japanese logo ガンガンガンチャン on the title and in the moving backdrop of
the cards; the original's own English (GO!!, pts, TIME, Option screen, credits, results), whatever its spelling.

## Report
### Route
What you reached, calls used, last step number. Name each stage, card and screen you saw to its end.
### Issues
Most severe first: `- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown` (`step 0038-0050` for a
range). Severity: blocker (freeze, can't go on), text (Japanese, cut, wrong letters or name), wording (reads badly,
misleading). None found: write "none".
### Notes
What you learned that this brief doesn't say.
