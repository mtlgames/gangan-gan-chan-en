# Gangan Gan-chan English translation

Unofficial English fan translation of **Gangan Gan-chan** (Super Famicom, Magifact, 1995): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Hints, passwords, ending | Translated |
| How to play, pause list, area select | Translated |
| Title banner | Translated |
| Title logo, also behind the hint cards | Left in Japanese: it has no official English version |
| Menus, results, credits | Already English in the original |

Tested in the Mesen emulator, not on a real console. Known issues: see [Issues](../../issues).

## Which ROM

| | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Original: `Gangan Gan-chan (Japan).sfc`, no copier header | 1,048,576 bytes | `A220C6D5` | `c82666233f216db472c77f8fd611da6b` | `640e2c49dfdb056f51369c6780f0683b6dd17565` |

The patched ROM is 2 MiB; its checksums are in the README of each release. Start it from power-on, not from a savestate
of the Japanese game. Unofficial patch: no pre-patched ROMs here.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/gangan-gan-chan-en
cd gangan-gan-chan-en
# copy your dump to: rom/Gangan Gan-chan (Japan).sfc
#   (1,048,576 bytes, SHA-1 640e2c49dfdb056f51369c6780f0683b6dd17565; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/ganchan_en.sfc
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Magifact's and is included only so
the translation can be checked against it. Gangan Gan-chan is (c) Magifact; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
