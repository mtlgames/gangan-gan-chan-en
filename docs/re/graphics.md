# Graphics text survey (all Japanese in the game)

The game has **no Japanese strings and no Japanese font**: every Japanese word is pre-drawn tiles placed by a tilemap or
by sprites (`text.md` says how that was checked). Each row below is one redraw job.

`Seen` = shown by the running original (route in `scenes.md`). Sources are CPU addresses; `LZ` = compressed
(`compression.md`), the rest is raw and can be edited in place. 4bpp unless noted.

| Id | Screen | Japanese | Tiles | Map | Seen |
|---|---|---|---|---|---|
| logo | Title; spinning logo at boot | ガンガンガンチャン | `$8D:8000`-`9FFF` -> VRAM `$4000` | `$8D:BD20` (32 wide, low bytes only) | yes |
| tagline | Title, banner over the logo | スーパーコミカルアクションゲーム | in `$8D:8000`-`9FFF` | `$8D:C120` (`$80`, two rows) | yes |
| logo-bg | Hint and area cards, scrolling backdrop | ガンガンガンチャン, small and slanted | `$8E:8000` on -> VRAM `$0800` | `$8E:E600`, BG2 | yes |
| hint-0 | Card, area 0 (city) | カゲは ニンポー / コノハガクレで / 消えるから / 気をつけて！ | LZ `$8C:C130` | built in code | yes |
| hint-1 | Card, area 1 (Hawaii) | ハイビーが / 怒りだしたら / ポヨヨンを / ぶつけてくるわ | LZ `$8C:C869` | same | yes |
| hint-2 | Card, area 2 (China) | シェイシェイは / 火を吹くから / 近寄ってはダメ | LZ `$8C:CF51` | same | yes |
| hint-3 | Card, area 3 (Egypt) | ツータンの / 呪い吐息は / ポヨヨンを / 爆発させるわ！ | LZ `$8C:D4A7` | same | yes |
| pw-card | Card, password reminder, above 4 slots | パスワードだよ！ | LZ `$8C:DB44` | same | yes |
| area | 2 Players, area select | どこで遊ぶの？ / (d-pad) で選んで / スタート・ボタン / を押してね！ | LZ `$8C:DE3E` | same | yes |
| pw-help | Password entry | (left/right) でカーソル移動 / (up/down) でぽよよん選択 / スタート・ボタン / で決定だよっ！ | `$8C:8000`-`9FFF` -> VRAM `$1000` | `$85:CC80` (`$2000`), BG2 | yes |
| pw-wrong | Password entry, wrong code | まちがってるよー♥ | same sheet | same map, page 2 (`$85:D940`; page 3 is the symbols message) | yes |
| pause | Pause list (Start in a stage) | five lines, below | 2bpp `$8C:AE10`-`B60F` -> VRAM `$3600` (tiles `$C0`-`$13F`) | `$8C:B630` (`$600`) -> `$3D00`, BG3 | yes |
| howto | Attract mode, how to play | list below | LZ `$98:98C0` (stage records 24, 31) | LZ `$97:E90A` | yes |
| bubble | End of loop 1, after the credits | ２周目も / ガンバってね！ | `$9B:8000`-`BFFF` -> VRAM `$0000` | `$9B:B700` -> `$4000` | yes |
| story | End of loop 2 | list below | `$9B:C000`-`EFFF` -> VRAM `$1000`, sent in 3 strips by `$82:97AF` | `$84:F390` on, BG2 | yes |
| secret | End of loop 2, left of the password | なぞの / パスワードだよ！ | sprites, `$8C:EFB4`-`F3B3` -> VRAM `$7000` | OAM list `$82:9A85` (last 4 of 8 entries, 64x16 px) | yes |

Exact extents, by part name: `PARTS` in `tools/parts.py`. The story map is 13 lines of two tile rows (`$84:F390`-`FA0F`);
the table at `$82:9F20` places them: blank rows before the line, offset of the line in the map, `FF` ends.

**pause:** (4 red) ぽよよ～ん ストップ!! / (4 yellow) あんしん♥ バブルシールド / (4 green) てきタイム ストップ!! / (4 blue)
はやいぞ!! ガンガンカ～ / (2 of each) てき さよ～なら♥. Text columns 13-30, two tile rows a line, blank tile `$2080`.

**howto:** ① 同じ色のポヨヨンを / ４っためると… ② カギがとれるぞ！ ③ ４つのカギを / すべて集めて… ステージクリア!! ; buttons:
ガンガンショット, ガンガンダッシュ, ガンガンガード. Dimmed and lit steps are the same tiles with another palette.

**story** (one fade per group): こうして | 無事 / カオルちゃんを / 助けだし | ツータンたちの / 野望を / うちくだいた / ガンちゃんは |
ふたたび | もとの / ヌイグルミに / もどるのでした | めでたし / めでたし.

## Pictures: how a redraw goes in

`python -X utf8 tools/extract.py --boxes` writes each area above as an indexed PNG in the game's colours (`work/gfx/`, 17
pictures; howto and password are two each). `script/lines.tsv` lists the Japanese lines with their boxes. The English
copy goes to `gfx/<picture>.png` and the build puts it in. Rules, all enforced by `tools/pictures.py`:

