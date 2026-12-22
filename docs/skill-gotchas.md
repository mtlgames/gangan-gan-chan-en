# Gotchas for the skill (reference file it belongs in: fact)

- setup.md: the template's `.gitignore` has `tools/*/` without `!tools/emu-config/`, so the committed emulator settings
  are ignored until that line is added.
- setup.md: `doctor.py` fails "hook committed" until `tools/hooks/pre-commit` is in git, so commit the wiring first and
  flip phase 0's `passes` in a second commit.
