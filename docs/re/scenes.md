# Scene flow (for the debug tool)

**Verified** by forcing the values from Lua on a cold boot, except where marked guess.

Main loop at `$80:954B`-`96BC`:
- `$80:9587` title (`$82:A0A4`), then attract stages from table `$80:96EE` (`1A 1B 1C`), counter `$17A6`.
- `$019A` = title choice (`$8x`): 0 = new game, 1 = password entry (`$83:9008`), 2 = `$80:9690` (stage `$20`; guess: the
  hidden "Endless" item in the title tiles), 3 = 2 Players (`$82:B0CB` area select), else Option (`$83:958F`).
- `$80:9637` = one step of the story game: reads step `$1785` from the table at `$80:96D2`:

| Step | 0 | 1-4 | 5 | 6 | 7-A | B | C | D-10 | 11 | 12 | 13-16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Value | `80` | `01`-`04` | `15` | `81` | `05`-`08` | `16` | `82` | `09`-`0C` | `17` | `83` | `0D`-`10` | `FF` |
| Scene | card 0 | city | bonus (guess) | card 1 | Hawaii | bonus | card 2 | China | bonus | card 3 | Egypt | ending |

- `$8x` = card (`$82:B002`) for area `$17A9` = x: from area 1 on it shows the password reminder first, then, after Start, the hint.
- `$17AD` = loop (0 = first). The ending `$82:88F7` checks it: 0 = credits and the "loop 2" bubble; otherwise
  `$82:928D` = story text, END and the secret password. Its own step is `$1800`.
- `$017C` = stage result; 4, 7 and 8 move on to the next step (guess: cleared).
- `$0134` = stage number passed to the stage engine `$81:8000`.

ROM option bytes: `$FF00` loads stage data from cartridge RAM (developer leftover), `$FF01` -> `$17AE` (unknown), `$FF02`
unknown, `$FF03` factory checksum screen. All off except `$FF01` = `$23`.

## Routes used (work/recon/, from power-on)

| Screen | Input or poke |
|---|---|
| Title | frame 480 on |
| Card, stage | `tools/routes/boot.txt` |
| Any story step, both endings | same route; when `$80:9637` runs, write `$1785` (and `$17AD` = 1 for the second ending) |
| Password entry | `500 -;6 start;120 -;6 down;60 -;6 start;300 -`; then Start = wrong-password line |
| Option | `500 -;6 down;60 -;6 down;60 -;6 start;300 -` |
| Area select | `500 -;6 down;60 -;6 start;290 -` |
| Pause list | in a stage: Start |
| How to play | no input, about frame 1080-2000 |
| Game over | idle in stage 1: YOU LOSE x3, then back to the title (no text of its own) |

Timings, in frames from power-on with that route: the bubble is up at about 8,000; in the second ending the story text
runs from about 2,550 to 3,900 and the secret password is up from about 4,550.

Passwords shown on the first loop's cards (R red, Y yellow, G green, B blue): Hawaii BBBG, China RRRY, Egypt GGGB.
