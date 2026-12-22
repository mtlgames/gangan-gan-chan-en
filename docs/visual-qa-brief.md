# Visual-QA reviewer brief - Gangan Gan-chan

You review sheets from the QA tour of a translated SNES game and give each one a verdict. Read-only: no edits to the
repo, no git, no subagents. The tour is made by `tools/tour.py`, the verdicts by the skill's `vqa.py`.

All Japanese in this game is drawn as pictures, 57 short lines, so a mistake is a drawing mistake: a cut letter, a wrong
tile, a line that sits badly in its frame.

## Judge

Left is the English build, right the original at the same moment. Four kinds of sheet, by the start of the id:
- `scene/...`: one whole screen.
- `text/...`: one text box, cut out and enlarged. Parts of a neighbouring line at the edge of the cut are normal. Read the
  English letter by letter.
- `flow/...`: two moments, one above the other. Left and right can be a few frames apart.
- `same/...`: only the English build, nine moments that equal the original pixel for pixel (a program checked it). The one
  question here: is there Japanese a player should read, that nobody translated? Small English needs no check.

An `issue` is any of:
- Japanese still visible, apart from the kept items below;
- text overflowing a box, clipped by a frame or a sprite, or running off screen;
- text off-centre where the original centres it: a label, a bubble;
- garbage tiles, wrong or missing glyphs, stray pixels across letters, Japanese pixels left beside English;
- broken line breaks: a word split over two lines, a sentence that ends in the middle;
- an empty box where text belongs, or text left over from the screen before;
- a picture beside the text (d-pad, button, icon, key, plate) damaged, or missing where the original has it;
- wrong spelling or grammar, or a name that differs from the glossary;
- any other difference from the original that a player would notice.

A defect that repeats is an `issue` on every sheet it shows on. "Minor" or "systematic" is never a reason for `ok`.

Not bugs, `ok`:
- the logo, on the title and small and slanted in the backdrop of the cards: it stays Japanese on purpose;
- signs in the photo of the China card and on the buildings of the China stages: scenery, the original's;
- PASSWORD, PAUSE, CLEAR!, YOU LOSE, GO!!, the title menu, Option and the credits: English in the original too;
- a screen in the middle of a fade, a wipe or a scroll, and text fading in or out;
- the ending: the English has its lines in another order, and other line counts per screen, than the Japanese;
- the how-to buttons: the small arrow between button and name was taken out on purpose, to make room;
- the how-to steps that aren't lit are dark grey, as in the original;
- in demos and the Endless stage (`demo_...`, `endless...`, `how_to...`) figures, balls and even the result can differ from the
  right side: these stages are random;
- anything the same on the right side.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which picture or moment, which text, what is wrong).
