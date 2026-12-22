# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Last build: unmodified copy of the original ROM (2026-12-23).
- **Done:**
  - Phase 0, setup (2026-12-23): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`; `emu.py --selfcheck`
    passes on the original ROM; the Claude Code guard blocked the canary in session; keyboard input works in the Mesen
    GUI (D = Start took the title to New Game / Password). Check: `tools/doctor_check.py`.
- **Next:** phase 1, recon. Japanese seen so far while booting (a start for the text and graphics surveys, not complete):
  - title: logo and its subtitle banner (スーパーコミカルアクションゲーム); the menus are already English;
  - card before the first stage: text balloon beside a photo and the girl;
  - in-stage list of fruit combinations and their effects (opened with Start); "READY" and "YOU LOSE" are English;
  - attract mode (left idle at the title): how-to-play panel with rules, button names and ステージクリア;
  - not opened yet: Option, Password, 2 Players, later stages, ending, credits.
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Start independent runs in parallel, put many shots or probes into one run, and never wrap `emu.py` in `timeout`.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
