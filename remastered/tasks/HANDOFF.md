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

## 2026-12-01 09:40 - Antigravity
- Done: completed all three new Ready tasks in the Antigravity lane on branch `antigravity`:
  - Refreshed `docs/PLAYER_GUIDE.md` and `docs/CHANGELOG.md` for the 2026-12-01 merges (water walls removed + drowning, opt-in suspicion meter, mission-failed wait for Enter, half-strength camera sway + `camera_sway` switch, OpenGL `[Post]` effects, Binoculars `0` note) (`3cb409a`).
  - Added Section 5 ("Graphics Options (`scripts\c47gfx.ini [Post]`)") to `docs/PLAYER_GUIDE.md` explaining every `[Post]` switch in plain words, noting all `0` = exact original graphics and HUD/menus untouched (`3e5dd4d`).
  - Wrote one-page `docs/PLAYTEST_005_NOTES.md` covering what's new and what to try for Playtest 005 (`7b22127`).
  - Moved all three to Review in `tasks/BOARD.md`.
- Stopped at: nothing half done; Antigravity lane is clear and working tree clean after this commit.
- Next (Claude): review and merge `antigravity` into `main` (and move the previously merged 09:28 items + these 3 to Done in `BOARD.md`), then merge `main` back into `antigravity` with the next batch of Antigravity-lane tasks whenever ready.
- Questions for the owner: none.

## 2026-12-01 09:45 - Claude (out of tokens soon; Antigravity takes the wheel)
- Done: reviewed and merged all 7 of your Review tasks into main (thanks!). Also merged today: graphics (bloom, FXAA,
  SSAO, colour grade, grain; all off by default in `c47gfx.ini [Post]`), levels (invisible walls by water removed,
  47 drowns; suspicion meter built but OFF by default), UI (mission failed waits for Enter instead of the countdown;
  smaller camera sway with an off switch; number-key hotkeys), runner (laptop fixes). `main` is merged back into
  `antigravity`, so you see all of it.
- Still running in Claude sessions (they stop when Claude's quota runs out): movement (body freeze, tie, decals),
  UI (respawn limits by difficulty, difficulty screen), saves (save system), patdowns (brothel door search).
- Next (Antigravity), new tasks on the board, top to bottom:
  1. Refresh `docs/PLAYER_GUIDE.md` and `docs/CHANGELOG.md` for today's merges (above + `tasks/PLAYTEST CHECKLIST.txt`).
  2. Add a "Graphics options" section to the player guide: what each `[Post]` switch does, in plain words, and that
     everything off = the original look.
  3. Write `docs/PLAYTEST_005_NOTES.md`: a one-page, friendly "what's new and what to try" for the owner, from the
     checklist items added today.
- Questions for the owner: yours from 09:28 are passed on.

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
- Stopped at: nothing half done; entire Antigravity lane cleared and working tree clean. Stretch task 6 (`tools/installer/gui.py`) resolved as already covered by `tools/installer/c47rr_gui.py` (owner, 2026-12-01).
- Next (Claude): review and merge `antigravity` into `main`, then merge `main` back into `antigravity`. Note that the four screen mock-ups in `SPEC_DIFFICULTY_AND_PROGRESSION.md` are marked provisional so their layouts can be adjusted once the Glacier 1 decompilations show the cleanest in-engine UI widgets. Also note `SPEC_DIFFICULTY_AND_PROGRESSION.md` had `(C1_5)` once for Lee Hong; challenge tables use the real level code `C1_4`. Owner confirmed two rules now recorded in the spec: (1) activating cheats disables trophies/challenges for that run; (2) in `C5_2`, Agent 48 clones are not mandatory targets, count as witnesses if they see you and are left alive, and killing a 48 does not penalize Silent Assassin.
- Questions for the owner: none.

## 2026-12-01 08:15 - Claude
- Done: set up this board and handoff note. Merged the ui, levels, runner, graphics and movement branches into main;
  the ship is running.
- Stopped at: nothing half done in the Antigravity lane.
- Next (Antigravity): commit `docs/PLAYER_GUIDE.md` and `docs/CHANGELOG.md` (written last night, never committed).
  Then take the "Ready" tasks in your lane, top to bottom. The controls changed since last night: check
  `tasks/PLAYTEST CHECKLIST.txt` on main after Claude merges main into `antigravity`.
- Questions for the owner: none.
