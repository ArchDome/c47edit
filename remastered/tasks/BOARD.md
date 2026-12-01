# Task board: Claude + Antigravity

The shared to-do list for the two AI helpers. The owner can read and edit it too.
- **Claude Code** does everything that touches the game: engine patches (`plugins/`), level scripts (`tools/rr_*.py`),
  headless tests, builds, playtests, merging and shipping.
- **Antigravity** does the work that needs no game files: player docs, design specs, menu text, mock-ups, the
  installer window, and Python tools that are tested without the game.
- The backlog with every detail stays in `tasks/FIXES.md`; this board only lists what is picked up next.

## How to use it
- **Claim:** move a task from "Ready" to "In progress" and add `(who, date)`. Take one task at a time from your own lane.
- **Finish:** commit on your branch, then move the task to "Review" with the commit hash. Claude reviews and merges, then
  moves it to "Done" (keep the last ~15 there).
- **Stuck or out of tokens:** leave the task in "In progress", write where you stopped in `tasks/HANDOFF.md`, and commit.
  The other helper may pick it up.
- **New idea or a task for the other lane:** add it under "Ready" in that lane with one line on why.
- Antigravity edits this file only on the `antigravity` branch; Claude merges it into main and merges main back.

## Antigravity lane

### Ready

### In progress

### Review
- [x] **Refresh player guide + changelog** (`docs/PLAYER_GUIDE.md`, `docs/CHANGELOG.md`) — updated for 2026-12-01 merges (water ledges/drowning, opt-in suspicion meter, mission-failed wait, calmer camera sway, post-processing, binoculars `0` note) (`3cb409a`).
- [x] **Graphics options section** (`docs/PLAYER_GUIDE.md`) — plain-language guide to every `c47gfx.ini [Post]` switch + examples, noting all `0` = exact original look (`3e5dd4d`).
- [x] **Playtest 005 notes** (`docs/PLAYTEST_005_NOTES.md`) — one-page friendly "what's new and what to try" guide for the owner (`7b22127`).
- [x] **Installer window (stretch):** resolved (owner, 2026-12-01) — `tools/installer/c47rr_gui.py` already covers this; no separate `gui.py` needed.
- [x] **Player guide** `docs/PLAYER_GUIDE.md` — committed `19bbff4`, updated for 2026-12-01 merged controls & fixes in `8808999`.
- [x] **Changelog** `docs/CHANGELOG.md` — grouped by area, newest first, updated for 2026-12-01 merges (`c74f1f3`).
- [x] **Mod page draft** `docs/MOD_PAGE.md` — Nexus-style page, feature list, requirements, install, credits placeholder, FAQ (`0c67765`).
- [x] **Challenge tables per mission** `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` — `C0_1` + `C1_1`–`C5_2` tables with Claude kill-method placeholders, Permanent Mercers reward scale, and Trophy list (`7fb68fc`).
- [x] **Free-play unlock screens** `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` — weapon-type unlock list with Permanent Mercer prices + provisional 640×480 ASCII mock-ups of Challenges, Trophies, Free Play & Armory Unlocks, and Campaign History (`97f189e`).
- [x] **Difficulty screen text** `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` — compact 640×480 side-panel text for Easy / Normal / Professional and Permadeath toggle + confirmation (`5bca8c2`).
- [x] **Cheat list** `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` — core console-backed phrases + optional stretch set, effects, and suggested graffiti locations per mission by place name only (`277b008`).

## Claude lane

### Ready
- [ ] Ship + playtest 005 (2026-12-01 noon).
- [ ] Suspicion meter (spec sections 1-7).
- [ ] Save system and difficulty rules (spec section 8).
- [ ] Body freeze in slow-mo and at high fps (cause found: frame-counted sleep at 0xfe59660).
- [ ] Graphics: run the post pass before the HUD; first depth effect.
- [ ] Laptop test machine: full-suite timing with both machines.

### In progress
- UI: camera sway smaller + off switch (session `ui`).
- Levels: remove invisible walls by water (C1_4, Rotterdam, C4_1, Lee Hong's garden) (session `levels`).
- Runner: laptop progress tracker window (session `runner`).

### Review

## Done
- 2026-12-01: number-key weapon hotkeys, hold-E menu, shop Silverballer, checkpoint curtain, body blame, Agent Smith,
  16 sound channels, laptop test slots, ReShade guide + graphics roadmap, garrote / disguise / back sprint / drag /
  dual wield / bullet time / scope wheel (merged into main).