- One palette per 8x8 cell; pixel value = palette x 16 + colour (x 4 on the pause list). Same picture size.
- The cards and `secret` have one tile per cell: anything can be drawn in them.
- The other pictures share tiles between cells. A changed cell only gets tiles that no unchanged cell of any map on that
  sheet uses, so redraw all four backdrop logos at once, and both password pictures too if tiles run short.
- The how-to panel is stored 8 times in its map; all copies change together. Lit steps are a palette change in the game.
- The how-to stage has a second map, `$97:F0B6` (stage record 24, entry 3): 7 more copies, and in its last page 3x3 blocks
  that the game stamps on the panel when a step is done. `encode()` changes both, or a stamp shows a stray tile.
- The Endless stage (record 31) shows the how-to sheet through its own map `$99:B784`. Its tiles stay.
- The logo's map holds only low bytes: no flipped tiles, always palette 2 (the title code adds it).
- `$87:C800` (14 rows) draws the finale's bed and END from the story sheet: those tiles are off limits.
- Extra room (`SPARE` in `tools/pictures.py`): empty tiles in the logo sheet (5, for the tagline; seen free on the three
  title screens by `box_check.py`) and at the end of the password (48), bubble (11) and story (8) sheets, and 64 more tiles for the pause list. **Verified** on video memory of all 89 scenes: no visible layer shows them.
  The pause sheet then grows from `$800` to at most `$C00` bytes, moves to the second MiB, and its upload record
  `$82:CEA7` is changed. VRAM `$3A00`-`$3BFF` holds leftovers of the boot screens; the credits load their own tiles there.
- The backdrop's four logos are one 14 x 14 cell drawing (73 tiles) stamped at cells 1,0 / 17,6 / 0,17 / 16,23 in
  palettes 2, 3, 3, 2.

## Boxes: how much English fits

`docs/boxes.tsv` has every box: the lines it covers, pixels, line pitch, lettering style, and a scene that shows it.
`tools/redraw.py` letters it, `tools/box_check.py` proves it in the game. What to know when writing English:

- Hint cards: 96 px, about 17 letters a line, 5 lines (6 at pitch 13). Widths: `python -X utf8 tools/lettering.py STYLE TEXT`.
- Story: any line can be 240 px, but all 13 share one sheet of 213 tiles, and the English uses all of them: a longer line
  needs a shorter one elsewhere (the build says how many tiles are missing; 1 px left or right can save a few).
- `story_lines` (`$82:9F20`) puts the lines on a page of 64 tile rows, at least one blank row before each. The screens show
  rows 4-5, 11-18, 21-31, 36-37, 43-50 and 54-58; its reader is `$82:9401`. The English order is `STORY_ROWS` in
  `tools/extract.py`, used when the story picture is English. The list must fill all 64 rows: the game never clears the
  page, and rows it doesn't write (59-61 are on the last screen) show what the last stage left in memory. The original
  ends with a line in rows 62-63, which no screen shows; so does the English (`STORY_CLOSER`).
- Pause list: 144 px, the last line 81. How-to buttons: 68 and 71 px, with the small arrow painted over.
- Tagline: the pill was widened from 136 to 158 px; its text has 144.

**Verified** by `tests/test_extract.py` (roundtrip, coverage) and `tools/debug/picture_check.py` (every picture equals
video memory, on the original and with all mapped pictures re-encoded).

## Already English, or left alone

- **Kept Japanese:** rows `logo` and `logo-bg` (D10, `script/keep_jp.txt`). The other 14 rows are English (phase 6).
- English: title menu, Option, PASSWORD heading, PAUSE, READY, GO!!, CLEAR!, YOU WIN, YOU LOSE, DRAW, TIME UP!, HUD,
  credits (`$9A:8000`), END, the bonus results (`$8D:EDC0`: HIT RATE, PERFECT RATE, COMBO, TOTAL, % and pts).
- Symbols only, kept: the message the secret password shows (circle, square, star, ?, x, !!: same sheet and map as
  `pw-help`, scene `password_secret`). A redraw of that sheet must leave those tiles alone.
- Kept: the inscriptions in the photo of the real gate on the China card (`$8E`), plaques in the China stage tiles
  (`$97:8000`) and emblems on enemy sprites. They are scenery, nothing a player reads.

## How the survey was made

1. Emulator tour of every screen type listed in `scenes.md`.
2. Static sweep: all 32 banks at 4bpp and 2bpp, the 6 stage tilesets and the card blocks after unpacking, and the sprite
   banks as 3x3-tile cells (`tools/bank_sheets.py`, `tools/cell_sheet.py`), all read by eye.

3. Phase 2 warps: a cold-boot shot of every screen type, stage, result banner, item effect and ending
   (`tools/debug/scenes.tsv`), all read by eye. No new Japanese turned up.

Not covered: 8bpp data (none known: the Mode 7 logo is converted from the title tiles at `$82:A494`, so one redraw covers both).

## Upload records

8 bytes: bank, flags, source, VRAM word address, size. Lists at `$82:AEE5`, `$82:B6EF`, `$82:9132`, `$82:9F6C`,
`$82:CEA7`, `$83:94FE`. `tools/dma_records.py` prints them; `tools/find_maps.py` matches a dumped screen's maps to ROM.
**Verified** against the DMA log for the title, cards, password and how-to screens.
