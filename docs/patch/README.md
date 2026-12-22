# Gangan Gan-chan - English patch v{VERSION}

Unofficial English fan translation of the Super Famicom game (Magifact, 1995). Everything the original has in Japanese is
in English: how to play, hints, passwords, the pause list, area select, both endings and the title banner. Menus, results
and credits were in English already and are unchanged. The logo stays Japanese, on the title and in the background of the
hint cards, as the game has no official English one.

## How to patch

You need your own dump of the Japanese game, "Gangan Gan-chan (Japan)", without a copier header (.sfc), with exactly this
size and these checksums:

{BASE}

1. Open the `.bps` file in this zip with a BPS patcher (Floating IPS, Rom Patcher JS or similar).
2. Choose your Japanese dump as the original and save the output as a new file.
3. The patched ROM should match:

{PATCHED}

## Notes

- Start the patched game from power-on. Don't load savestates made with the Japanese game: they bring the Japanese
  graphics back until the next screen, or show garbage.
- The game has no saves; it uses passwords. Those of the Japanese game work, and the other way round.
- The patched ROM is 2 MiB, the original 1 MiB.
- Tested in the Mesen emulator. Not tested on a real console.
- Known issues: none. Report bugs at https://github.com/mtlgames/gangan-gan-chan-en/issues
- Do not share patched ROMs.

## Credits

Translation, tools and testing: minhnhattonthat, with extensive AI assistance (Claude by Anthropic). Corrections are
welcome. Fonts: X.org misc-fixed (public domain) and Lilita One (SIL Open Font License). Gangan Gan-chan is (c) 1995
Magifact; this patch is not affiliated with them.
