**Read tasks/DESIGN.md (main checkout) first: how the owner designs. Name the principle behind every choice you make for them.**

# Build wave, 2026-12-25: shared rules for every builder

The owner, today: "no need to wait until the next big playtest to work on these ideas ... I want this PC working 24/7."
So the ideas written up in tasks/notes are now to be BUILT, each on its own branch.

## Set-up
- Read J:\GameDev\C47\AGENTS.md first; its hard rules apply (nothing on C:, no uploads, no downloads, no personal details).
- Work ONLY in your own worktree: `git -C J:/GameDev/C47 worktree add J:/GameDev/C47-wt/<name> -b <name> main`, then
  `python tools/worktree_setup.py` inside it. Never edit the main checkout, playtests/, or the GOG FRESH folder.
  Your shell's folder resets between commands: use absolute paths.
- Idea write-ups are UNTRACKED files in the main checkout (J:\GameDev\C47\tasks\notes\...): read them there.

## Files
- Put new code in a NEW file (tools/rr_<name>.py or plugins/c47menu/src/<name>.rs) with its own switch in mod/features.ini or
  its own ini section. Shared files (build_mod.py, lib.rs, window.rs, features.ini): only the few wiring lines you need.
- Only the files your job names are yours. Need another builder's file? Write it in your notes; don't edit it.

## Building and testing
- One headless test per feature, tools/tests/test_<feature>.py: fails without the change, passes with it. Run it, plus the
  tests covering what you touched. Never the full suite.
- ONE game at a time per builder on this PC, always with C47_LOW_PRIO=1 and C47_ALONE=0 (a RUN_ALONE test then takes one place,
  not all four). Never set C47_REMOTE=0 for finished tests: run them with `python tests/run_all.py <names>` from tools/, which
  uses the owner's laptop (4 more places) and, for 8 or more tests, the Linux lanes. C47_REMOTE=0 only for your own probes
  that need this PC. A test that fails with C47_ALONE=0 or on the laptop: run it once more here before you believe it.
- Prove logic without the game where you can (unit tests, level data, reading). Waiting for a place: do code or reading meanwhile. Long commands go in the background. Hidden desktop and muted only; never the owner's mouse.
- If the owner is playing (a game running from playtests/), start no games until it has ended.
- Stop only programs you started, by process id. Never kill by name.
- Look at your own screenshots before you say something looks right.
- Hitman 2 / Contracts files are reference only. No models, sounds or textures from them in the mod.
- Any new walking route or moved guard: also check save and load there.

## Finishing
- Commit as ArchDome <ArchDome@users.noreply.github.com>, named files only (never mod/assets/dsoal/c47load.dll, never
  tools/scratch). End the message with: Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>. Commit working steps early.
- Do not merge into main, build a playtest, or run ship.py / backups.
- Notes in tasks/notes/<name>.md in your worktree: what works, numbers, what is NOT proven, what is left.
- 2-4 pictures in tasks/notes/<name>/ that let the owner judge it on a phone. No game files in git: leave them uncommitted
  if they show more than a normal screenshot.
- Stuck on one route for about 45 minutes: write down what you tried, take the next smaller piece that is useful alone.
- Final report, short: branch + tip, what works (with the evidence), what doesn't, picture paths, next step.
