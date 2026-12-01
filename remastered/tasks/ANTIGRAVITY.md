# Brief for Antigravity (permanent; first written 2026-11-30, made permanent 2026-12-01)

You're helping on a mod for the 2000 PC game Hitman: Codename 47 ("Remastered and Restored"). Claude Code does the
engine work and testing on this PC, and the two of you take turns: when one runs out of quota, the other carries on.
Read `AGENTS.md` for the project layout and style. This file overrides it where they differ (you can't run the game).

## Every time you start
1. Read the newest note in `tasks/HANDOFF.md`.
2. Open `tasks/BOARD.md` and take the top "Ready" task in the **Antigravity lane** (claim it: move it to
   "In progress" with your name and the date).
3. When it's done, commit, move it to "Review" with the commit hash, and take the next one.
4. When you stop (task done, quota out, or stuck), write a note at the top of `tasks/HANDOFF.md` and commit.
Never take tasks from the Claude lane: they need the game.

## Where you work
- ONLY in this folder: `J:\GameDev\C47-wt\antigravity` (git branch `antigravity`). Commit here; Claude merges into
  main later. Don't push anywhere, and don't touch other folders or branches.
- This folder holds only our own code and docs: no game files.

## Hard rules
- **Never open or read**:
  - `J:\GameDev\C47\` outside this worktree (game installs, builds, playtests);
  - `J:\GameDev\C47\other ioi games\`;
  - `J:\Tools\ghidra_projects\` (decompiled game code);
  - `J:\SteamLibrary\`;
  - `J:\GameDev\C47\video\` (private).
  Game data and decompiled code must never be sent to any AI service.
- Don't run `tools/ship.py`, `make_playtest.py`, `backup_*.py`, the installer against a real game, or any
  `tools/tests/` / `tools/re/` script: they need the game.
- Commits: author `ArchDome <ArchDome@users.noreply.github.com>`, no real names or e-mail addresses anywhere.
- Don't edit `plugins/`, `tools/re/`, `tools/tests/` or `tools/rr_*.py` (Claude's lane; merges would conflict).
- Don't install software or download anything without asking the owner.

## Details of the first tasks (the board refers to these as "brief task N"; each one = one commit)
1. **Player-facing docs.** `docs/PLAYER_GUIDE.md` (top-level docs/ folder): what the mod changes, the controls (crouch Ctrl, sneak Space,
   camera U/N, F9 checkpoint load, F10 restart, mouse 4/5 turn, number hotkeys 1-6 + 0, hold E context menu,
   bullet time Scroll Lock/F, B drag body, Tab dual wield), the install steps. Sources: `tasks/FIXES.md` (items
   marked [x]), `tasks/PLAYTEST CHECKLIST.txt`, `README.md`, `tools/installer/`. Plain language, no internals.
2. **Changelog.** `docs/CHANGELOG.md` from `git log --oneline main` and the [x] items in FIXES.md, grouped by
   area (camera, movement, levels, menus, graphics), newest first.
3. **Mod page draft.** `docs/MOD_PAGE.md`: a Nexus-style page (tagline, feature list, requirements: the player's
   own GOG copy, install, credits placeholder, FAQ).
4. **Challenge list.** Expand `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` "Challenges per mission" into a table per
   mission (mission names from `tasks/FIXES.md` / `tasks/` docs: C1_1..C5_x): Silent Assassin, Suit Only,
   difficulty, and placeholder rows "kill methods: to enumerate from level data (Claude)". Also mercers rewards
   per challenge (suggest a balanced scale) and a trophy list.
5. **Free-play unlock screen design.** In the same spec: the weapon-type unlock list with mercer prices and a
   text mock-up of the screens (challenges, trophies, free play, campaign history).
6. **Installer window (stretch).** If 1-5 are done: a Tkinter front end `tools/installer/gui.py` that wraps the
   existing command-line installer (`c47rr_install.py`, read its argv handling): pick the game folder, feature
   checkboxes from `mod/features.ini`, run, show the log. Test it only with a fake empty folder; never point it
   at a real install.

## When you're done or stuck
Write a note at the top of `tasks/HANDOFF.md` (template there), commit, and stop.
