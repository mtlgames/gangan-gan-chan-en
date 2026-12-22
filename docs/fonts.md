# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release. Which text uses which font: `STYLES` and `ARTS` in
`tools/lettering.py`.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/6x13.bdf` | X.org misc-fixed: https://www.cl.cam.ac.uk/~mgk25/ucs-fonts.html (2026-12-23) | public domain (stated in the file) | yes | cards, password help, how-to steps and buttons, story | cut to ASCII, é, …, →, ♥; the full stop is a 2x2 square, as the original's plus shape looks like the stars behind the ending |
| `fonts/6x13B.bdf` | same | public domain | yes | pause list, speech bubble | same cut; ♥ added, M W m w redrawn wider |
| `fonts/5x7.bdf` | same | public domain | yes | the secret password's line | same cut |
| `fonts/gangan-narrow.bdf` | drawn for this translation (2026-12-23) | public domain (CC0) | yes | tagline | only the capitals the tagline needs, plus `1 [ ] .` for its marker |
| `fonts/LilitaOne-Regular.ttf` | Lilita One: https://github.com/google/fonts/tree/main/ofl/lilitaone (2026-12-22) | OFL 1.1 (`fonts/LilitaOne-OFL.txt`) | yes, as drawn pictures | how-to "stage clear"; logo and backdrop logos only if D10 changes | none |
