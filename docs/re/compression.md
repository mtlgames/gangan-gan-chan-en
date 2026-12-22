# Compression

**Verified:** `tests/test_lz.py` (70+ blocks unpack to exactly where the next block starts; the text blocks roundtrip) and
the unpacked hint cards match the screens. Code: `tools/lz.py` (both ways), `tools/unpack_blocks.py` (all known blocks).

Routine `$80:8BB5` (JSL): A = source bank, X = source address, Y = output size, `$00`-`$02` = WRAM destination. It writes
through `$2180`, and stops at the output size, so an end code is optional.

| Command | Meaning |
|---|---|
| `0nnnnnnn` | n literal bytes follow |
| `10nnnnnn` + offset16 | copy n bytes from that offset of the **output** (absolute from the destination, not backwards) |
| `110nnnnn` + addr24 | copy n bytes from ROM |
| `111xxxxx` | end |

n = 0 means a 16-bit count follows the command byte. Output copies may overlap what they write (a run).
`$80:8BA4` is the raw twin (plain copy, same registers).

## Callers

| Code | Source | Output |
|---|---|---|
| `$82:B025` | `$8C:DB44`, password card text | `$7F:1000`, `$F00` |
| `$82:B042` | `$8C` + word table `$82:B6D5` indexed by `$17A9` (area 0-3), hint card text | `$7F:2000`, `$F00` |
| `$82:B125` | `$8C:DE3E`, area-select card text | `$7F:1000`, `$F00` |
| `$82:8354`, `$82:8369` | `$84:A0C0`, `$84:B6A2`, Magifact logo tiles and map | `$6000`, `$8000` |
| `$82:80E6`-`814C`, `$82:8A1E`-`9363`, `$80:9AE3` | stage records | see below |

**Stage records** `$90:8000`: 32 records x 8 entries x 4 bytes: address stored **bank, high, low**, then `FF` = compressed or
`00` = raw. Entry 0 = tileset (`$6000`), 2 and 3 = maps (`$8000`), 4 = map data (`$4800`), 7 = palettes. Records 24 and
31 use the how-to-play tileset. A repacked block that grows only needs its record or table entry repointed; the word table at
`$82:B6D5` can't leave bank `$8C`, so moving a hint card further means patching the bank byte at `$82:B03B`.
`tools/parts.py` writes all of these pointers. No known block copies from ROM (the `110nnnnn` command is never used), so
an edit can't break another block. A block must not cross a bank.
