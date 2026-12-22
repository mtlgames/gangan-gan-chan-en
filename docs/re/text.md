# Text: encoding, pointers, free space

## Encoding: there is none

**Verified** three ways that no Japanese is stored as character codes:
- every Japanese screen's tiles were matched to a pre-drawn sheet (`graphics.md`), with the words laid out whole;
- the sweep of all banks found no kana font (the pause sheet is the closest: only the kana its five lines need, in order);
- the pause and story maps are fixed tilemaps in ROM, not output of a drawing routine.

So there are no control codes, no string pointers and no script to extract as text. The "script" is the row list in
`graphics.md`, and the English is drawn as graphics.

Text drawn from codes, all English or digits, left as is:
- HUD numbers and points (tiles `$87:9xxx`-`Axxx`);
- a factory checksum screen at `$80:96F1`, shown only if ROM byte `$00:FF03` is non-zero: 1bpp ASCII-like font near
  `$80:98A0`, strings at `$80:97BC`. Players can't reach it.

## Pointers that a redraw may need to change

| What | Where | Format |
|---|---|---|
| Hint card blocks | `$82:B6D5`, 4 words | address in bank `$8C`; the bank is an immediate at `$82:B03B` |
| Password and area cards | `$82:B01F`, `$82:B11F` (LDX immediates) | bank `$8C` immediate just before |
| How-to tileset and map | `$90:8000` + 32 x record (24, 31) + 4 x entry | bank, high, low, `FF`/`00` |
| Raw sheets | upload records (`graphics.md`) | bank, flags, address, VRAM, size |

## Free space

- Zero-filled tails, **candidates only** (sound data banks, not trap-tested): `$9C:D7D5`, `$9D:D731`, `$9E:F5B8`,
  `$9F:BF38`, each to the bank's end. Other zero runs lie inside graphics and maps: not free.
- **Used when needed:** the ROM grows from 1 to 2 MiB (header size byte `$FFD7` from `$0A` to `$0B`), banks `$A0`-`$BF`.
  **Verified** by `tools/moved_check.py`: all eight compressed text blocks repacked, moved there and blanked at their old
  place, and the card, area and how-to screens look the same as on the original.
- `tools/parts.py` does this by itself: raw parts keep their place and size, a packed block goes back over the old one if
  it fits, and otherwise its pointer group moves to the second MiB (the four hint cards share a bank byte, so together).
