# Scene flow and the debug tool

**Verified** by the warps in `tools/debug/warp.lua` (every scene of `tools/debug/scenes.tsv` reached from a cold boot, with
a proof shot in `work/states/`), except where marked guess.

## Reaching a screen

- One scene, with frames: `python -X utf8 tools/debug/explore.py SCENE[:FRAMES[:EVERY]] ...` -> `work/qa/explore/SCENE/`.
- States and proof shots: `python -X utf8 tools/debug/regen.py [SCENE ...]` -> `work/states/`. No name = all of them.
- `--var GOD=1` (explore, emu.py): no damage, lives and clock stay up.
- What the game shows between scenes (menus worked by hand, a password typed in, retry, the fades of the ending):
  `tools/debug/flows.tsv`, run on both ROMs by `tools/tour.py flows`.
- **Demos, how-to and Endless aren't repeatable across builds:** the art unpacks a frame sooner or later, which moves the
  random numbers. A demo replays buttons against that, so it can end in YOU LOSE. The original does too: with
  `--var DEMO_CUT=n` (the frame its how-to is cut short; it matters from about 115) it lost at 141 and 143, not at 140,
  142, 144, 145, 160, 200. All other scenes are the same pixel for pixel outside the redrawn text.
- `tools/debug/survey_scenes.tsv` says which scene shows each Japanese row of `graphics.md`.
- There is no string viewer: the game has no strings (`text.md`). That map takes its place.
- No saves or SRAM, so no save editor. A password only picks a story step and loop, which the warp writes directly.

## Main loop, `$80:954B`-`96BC`

- `$80:9587` title (`$82:A0A4`), then the attract mode: how to play (stage `$19`), then a demo from table `$80:96EE`
  (`1A 1B 1C`), counter `$17A6` (all three have the same stage record, so they look alike). The title waits `$180E` frames first.
- `$019A` = title choice, read at `$80:958B`: `$80` new game, `$81` password (`$83:9008`), `$82` stage `$20` (hidden
  "Endless"), `$83` 2 Players (area select `$82:B0CB`, then stage `$11`-`$14` from table `$80:96EA`), `$84` Option
  (`$83:958F`).
- `$80:9637` = one step of the story game: reads step `$1785` from the table at `$80:96D2`:

| Step | 0 | 1-4 | 5 | 6 | 7-A | B | C | D-10 | 11 | 12 | 13-16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Value | `80` | `01`-`04` | `15` | `81` | `05`-`08` | `16` | `82` | `09`-`0C` | `17` | `83` | `0D`-`10` | `FF` |
| Scene | card 0 | city | bonus 1 | card 1 | Hawaii | bonus 2 | card 2 | China | bonus 3 | card 3 | Egypt | ending |

- `$8x` = card (`$82:B002`) for area `$17A9` = x: the password reminder (`$180E` = `FF`), then after Start the hint
  (`$180E` = 0). `$01CA` not 0 skips the reminder; a new game sets it for card 0 only.
- `$17AD` = loop (0 = first). The ending `$82:88F7` checks it: 0 = credits, then the "loop 2" bubble (`$82:8AD1`);
  otherwise `$82:928D` = parade, story text, END and the secret password.
- `$0134` = stage number passed to the stage engine `$81:8000`.

## Title and password variables

- `$1828`: 0 logo spinning (Mode 7, matrix from `$1800`), 1 fading in, 2 menu takes input. `$184A` = menu page (0 main,
  1 New Game / Password).
- `$17AE` (from ROM byte `$FF01` = `$23`) bit 5 picks the title's graphics set (`$82:A35B`: palette and menu bank `$8B` or `$89`).
- Password table `$83:8BFB`, 4 colours each (0 yellow, 1 blue, 2 red, 3 green: they match the cards); the
  story step each one gives is at `$83:9586`: 8 passwords (4 areas x 2 loops). The 9th
  entry is the secret password of the second ending: red, yellow, blue, then the 4th slot left empty (`$FF`, the
  value of a slot the cursor never visited). It flips `$17AE` with `$22`, which swaps the title's mascot, and shows a
  message of symbols only.
- `$1806` counts down from `$78` while the wrong-password line is up.

## In a stage

| Address | Meaning |
|---|---|
| `$0800` / `$0525` | player 1 damage taken / health maximum (player 2: `+$40`); `$081B` = damage still being counted |
| `$02FC` | lives |
| `$01C5` `$019D` `$019C` | clock: hundreds, tens, ones |
| `$0640`-`$0643` | pieces per colour (4 = key); `$07F5`-`$07F8` = `FF` once each key has flown in |
| `$082F`, `$0602` | on a key panel; in the air. Clear needs all four keys, on a panel, not in the air (`$80:BD70`) |
| `$042A`, `$046A` | versus scores; at time up the higher one wins |
| `$07CF`, `$07CE` | result code and its countdown; low digit goes to `$017C`, plus 2 to the banner `$07C3` |
| `$0641`, `$0647` | bonus stage: wave (5 = over), step of its results screen (`$0A` = done, waiting) |
| `$018F` | frames left in a demo |

Banners `$07C3`: 3 / 4 = YOU WIN and YOU LOSE for the two versus sides, 5 DRAW, 6 CLEAR!, 7 YOU LOSE, 8 TIME UP!. All
English, as is the bonus results sheet (HIT RATE, PERFECT RATE, COMBO, TOTAL).

**Overlays:** when `$02FD` counts down to 0, `$82:B8F0` runs entry `$0171` of the 13 at `$82:B98C`: 7 = the pause list
(story stages), 6 = a pause that only dims (bonus and versus), the rest = item and clear effects with no text.
`$178A` = the entry this stage's pause uses.

## Endings

- Credits: a list of (time, step) bytes at `$82:91C3`, place `$1805`, step `$1800`, frames left `$1801`; the last four
  entries start at `$70`.
- Finale: step `$1800`; story text is step `$0D`, where `$1814` = 4 x group + phase (0 set, 1 fade in, 2 hold, 3 fade out),
  6 groups. Step `$16` = END and the secret password.

ROM option bytes: `$FF00` loads stage data from cartridge RAM (developer leftover), `$FF01` -> `$17AE`, `$FF02` unknown,
`$FF03` factory checksum screen. All off except `$FF01` = `$23`.

Passwords shown on the first loop's cards (R red, Y yellow, G green, B blue): Hawaii BBBG, China RRRY, Egypt GGGB.
