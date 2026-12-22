# Bugs: findings of the playtests

One line per finding, ticked once it is fixed or ruled. `tools/release.py` stops while a box is empty, or when the newest
"Played build" isn't the one it packs: after a change to the build play what changed, then add a line here.

## Round 1, 2026-12-23: the whole game, seven agent playtesters

Brief: `docs/playtester-brief.md`. Sessions with every shot: `work/playtest/`. All in play, not by warp, with no damage
and the keys laid out (`tools/debug/playtest.lua`), but for `menus` (no cheats) and `honest` (no damage only).

Played build: `8a35eb186f9727a053a334025c9dc29fd1f05d57`

| Session | Played |
|---|---|
| area1 | New Game, stages 1-1 to 1-4, bonus stage and results, both cards of area 2, start of 2-1 |
| area2 | password, stages 2-1 to 2-4, bonus stage and results, both cards of area 3, start of 3-1 |
| area3 | password, stages 3-1 to 3-3 and the start of 3-4; `area3b`, on the build of round 2: 3-4, bonus stage and results, both cards of area 4, start of 4-1 |
| area4 | password, stages 4-1 to 4-4, credits, speech bubble, both cards of the second loop, start of its first stage |
| loop2 | password of the second loop, stages 4-1 to 4-4, second ending, secret password entered at the title |
| menus | how-to and demo, Option, wrong passwords, 2 Players (a match to DRAW), all lives lost twice |
| honest | stage 1-1 with every key earned, the three buttons, two of the pause list's combinations |

- [x] loop2 0062 - text - last story screen of the second ending: a band of garbage tiles under "happily ever after." -
  fixed: the English list of story lines (D12) left out the original's last entry, so the game didn't write rows 59-63 of
  its page and showed what the last stage had left there. `extract.story_table()` now refuses a list that doesn't fill the
  page. The tour missed it because a warp from a cold boot has clean memory: `warp.lua` now fills the page with junk first,
  which shows the band on the old build and nothing on the new one or the original.
- [x] menus 0009 - wording - password help: "Start Button / and you're set!" has no verb - ruled: stays, the review of
  phase 6 chose it (`docs/polish.md`, pw-help.4); the girl talks like that (「で決定だよっ！」).
- [x] honest 0056, 0074 - wording - pause list: two of each colour, or four blue among others, set off no power - ruled: the
  game's own rule, which the patch doesn't touch; both tries were mixed lines, and the list shows its colours in order. The
  Japanese list explains no more.
- [x] area1 0075 - text - clock of stage 2-1 goes from 090 to 099 - ruled: made by the cheat, which holds the tens at 9.
  Without it the stage starts at 090 and counts down, on the build and on the original.
- [x] area1 0071 - note - an enemy of the bonus stage wears a helmet with an emblem that looks like a swastika - ruled: the
  original's sprite, left as it is; told the owner in `docs/status.md`.

## Round 2, 2026-12-23: the fixed ending

Nothing else in the ROM changed: the two builds differ only in the list of story lines (`$82:9F20`) and the checksum.
Played on from the last CLEAR! of session loop2 (step 0056) to END and the secret password: no band, all six screens right.

Played build: `556673645e9c46143763b17cff147a4a889148d7`
