# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 are the owner's standing answers, injected into the unattended run (2026-12-23), except where marked as the
skill's default.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-23 | Existing saves, memory cards, savestates | the user's, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-23 | Review agent for independent reviews | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high`, through the skill's `scripts/review_agent.py`. Set by the harness prompt, which wins over this file. |
| D9 | 2026-12-23 | Git identity, publishing | - | Identity already set: don't change it. Commit and push to main; never run `gh release create` or change the repo's visibility. The run ends at a built and verified release zip. |
| D10 | 2026-12-23 | Does the logo have an official English version (D5)? | redraw it, keep it | Agent, applying D5: keep the Japanese logo, on the title and in the cards' backdrop. Box, spine, cartridge and booklet scans, the credits and the ROM header (`ｶﾞﾝｶﾞﾝｶﾞﾝﾁｬﾝ`) show no Latin title; the "SNES box" on LaunchBox is fan art, and "GANGAN GANCHAN" is an auction seller's spelling. The banner above the logo is English. To change this: write the `en` of `logo.1` and `logo-bg.1`-`.5` and take them out of `script/keep_jp.txt`; the lettering is ready. |
| D11 | 2026-12-23 | Names without an official spelling (D2) | plain Hepburn, the word behind the name | Agent: the hero is Ganchan, no hyphen, as the game's own Option screen writes GANCHANS. The enemies are puns, so they are spelled after the word meant: Hibi (hibiscus; Hepburn "Haibi"), Xiexie (thank you; "Sheishei"), Tutan (Tutankhamun; "Tsutan"). Kage and Kaoru are plain Hepburn. Sources: the booklet's monster page. |
| D12 | 2026-12-23 | The ending shows めでたし twice; English needs two lines | the same line twice, change the game's line table | Agent: change the table (`STORY_ROWS` in `tools/extract.py`), so the last screen reads "And they all lived / happily ever after.". |
| D13 | 2026-12-24 | Publish v1.0? (replaces D9 for this release) | - | User, after a human QA session with no reports: publish, then clean up. The repo goes public with release v1.0. Later releases still need the user's word. |
