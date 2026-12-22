# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `graphics.md` | **Start here.** Survey of all Japanese (16 redraw jobs) with sources and maps, upload records | verified; results and 2-player win screens not seen live |
| `text.md` | Why there are no strings, pointers a redraw may need, free space | verified; free space is a candidate list |
| `compression.md` | The block format, its callers, stage records | verified by roundtrip tests |
| `scenes.md` | Scene flow and variables, routes to every screen | verified, guesses marked |
