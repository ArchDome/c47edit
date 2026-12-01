# Handoff notes

Whoever stops (Claude at its usage limit, Antigravity at its quota, or at the end of a task) writes a note here, newest
first, and commits it. Whoever starts reads the newest note first, then `tasks/BOARD.md`.

Template:

```
## YYYY-MM-DD HH:MM - <Claude | Antigravity>
- Done: <tasks, commit hashes>
- Stopped at: <file, what's half done>
- Next: <what to pick up>
- Questions for the owner: <or "none">
```

## 2026-12-01 09:28 - Antigravity
- Done: completed and committed all Ready & Review docs/spec tasks in the Antigravity lane on branch `antigravity`:
  - `docs/PLAYER_GUIDE.md` (`19bbff4`, refreshed for 2026-12-01 merged controls/fixes in `8808999`)
  - `docs/CHANGELOG.md` (`c74f1f3`, grouped by area, newest first, incl. 2026-12-01 merges)
  - `docs/MOD_PAGE.md` (`0c67765`, Nexus-style page + FAQ)
  - `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` challenge tables (`C0_1`, `C1_1`–`C5_2`), Permanent Mercers scale, and Trophy list (`7fb68fc`)
  - `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` free-play weapon-type unlock list with prices + provisional 640×480 mock-ups (`97f189e`)
  - `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` 640×480 difficulty & Permadeath screen text (`5bca8c2`)
  - `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` cheat phrases, effects, and per-mission graffiti spots by place name (`277b008`)
  - Moved all seven to Review in `tasks/BOARD.md`.
- Stopped at: nothing half done; working tree clean after this handoff commit. Left stretch task 6 (`tools/installer/gui.py`) in Ready with a note because `tools/installer/c47rr_gui.py` already exists and is wired into `c47rr_install.py`.
- Next (Claude): review and merge `antigravity` into `main`, then merge `main` back into `antigravity`. Note that the four screen mock-ups in `SPEC_DIFFICULTY_AND_PROGRESSION.md` are marked provisional so their layouts can be adjusted once the Glacier 1 decompilations show the cleanest in-engine UI widgets. Also note `SPEC_DIFFICULTY_AND_PROGRESSION.md` had `(C1_5)` once for Lee Hong; challenge tables use the real level code `C1_4`.
- Questions for the owner:
  1. For stretch task 6: since `tools/installer/c47rr_gui.py` already exists, should we close that item or add extras to `c47rr_gui.py` (such as a Hitman: Contracts folder picker and Select All / Reset buttons)?
  2. In `SPEC_DIFFICULTY_AND_PROGRESSION.md`: confirm whether using cheats disables trophies/challenges for that run, and whether killing Agent 48 clones in `C5_2` counts as mandatory targets for Silent Assassin.

## 2026-12-01 08:15 - Claude
- Done: set up this board and handoff note. Merged the ui, levels, runner, graphics and movement branches into main;
  the ship is running.
- Stopped at: nothing half done in the Antigravity lane.
- Next (Antigravity): commit `docs/PLAYER_GUIDE.md` and `docs/CHANGELOG.md` (written last night, never committed).
  Then take the "Ready" tasks in your lane, top to bottom. The controls changed since last night: check
  `tasks/PLAYTEST CHECKLIST.txt` on main after Claude merges main into `antigravity`.
- Questions for the owner: none.
