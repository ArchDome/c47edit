# Worktree hygiene (Q10)

Written by `python tools/worktree_hygiene.py` on 2026-12-27 11:09 (took 66 s). REPORT ONLY: nothing was deleted, moved or pruned. Sizes are apparent sizes without the junctions worktree_setup.py makes (GOG FRESH, mod/handmade, the audio tool). Paths are relative to J:\GameDev.

## Summary

- Registered worktrees (main checkout not counted): 423
- Merged into main and clean: **100**, 51.54 GB
  (of them with no commits of their own: 3)
- Merged but with local changes: 137, 172.78 GB
  (of them only rebuilt build outputs, mod/assets/dsoal/c47load.dll / mod/assets/plugins/: 90, 107.68 GB)
- Not merged: 186, 167.17 GB
- Registered but folder missing / status failed: 0
- Folders in C47-wt that are not registered worktrees: 107, 5.96 GB
- *.log files in C47-wt older than 14 days: 777, 4.6 MB
- C47-wt in all: 318.95 GB

Removing a merged + clean worktree would be `git worktree remove <path>` then `git branch -d <branch>` (owner / coordinator decision; the weekly retro reports, it does not remove).

## Merged into main and clean (biggest first)

| Worktree | Branch | Last commit | Size | Note |
|---|---|---|---|---|
| C47-wt/pt-1226 | pt-1226 | 2026-12-25 20:01 | 6.21 GB |  |
| C47-wt/inv-ids | inv-ids | 2026-12-26 13:13 | 3.36 GB | commit < 24 h ago: may still be in use |
| C47-wt/a3-installer | a3-installer | 2026-12-24 12:22 | 2.18 GB |  |
| C47/.claude/worktrees/agent-add8682c81c038330 | worktree-agent-add8682c81c038330 | 2026-12-20 01:53 | 2.00 GB |  |
| C47/.claude/worktrees/agent-af85958be996f28fd | guard-switch-1224 | 2026-12-25 00:43 | 1.95 GB |  |
| C47-wt/c5-swat | c5-swat | 2026-12-23 20:21 | 1.84 GB |  |
| C47-wt/basement-fix | basement-fix | 2026-12-26 01:45 | 1.73 GB |  |
| C47-wt/wall-blood | wall-blood | 2026-12-26 05:23 | 1.71 GB |  |
| C47/.claude/worktrees/agent-a3be6c26f437c5805 | worktree-agent-a3be6c26f437c5805 | 2026-12-21 21:46 | 1.56 GB |  |
| C47-wt/lost-gun | lost-gun | 2026-12-25 20:22 | 1.33 GB |  |
| C47-wt/a3-slot2 | (detached ff8fec41) | 2026-12-24 23:24 | 1.32 GB |  |
| C47/.claude/worktrees/agent-a5b0cfe3cf79ededa | worktree-agent-a5b0cfe3cf79ededa | 2026-12-19 23:35 | 1.25 GB |  |
| C47/.claude/worktrees/agent-a4a58ee9f0372a7a4 | worktree-agent-a4a58ee9f0372a7a4 | 2026-12-21 04:56 | 1.19 GB |  |
| C47/.claude/worktrees/agent-aa1e3bcaeecb2354d | worktree-agent-aa1e3bcaeecb2354d | 2026-12-19 21:02 | 1.19 GB |  |
| C47-wt/a3-bomb-save | a3-bomb-save | 2026-12-25 18:16 | 1.15 GB |  |
| C47-wt/a3-wine-saves | a3-wine-saves | 2026-12-24 01:49 | 1.15 GB |  |
| C47-wt/a3-q44 | a3-q44 | 2026-12-24 03:16 | 1.13 GB |  |
| C47-wt/a3-sound | a3-sound | 2026-12-23 16:37 | 1.13 GB |  |
| C47/.claude/worktrees/agent-af9d0c4c8e9d794fc | worktree-agent-af9d0c4c8e9d794fc | 2026-12-20 01:54 | 1.04 GB |  |
| C47-wt/sw-gfx | q53-hud-snapshot | 2026-12-22 22:04 | 1.00 GB |  |
| C47/.claude/worktrees/agent-a7f305af915415a45 | worktree-agent-a7f305af915415a45 | 2026-12-20 02:19 | 954.4 MB |  |
| C47/.claude/worktrees/agent-afbcd05867e1b0115 | worktree-agent-afbcd05867e1b0115 | 2026-12-19 23:54 | 951.8 MB |  |
| C47/.claude/worktrees/agent-a47f99dea1727bf23 | worktree-agent-a47f99dea1727bf23 | 2026-12-20 17:06 | 951.4 MB |  |
| C47/.claude/worktrees/agent-ae2a5e1bfdf42b445 | worktree-agent-ae2a5e1bfdf42b445 | 2026-12-20 00:06 | 951.4 MB |  |
| C47/.claude/worktrees/agent-ab9d5f02e3047f8f1 | worktree-agent-ab9d5f02e3047f8f1 | 2026-12-19 22:46 | 947.8 MB |  |
| C47/.claude/worktrees/agent-af4d832b4f70a14d0 | worktree-agent-af4d832b4f70a14d0 | 2026-12-19 20:27 | 947.4 MB |  |
| C47/.claude/worktrees/agent-a9de55b82f7f06d29 | worktree-agent-a9de55b82f7f06d29 | 2026-12-20 01:22 | 943.1 MB |  |
| C47/.claude/worktrees/agent-ad8492dab3cacc88a | worktree-agent-ad8492dab3cacc88a | 2026-12-20 01:11 | 942.9 MB |  |
| C47/.claude/worktrees/agent-aa695e82d46958964 | worktree-agent-aa695e82d46958964 | 2026-12-19 22:15 | 908.3 MB |  |
| C47/.claude/worktrees/agent-ad9c55e8db23112f9 | worktree-agent-ad9c55e8db23112f9 | 2026-12-19 22:36 | 905.9 MB |  |
| C47-wt/r2-bisect | (detached 3ec24d55) | 2026-12-26 08:51 | 702.7 MB |  |
| C47-wt/r2-bisect-b | (detached 3ec24d55) | 2026-12-26 08:51 | 699.8 MB |  |
| C47-wt/dd-keep | dd-keep | 2026-12-26 05:00 | 624.9 MB | no own commits |
| C47-wt/a3-gaps2 | a3-gaps2 | 2026-12-24 12:50 | 365.9 MB |  |
| C47-wt/esc-laptop | esc-laptop | 2026-12-25 21:55 | 354.6 MB | no own commits |
| C47-wt/mansion-corner | mansion-corner | 2026-12-26 04:09 | 232.3 MB | no own commits |
| C47-wt/lap-expire | lap-expire | 2026-12-26 12:06 | 207.4 MB | commit < 24 h ago: may still be in use |
| C47-wt/mansion-lee | mansion-lee | 2026-12-26 10:41 | 195.2 MB |  |
| C47-wt/lsp-keep | lsp-keep | 2026-12-26 02:56 | 191.5 MB |  |
| C47-wt/kw-lsp | save-key-words-lsp-nohand | 2026-12-26 05:56 | 180.5 MB |  |
| C47/.claude/worktrees/agent-a3656a2c35045354c | worktree-agent-a3656a2c35045354c | 2026-12-20 20:10 | 141.2 MB |  |
| C47-wt/dual-2x | dual-2x | 2026-12-25 15:55 | 136.8 MB |  |
| C47-wt/death-wait | death-wait | 2026-12-26 00:56 | 110.0 MB |  |
| C47-wt/save-while-waiting | save-while-waiting | 2026-12-25 17:57 | 110.0 MB |  |
| C47-wt/a3-units | a3-units | 2026-12-24 11:52 | 101.5 MB |  |
| C47-wt/a3-review | a3-review | 2026-12-24 12:44 | 96.2 MB |  |
| C47-wt/search-hitch | search-hitch | 2026-12-26 00:49 | 81.9 MB |  |
| C47-wt/fall-death | fall-death | 2026-12-26 06:46 | 70.9 MB |  |
| C47-wt/lei-gate | lei-gate | 2026-12-25 15:55 | 70.2 MB |  |
| C47-wt/stairs-save | stairs-save | 2026-12-26 06:26 | 69.8 MB |  |
| C47-wt/sound-names | sound-names | 2026-12-25 20:39 | 65.0 MB |  |
| C47-wt/basement-shift | basement-shift | 2026-12-25 16:01 | 60.8 MB |  |
| C47-wt/ck-spot | ck-spot | 2026-12-26 08:31 | 56.4 MB |  |
| C47-wt/q10-worktree-hygiene | q10-worktree-hygiene | 2026-12-23 02:54 | 56.0 MB |  |
| C47-wt/own-car-quiet | own-car-quiet | 2026-12-26 03:15 | 55.5 MB |  |
| C47-wt/ship-lock | ship-lock | 2026-12-22 01:42 | 55.2 MB |  |
| C47-wt/owner-decisions | owner-decisions | 2026-12-22 01:41 | 55.2 MB |  |
| C47-wt/a3-camkeys | a3-camkeys | 2026-12-24 12:07 | 52.7 MB |  |
| C47-wt/a3-fix2 | a3-fix2 | 2026-12-24 12:04 | 51.8 MB |  |
| C47-wt/basement-way | basement-way | 2026-12-26 11:54 | 50.9 MB | commit < 24 h ago: may still be in use |
| C47-wt/owner-stop | owner-stop | 2026-12-25 23:00 | 50.8 MB |  |
| C47-wt/preset-window | preset-window | 2026-12-25 23:10 | 50.5 MB |  |
| C47-wt/death-room | death-room | 2026-12-26 01:07 | 50.5 MB |  |
| C47-wt/a3-texts | a3-texts | 2026-12-24 12:32 | 47.4 MB |  |
| C47-wt/a3-huntcheck | a3-huntcheck | 2026-12-24 13:05 | 47.4 MB |  |
| C47-wt/a3-vprot-test | a3-vprot-test | 2026-12-24 17:24 | 47.1 MB |  |
| C47-wt/draw-tests | draw-tests | 2026-12-25 17:39 | 47.0 MB |  |
| C47-wt/cut-door-notice | cut-door-notice | 2026-12-25 16:42 | 46.9 MB |  |
| C47-wt/a3-review2 | a3-review2 | 2026-12-24 17:22 | 46.8 MB |  |
| C47-wt/a3-playtest043 | a3-playtest043 | 2026-12-24 17:18 | 46.4 MB |  |
| C47-wt/a3-texopt | a3-texopt | 2026-12-24 12:53 | 46.2 MB |  |
| C47-wt/a3-notes | a3-notes | 2026-12-24 11:42 | 46.2 MB |  |
| C47-wt/a3-full2 | a3-full2 | 2026-12-24 17:28 | 46.2 MB |  |
| C47-wt/a3-f9proof | a3-f9proof | 2026-12-24 13:02 | 46.2 MB |  |
| C47-wt/a3-docstrings | a3-docstrings | 2026-12-24 12:41 | 46.1 MB |  |
| C47-wt/a3-gaps | a3-gaps | 2026-12-24 11:51 | 46.0 MB |  |
| C47-wt/a3-perf-read | a3-perf-read | 2026-12-24 12:41 | 45.9 MB |  |
| C47-wt/a3-levels2 | a3-levels2 | 2026-12-24 12:07 | 45.8 MB |  |
| C47-wt/a3-levels | a3-levels | 2026-12-24 11:41 | 45.7 MB |  |
| C47-wt/a3-handover | a3-handover | 2026-12-23 20:26 | 44.5 MB |  |
| C47-wt/a3-sbpreview | a3-sbpreview | 2026-12-23 19:45 | 44.4 MB |  |
| C47-wt/a3-jadecrash | a3-jadecrash | 2026-12-23 20:22 | 44.2 MB |  |
| C47-wt/a3-queue-timeout | a3-queue-timeout | 2026-12-23 03:29 | 43.9 MB |  |
| C47-wt/a3-flake | a3-flake | 2026-12-23 03:39 | 43.9 MB |  |
| C47-wt/a3-eyes | a3-eyes | 2026-12-23 03:31 | 43.7 MB |  |
| C47-wt/a3-nightly-lock | a3-nightly-lock | 2026-12-23 03:18 | 43.7 MB |  |
| C47-wt/a3-sigs | a3-sigs | 2026-12-23 03:07 | 43.7 MB |  |
| C47-wt/a3-q8 | a3-q8 | 2026-12-23 03:16 | 43.7 MB |  |
| C47-wt/linux-wine | linux-wine | 2026-12-23 19:54 | 43.7 MB |  |
| C47-wt/audit68 | audit68 | 2026-12-21 23:05 | 43.4 MB |  |
| C47-wt/audit10 | audit10 | 2026-12-21 23:53 | 43.1 MB |  |
| C47-wt/audit13 | audit13 | 2026-12-21 23:50 | 43.0 MB |  |
| C47-wt/audit11 | audit11 | 2026-12-21 23:51 | 43.0 MB |  |
| C47-wt/audit12 | audit12 | 2026-12-21 23:54 | 42.9 MB |  |
| C47-wt/audit9 | audit9 | 2026-12-21 23:51 | 42.9 MB |  |
| C47-wt/cleanups | cleanups | 2026-12-21 23:11 | 42.8 MB |  |
| C47-wt/proofs68 | proofs68 | 2026-12-21 23:59 | 42.7 MB |  |
| C47-wt/fixes-apply | fixes-apply | 2026-12-21 23:57 | 42.6 MB |  |
| ../AI/qwen_eval/C47_live | (detached 9a88f86e) | 2026-12-20 16:04 | 41.9 MB |  |
| ../AI/qwen_eval/C47_pre | (detached 366e3da8) | 2026-12-19 21:03 | 41.7 MB |  |

## Merged but not clean (look before removing)

"build output only" = the only changes are files the build rewrites (mod/assets/dsoal/c47load.dll / mod/assets/plugins/); no work of its own.

| Worktree | Branch | Last commit | Size | Local changes |
|---|---|---|---|---|
| C47/.claude/worktrees/agent-aa3148eb456386598 | script-check-1224 | 2026-12-24 21:05 | 3.55 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a8803e43d74c6d799 | worktree-agent-a8803e43d74c6d799 | 2026-12-21 11:01 | 2.37 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-tools | sw-tools | 2026-12-22 19:54 | 2.29 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/minigun-walk | minigun-c14 | 2026-12-23 20:11 | 2.22 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q54b-installer-keys | q54b-installer-keys | 2026-12-23 00:08 | 2.04 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a7e6dc93eb320f448 | worktree-agent-a7e6dc93eb320f448 | 2026-12-20 19:53 | 2.02 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q28-startup | q28-startup-race | 2026-12-22 14:24 | 1.80 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a09da4093eab24686 | faster-suite2-1224 | 2026-12-24 13:04 | 1.73 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a0ed7112b78314304 | save-safety-1224 | 2026-12-24 20:45 | 1.71 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a2a2199cbd7cc0686 | open-items-1224 | 2026-12-24 23:22 | 1.69 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/saves | saves | 2026-12-06 13:00 | 1.66 GB | **build output only** - 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, mod/assets/plugins/ |
| C47-wt/keyhole | keyhole-nits | 2026-12-23 19:48 | 1.57 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ab8a0ba88833a0cce | worktree-agent-ab8a0ba88833a0cce | 2026-12-21 21:44 | 1.55 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-movement | sw-movement | 2026-12-22 21:24 | 1.50 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q42-sneak-nan | q42-sneak-nan | 2026-12-22 18:51 | 1.43 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-saves | sw-saves | 2026-12-23 02:05 | 1.35 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-audio | q56-fair-audio | 2026-12-23 19:45 | 1.34 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-firemode2 | sw-firemode2 | 2026-12-23 14:29 | 1.32 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-aeb835052eba799ef | worktree-agent-aeb835052eba799ef | 2026-12-21 13:03 | 1.32 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/trespass-load | trespass-load | 2026-12-26 04:00 | 1.32 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/crouch-fix | crouch-fix | 2026-12-22 07:02 | 1.32 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-m60 | q48-water-gun | 2026-12-23 02:07 | 1.31 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/jump-key | jump-charge | 2026-12-23 19:53 | 1.27 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a7cd7c079e8cd9604 | worktree-agent-a7cd7c079e8cd9604 | 2026-12-21 11:31 | 1.26 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a1809e46278a32056 | footsteps-1224 | 2026-12-24 12:51 | 1.22 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ac840afc6de1f8f42 | worktree-agent-ac840afc6de1f8f42 | 2026-12-21 16:36 | 1.22 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q43-freelook-run | q43-freelook-run | 2026-12-23 01:12 | 1.21 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a683778d70ff3419e | worktree-agent-a683778d70ff3419e | 2026-12-21 19:34 | 1.21 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/knife-aim | knife-aim | 2026-12-23 20:55 | 1.19 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/saves-browser | saves-browser | 2026-12-23 22:35 | 1.18 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ac2f4eaa7aae893fe | worktree-agent-ac2f4eaa7aae893fe | 2026-12-19 18:11 | 1.18 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/menu-load-045 | menu-load-045 | 2026-12-26 18:58 (< 24 h: may be in use) | 1.17 GB | **build output only** - 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, mod/assets/plugins/ |
| C47-wt/q62-c3-1-compile | q62-c3-1-compile | 2026-12-23 15:02 | 1.16 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a54c325dbab7ca3df | worktree-agent-a54c325dbab7ca3df | 2026-12-21 07:21 | 1.16 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-jungle | q47b-arrows-behind | 2026-12-23 02:52 | 1.16 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q60b-take-timing | q60b-take-timing | 2026-12-23 20:13 | 1.15 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/head-pitch | head-pitch | 2026-12-23 09:09 | 1.15 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a284ac88656a8bbe8 | signs-1224 | 2026-12-24 16:01 | 1.15 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sight-shoulders | world-spot | 2026-12-25 12:41 | 1.14 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/fp-lookdown | fp-lookdown | 2026-12-23 02:49 | 1.14 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/saves-menu | saves-menu | 2026-12-23 02:51 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q54c-test-fix | q54c-test-fix | 2026-12-23 04:13 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/test-throughput | test-throughput | 2026-12-23 21:39 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/focus | focus | 2026-12-23 03:26 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-syringe | a3-syringe | 2026-12-23 20:04 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a95297e92fe8c5078 | worktree-agent-a95297e92fe8c5078 | 2026-12-20 20:05 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/focus-crt | focus-crt | 2026-12-23 10:16 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a3d6da8bb7451cbcd | worktree-agent-a3d6da8bb7451cbcd | 2026-12-21 10:52 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-laptopkey | a3-laptopkey | 2026-12-23 20:06 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/keybinds | keybinds | 2026-12-22 23:28 | 1.13 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q7-menu-pointer | q7-menu-pointer | 2026-12-23 00:42 | 1.12 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-wrap | a3-wrap | 2026-12-23 03:10 | 1.12 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q60-take-menu | q60-take-menu | 2026-12-23 13:00 | 1.12 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/saves-fix | saves-fix | 2026-12-23 10:02 | 1.12 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/ai-fix | ai-fix | 2026-12-22 07:20 | 1.09 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/f9-early | f9-early-scene | 2026-12-23 14:26 | 1.09 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/menu-route | menu-route | 2026-12-23 14:15 | 1.09 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ae61c1e4aac1dd307 | worktree-agent-ae61c1e4aac1dd307 | 2026-12-21 14:36 | 1.05 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ab4341bb64b370b93 | worktree-agent-ab4341bb64b370b93 | 2026-12-21 17:35 | 1.03 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-afbdad6a03a8022a4 | worktree-agent-afbdad6a03a8022a4 | 2026-12-21 15:40 | 1.02 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/gfx-fix | gfx-fix | 2026-12-22 07:10 | 1.02 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q6-stock-switches | q6-stock-switches | 2026-12-22 20:17 | 1.00 GB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a58f846df49b0cb3a | worktree-agent-a58f846df49b0cb3a | 2026-12-20 20:14 | 1021.1 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/play-c13 | play-c13 | 2026-12-23 21:48 | 1007.7 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-acaee8b21b5d097b3 | worktree-agent-acaee8b21b5d097b3 | 2026-12-21 05:41 | 1001.2 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-abf1015f0f858eaaf | worktree-agent-abf1015f0f858eaaf | 2026-12-20 19:23 | 998.8 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/combat-fix | combat-fix | 2026-12-22 05:46 | 988.2 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ad651fc6ffd4715ef | worktree-agent-ad651fc6ffd4715ef | 2026-12-21 13:34 | 986.0 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/menus-fix | menus-fix | 2026-12-22 07:07 | 983.0 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/saves-fail | saves-fail | 2026-12-22 06:35 | 982.0 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q5-judging-checks | q5-judging-checks | 2026-12-22 15:53 | 980.9 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-firemode | sw-firemode | 2026-12-22 18:57 | 980.1 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/sw-crash-c22 | q44-geom-root | 2026-12-23 01:35 | 980.0 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-af2055c5e2215ba45 | worktree-agent-af2055c5e2215ba45 | 2026-12-21 18:58 | 979.2 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/patrol-face | patrol-face | 2026-12-22 00:21 | 978.7 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q12-pause-difficulty | q12-pause-difficulty | 2026-12-22 07:22 | 977.8 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/rating-off | rating-off | 2026-12-21 22:59 | 977.2 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q13-keys-page | q13-keys-page | 2026-12-22 11:01 | 975.9 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/q3-quick-items | q3-quick-items | 2026-12-22 04:05 | 974.7 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/golden | golden | 2026-12-21 23:24 | 969.2 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ad78c30b31095a6df | worktree-agent-ad78c30b31095a6df | 2026-12-21 18:37 | 962.4 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a1efc57fefe2912bd | worktree-agent-a1efc57fefe2912bd | 2026-12-21 14:21 | 953.4 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a88b3c40ab0bc1a1e | worktree-agent-a88b3c40ab0bc1a1e | 2026-12-21 18:53 | 952.4 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-ae28ae29ad1454200 | worktree-agent-ae28ae29ad1454200 | 2026-12-20 19:03 | 952.2 MB | **build output only** - 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, mod/assets/plugins/ |
| C47/.claude/worktrees/agent-ad213e2308a626a29 | worktree-agent-ad213e2308a626a29 | 2026-12-20 17:50 | 950.7 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-aa98e32f38869b3cc | worktree-agent-aa98e32f38869b3cc | 2026-12-21 05:54 | 948.1 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/hotel-marks | hotel-marks | 2026-12-26 01:22 | 705.7 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-ini | a3-ini | 2026-12-24 11:43 | 51.4 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-hunt | a3-hunt | 2026-12-24 11:38 | 51.0 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-frame | a3-frame | 2026-12-24 11:47 | 51.0 MB | **build output only** - 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/pt-1227-round2 | pt-1227-round2 | 2026-12-26 15:14 (< 24 h: may be in use) | 10.13 GB | 1 changed, 51 untracked: tools/remote.py, tools/scratch/after_load.py, tools/scratch/after_restart_new.py, ... |
| C47-wt/pt-1226-final | pt-1226-final | 2026-12-26 00:00 | 7.58 GB | 1 changed, 32 untracked: tools/remote.py, tasks/notes/status-page-crash.md, tools/scratch/donor_cmp.py, ... |
| C47/.claude/worktrees/agent-ab6d274424b36c755 | syringe-crash-1224 | 2026-12-24 23:59 | 2.80 GB | 0 changed, 1 untracked: tools/scratch/tower1224/ |
| C47-wt/pt-1227-step2 | pt-1227-step2 | 2026-12-26 05:00 | 2.57 GB | 1 changed, 9 untracked: tools/remote.py, tools/scratch/door_stuck.py, tools/scratch/lap_alone.py, ... |
| C47-wt/owner-1225 | owner-1225 | 2026-12-25 16:58 | 2.24 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/o1225/ |
| C47/.claude/worktrees/agent-aae7f20b5237c2d55 | startup-death-1224 | 2026-12-24 17:41 | 2.21 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/re/headless_old.py |
| C47-wt/c14-all | c14-all | 2026-12-25 21:49 | 2.08 GB | 1 changed, 0 untracked: tools/tests/test_end_screen_shot.py |
| C47/.claude/worktrees/agent-a19b737c4015ebce7 | triage-data-1224 | 2026-12-24 17:13 | 1.84 GB | 1 changed, 34 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/ed.py, tools/scratch/ed1.py, ... |
| C47-wt/roof-view | roof-view | 2026-12-26 02:07 | 1.82 GB | 0 changed, 1 untracked: tools/scratch/rv/ |
| C47-wt/tex-upscale | tex-upscale | 2026-12-07 09:48 | 1.81 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tasks/notes/img/seams/ |
| C47-wt/laptop-up-frames | laptop-up-frames | 2026-12-25 21:55 | 1.59 GB | 4 changed, 3 untracked: plugins/c47menu/src/airport.rs, plugins/c47menu/src/laptop.rs, plugins/c47menu/src/ls_pure.rs, ... |
| C47/.claude/worktrees/agent-a7465d4a045a2a542 | triage-plugins-1224 | 2026-12-24 17:47 | 1.56 GB | 1 changed, 52 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/g1224/, tools/scratch/guards-setup.log, ... |
| C47/.claude/worktrees/agent-a3617f7c762543aa6 | next-merge | 2026-12-24 17:50 | 1.55 GB | 1 changed, 2 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/build-ballers.log, tools/scratch/setup-ballers.log |
| C47-wt/hunt-hear | footstep-check | 2026-12-26 06:00 | 1.54 GB | 0 changed, 9 untracked: tools/scratch/hh_catch.py, tools/scratch/hh_fix.py, tools/scratch/hh_install.py, ... |
| C47-wt/garden-route | garden-route | 2026-12-25 13:56 | 1.28 GB | 0 changed, 1 untracked: tools/scratch/gr/ |
| C47-wt/jade-fable | jade-fable | 2026-12-24 16:47 | 1.28 GB | 1 changed, 16 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/_pt042.rs, tools/scratch/jade2.py, ... |
| C47-wt/footstep-turn | footstep-turn | 2026-12-25 16:20 | 1.24 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/ft/ |
| C47-wt/laptop-space | laptop-space | 2026-12-25 19:34 | 1.21 GB | 0 changed, 1 untracked: tools/scratch/pad_laptop_space_probe.py |
| C47-wt/a3-save-state | a3-save-state | 2026-12-25 20:05 | 1.21 GB | 0 changed, 3 untracked: tools/scratch/busy_states_scan.py, tools/scratch/c41_bool_probe.py, tools/scratch/c43_route_probe.py |
| C47-wt/a3-agfix | a3-agfix | 2026-12-25 13:57 | 1.20 GB | 0 changed, 1 untracked: tools/scratch/f9_crash_loop.py |
| C47-wt/mansion-patrols | mansion-patrols | 2026-12-25 16:02 | 1.18 GB | 1 changed, 2 untracked: mod/assets/dsoal/c47load.dll, tasks/notes/mansion-patrols/garrote-beside-door.mp4, tasks/notes/mansion-patrols/guards-birds-eye.mp4 |
| C47-wt/gameover | gameover | 2026-12-23 09:06 | 1.17 GB | 1 changed, 3 untracked: mod/assets/dsoal/c47load.dll, tools/tests/probe_gameover.py, tools/tests/probe_gameover2.py, ... |
| C47-wt/a3-slot | a3-slot | 2026-12-24 12:53 | 1.13 GB | 0 changed, 1 untracked: tools/tests/test_game_clock.py |
| C47-wt/a3-keysrow | a3-keysrow | 2026-12-23 20:25 | 1.13 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/probe_jade_crash.py |
| C47-wt/sw-rating | q55-wrap-sites | 2026-12-23 00:25 | 1.12 GB | 1 changed, 3 untracked: mod/assets/dsoal/c47load.dll, tools/tests/probe_q14.py, tools/tests/probe_q21.py, ... |
| C47-wt/disarm-021 | disarm-023 | 2026-12-10 19:00 | 1.12 GB | 1 changed, 24 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/patch_note_6e.py, tools/scratch/patch_rr_disarm_fetch.py, ... |
| C47-wt/graphics | graphics | 2026-12-03 12:49 | 1.12 GB | 1 changed, 14 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/fixnul.py, tools/scratch/l14.txt, ... |
| C47/.claude/worktrees/agent-a53f7ff49df10cc6c | worktree-agent-a53f7ff49df10cc6c | 2026-12-19 23:04 | 942.9 MB | 0 changed, 1 untracked: tools/scratch/flyer_probe.py |
| C47-wt/a2-smgkey | a2-triage | 2026-12-15 00:08 | 930.7 MB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/probe_smgkey.py |
| C47-wt/elevator-drag | elevator-knife-fix | 2026-12-10 22:45 | 841.6 MB | 1 changed, 9 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/elev_drag_probe.py, tools/scratch/elev_knife_probe.py, ... |
| C47-wt/a2-bandana | a2-bandana | 2026-12-16 22:31 | 795.1 MB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/probe_bandana.py |
| C47-wt/draw-keys | draw-keys | 2026-12-26 02:33 | 747.1 MB | 0 changed, 2 untracked: tools/scratch/dk_pictures.py, tools/scratch/polite.py |
| C47-wt/disarm | disarm | 2026-12-06 23:21 | 729.8 MB | 0 changed, 1 untracked: tools/scratch/disarm_compile_probe.py |
| C47-wt/a2-bisect | (detached 18dfdfe1) | 2026-12-05 23:59 | 700.2 MB | 2 changed, 0 untracked: mod/assets/dsoal/c47load.dll, tools/tests/test_saves_ragdoll.py |
| C47-wt/patdown-pairs | patdown-pairs | 2026-12-26 05:23 | 631.4 MB | 0 changed, 2 untracked: tools/scratch/pairs_scan.py, tools/scratch/polite.py |
| C47-wt/load-wake | load-wake | 2026-12-26 00:36 | 621.7 MB | 0 changed, 4 untracked: tools/scratch/lw_after.sh, tools/scratch/lw_chain.sh, tools/scratch/lw_chain2.sh, ... |
| C47-wt/fp-third-person | fp-third-person | 2026-12-02 06:38 | 621.3 MB | 1 changed, 9 untracked: tools/scratch/lei_cutseq_probe.py, tools/scratch/fp3_anim.py, tools/scratch/fp3_ladder.py, ... |
| C47-wt/sa-font | sa-font | 2026-12-26 13:45 (< 24 h: may be in use) | 274.9 MB | 0 changed, 5 untracked: tools/scratch/bars_ctl.py, tools/scratch/bars_rep.py, tools/scratch/ctx_720.py, ... |
| C47-wt/reload-suitcase | reload-suitcase | 2026-12-25 17:58 | 147.3 MB | 0 changed, 18 untracked: tools/scratch/after/, tools/scratch/b_after.log, tools/scratch/b_dual_after.log, ... |
| C47-wt/scene-refs | scene-refs | 2026-12-25 16:59 | 125.2 MB | 0 changed, 2 untracked: tools/scratch/apply_sr.py, tools/scratch/chk.ps1 |
| C47-wt/a2-a2c | a2-leaves-a2c | 2026-12-11 12:35 | 115.7 MB | 0 changed, 1 untracked: tools/scratch/armory_survey.py |
| C47-wt/end-screen-rows | end-screen-rows | 2026-12-25 18:38 | 114.6 MB | 0 changed, 1 untracked: tools/scratch/end_rows_pic.py |
| C47-wt/sa-review | sa-review | 2026-12-26 13:41 (< 24 h: may be in use) | 61.5 MB | 1 changed, 0 untracked: plugins/c47menu/src/sa_font.rs |
| C47-wt/frisk-new-guns | frisk-new-guns | 2026-12-25 16:37 | 59.3 MB | 0 changed, 3 untracked: tools/scratch/apply_fg.py, tools/scratch/fg_parse.py, tools/scratch/wsets.py |
| C47-wt/ab-score | (detached 199c23ae) | 2026-12-24 11:48 | 45.7 MB | 0 changed, 1 untracked: tools/scratch/score/ |
| C47-wt/a3-lod | a3-lod | 2026-12-23 13:00 | 44.5 MB | 0 changed, 1 untracked: tools/scratch/probe_jade_crash.py |
| C47-wt/swarm-notes | swarm-notes | 2026-12-21 23:21 | 42.7 MB | 0 changed, 10 untracked: tasks/notes/bughunt-ai.md, tasks/notes/bughunt-c47turn.md, tasks/notes/bughunt-combat.md, ... |

## Registered but folder missing or unreadable

(none)

## Not merged (newest first)

| Worktree | Branch | Last commit | Size | Clean |
|---|---|---|---|---|
| C47-wt/join-trial-a3 | a2-join-trial-2-a3 | 2026-12-27 11:05 | 1.62 GB | 1 changed, 1 untracked: tools/tests/menu_gametest_lib.py, tools/join_smoke_data/ |
| C47-wt/hideout-b | hideout-b-a3 | 2026-12-27 11:01 | 672.3 MB | yes |
| C47-wt/night-tests | night-tests | 2026-12-27 10:54 | 297.6 MB | yes |
| C47-wt/coin-pose | coin-pose | 2026-12-27 10:53 | 1.40 GB | yes |
| C47-wt/c51-status | c51-status | 2026-12-27 10:51 | 1.35 GB | yes |
| C47-wt/campaign-a3 | campaign-logic-a3 | 2026-12-27 10:51 | 407.5 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/join-trial-3-a3 | a2-join-trial-3-a3 | 2026-12-27 10:40 | 1.61 GB | yes |
| C47-wt/diff-sync | diff-sync | 2026-12-27 09:36 | 1.35 GB | yes |
| C47-wt/night-time | night-time | 2026-12-27 08:55 | 67.0 MB | yes |
| C47-wt/join-1227 | join-1227-3 | 2026-12-27 08:36 | 1.49 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/chal-hooks-a3 | chal-hooks-a3 | 2026-12-27 08:25 | 1.41 GB | yes |
| C47-wt/night-reds | night-reds | 2026-12-27 08:03 | 69.7 MB | yes |
| C47-wt/clean-music-a3 | clean-music-a3 | 2026-12-27 07:53 | 266.5 MB | yes |
| C47-wt/stats-page-a3 | pie-short-a3 | 2026-12-27 07:51 | 325.8 MB | yes |
| C47-wt/respawn-ends | respawn-ends | 2026-12-27 07:39 | 260.9 MB | yes |
| C47-wt/pad-casual | pad-casual | 2026-12-27 07:30 | 281.5 MB | yes |
| C47-wt/who-fired-a3 | who-fired-a3 | 2026-12-27 07:28 | 259.1 MB | yes |
| C47-wt/paper-local-a3 | paper-wire-a3 | 2026-12-27 07:24 | 274.2 MB | yes |
| C47-wt/dying-sound-a3 | dying-sound-a3 | 2026-12-27 07:03 | 266.6 MB | yes |
| C47-wt/music-player-a3 | music-player-a3 | 2026-12-27 07:01 | 259.3 MB | yes |
| C47-wt/heli-hunt-a3 | heli-hunt-a3b | 2026-12-27 06:57 | 200.3 MB | yes |
| C47-wt/sus-stages | sus-stages | 2026-12-27 06:53 | 270.6 MB | yes |
| C47-wt/jungle-war-a3 | jungle-war-a3 | 2026-12-27 06:52 | 94.3 MB | yes |
| C47-wt/npc-war | npc-war | 2026-12-27 06:39 | 245.1 MB | yes |
| C47-wt/pad-status-page | pad-status-page | 2026-12-27 05:52 | 1.31 GB | yes |
| C47-wt/contract-core | contract-join | 2026-12-27 05:51 | 1.47 GB | yes |
| C47-wt/detect-clear | detect-clear | 2026-12-27 05:51 | 1.48 GB | yes |
| C47-wt/contract-cast | contract-cast | 2026-12-27 05:50 | 1.40 GB | yes |
| C47-wt/fp-guns | fp-guns | 2026-12-27 05:50 | 1.57 GB | 4 changed, 6 untracked: tasks/notes/fp-guns/pistol.jpg, tasks/notes/fp-guns/rifle.jpg, tasks/notes/fp-guns/shotgun.jpg, ... |
| C47-wt/guard-density | guard-density | 2026-12-27 05:50 | 1.36 GB | yes |
| C47-wt/wall-blood-a2 | wall-blood-a2 | 2026-12-27 05:50 | 1.85 GB | yes |
| C47-wt/second-wind-cut | second-wind-cut | 2026-12-27 04:47 | 252.2 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/flow-controls | flow-controls | 2026-12-27 03:33 | 1.39 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/flow_pick_probe.py |
| C47-wt/contract-shuffle | contract-shuffle | 2026-12-27 03:32 | 1.54 GB | yes |
| C47-wt/second-wind | second-wind | 2026-12-27 03:09 | 1.38 GB | yes |
| C47-wt/first-shot | first-shot | 2026-12-27 03:07 | 1.36 GB | yes |
| C47-wt/sniper-swap | sniper-swap | 2026-12-27 03:07 | 322.8 MB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/tall_units.py |
| C47-wt/aim-lock-2 | aim-lock-2 | 2026-12-27 02:52 | 1.42 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/detonator-pro | detonator-pro | 2026-12-27 02:36 | 80.1 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/step-timeout | step-timeout | 2026-12-27 02:30 | 64.9 MB | yes |
| C47-wt/boat-free | boat-free | 2026-12-27 02:20 | 1.35 GB | yes |
| C47-wt/aim-lock | aim-lock | 2026-12-27 02:07 | 364.5 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/armory-all | armory-all | 2026-12-27 01:51 | 2.70 GB | 0 changed, 20 untracked: tools/scratch/armory-all/build.log, tools/scratch/armory-all/build_low.py, tools/scratch/armory-all/build_wait.sh, ... |
| C47-wt/action-menu-2 | action-menu-2 | 2026-12-27 01:50 | 1.43 GB | yes |
| C47-wt/economy | economy | 2026-12-27 01:50 | 803.8 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/item-wheel | item-wheel | 2026-12-27 01:50 | 1.40 GB | yes |
| C47-wt/remote-bomb | remote-bomb | 2026-12-27 01:50 | 1.36 GB | yes |
| C47-wt/h2-map-proof | h2-map-proof | 2026-12-27 01:46 | 89.1 MB | yes |
| C47-wt/next | next | 2026-12-27 01:38 | 3.59 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/quick-046 | quick-046 | 2026-12-27 00:53 | 89.4 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/run-stock | run-stock | 2026-12-27 00:30 | 52.0 MB | yes |
| C47-wt/guards-045 | guards-045 | 2026-12-27 00:04 | 1.30 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/death-045 | death-045 | 2026-12-26 22:49 | 1.44 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/camera-045 | camera-045 | 2026-12-26 22:41 | 1.71 GB | yes |
| C47-wt/figure-045 | figure-045 | 2026-12-26 22:41 | 1.48 GB | yes |
| C47-wt/rating-on-laptop | rating-on-laptop | 2026-12-26 22:38 | 1.41 GB | yes |
| C47-wt/hideout | hideout | 2026-12-26 22:16 | 52.1 MB | yes |
| C47-wt/look-045 | look-045 | 2026-12-26 22:00 | 1.38 GB | 0 changed, 2 untracked: tools/scratch/look045_c41.py, tools/scratch/look045_mat.py |
| C47-wt/daily-report | daily-report | 2026-12-26 21:23 | 88.8 MB | yes |
| C47-wt/owner-first | owner-first | 2026-12-26 21:11 | 51.9 MB | yes |
| C47-wt/laptop-clean | laptop-clean | 2026-12-26 21:09 | 51.9 MB | yes |
| C47-wt/next-046 | next-046 | 2026-12-26 21:02 | 1.87 GB | yes |
| C47-wt/garden-046 | garden-046 | 2026-12-26 20:53 | 77.7 MB | 0 changed, 1 untracked: tools/scratch/g46/ |
| C47-wt/fail-page | fail-page | 2026-12-26 20:46 | 251.4 MB | yes |
| C47-wt/drain-gap | drain-gap | 2026-12-26 20:42 | 64.4 MB | yes |
| C47-wt/c2-1-suit | c2-1-suit | 2026-12-26 20:37 | 1.21 GB | 4 changed, 1 untracked: tasks/notes/c2-1-suit/PLAN.md, tools/re/c21_walk.py, tools/rr_c21_suit.py, ... |
| C47-wt/warn-per-guard | warn-per-guard | 2026-12-26 20:35 | 51.9 MB | yes |
| C47-wt/silos | silos | 2026-12-26 20:32 | 1.23 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/silos/mapcache/ |
| C47-wt/retirement | retirement | 2026-12-26 20:28 | 1.37 GB | 3 changed, 0 untracked: mod/assets/dsoal/c47load.dll, plugins/c47menu/src/retirement.rs, tools/tests/test_retirement.py |
| C47-wt/suspicion-gestures | suspicion-gestures | 2026-12-26 20:23 | 914.8 MB | 1 changed, 14 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/sg/clips.py, tools/scratch/sg/h2fmt.py, ... |
| C47-wt/laptop-dates | laptop-dates | 2026-12-26 20:18 | 1.35 GB | 2 changed, 0 untracked: plugins/c47menu/src/lapdate.rs, tools/tests/test_laptop_dates.py |
| C47-wt/respawn-item | respawn-item | 2026-12-26 20:10 | 1.39 GB | 3 changed, 0 untracked: mod/assets/dsoal/c47load.dll, plugins/c47menu/src/respawn_item.rs, tools/tests/test_respawn_item.py |
| C47-wt/blood-trail | blood-trail | 2026-12-26 20:04 | 1.45 GB | 3 changed, 0 untracked: mod/assets/dsoal/c47load.dll, tools/tests/test_blood_trail.py, tools/tests/test_blood_trail_load.py |
| C47-wt/bm-watch | bm-watch | 2026-12-26 19:57 | 51.8 MB | yes |
| C47-wt/contract-mode | contract-mode | 2026-12-26 19:56 | 51.9 MB | yes |
| C47-wt/target-manhunt | target-manhunt | 2026-12-26 19:56 | 712.5 MB | 1 changed, 12 untracked: tools/scratch/manhunt/q.py, tools/scratch/manhunt/C1_4_cells.npy, tools/scratch/manhunt/C3_1_cells.npy, ... |
| C47-wt/slot-gate | slot-gate | 2026-12-26 19:54 | 53.0 MB | yes |
| C47-wt/guards-clean-up | guards-clean-up | 2026-12-26 19:49 | 627.2 MB | 4 changed, 10 untracked: mod/assets/dsoal/c47load.dll, plugins/c47menu/src/cleanup.rs, tools/rr_cleanup.py, ... |
| C47-wt/hud-tv | hud-tv | 2026-12-26 19:45 | 1.40 GB | 6 changed, 10 untracked: mod/assets/dsoal/c47load.dll, plugins/c47menu/src/hs_pure.rs, plugins/c47menu/src/hud_edges.rs, ... |
| C47-wt/lei-split | lei-save | 2026-12-26 19:23 | 1.17 GB | yes |
| C47-wt/coin-046 | coin-046 | 2026-12-26 19:18 | 51.9 MB | yes |
| C47-wt/mansion-046 | mansion-046 | 2026-12-26 19:18 | 257.4 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/body-stack | body-stack | 2026-12-26 19:11 | 1.19 GB | 5 changed, 3 untracked: mod/assets/dsoal/c47load.dll, plugins/c47turn/src/body_pure.rs, plugins/c47turn/src/body_stack.rs, ... |
| C47-wt/load-guard-2 | menu-load-lock | 2026-12-26 18:58 | 1.38 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/queue-words | queue-words | 2026-12-26 18:49 | 64.2 MB | yes |
| C47-wt/esc-cut | esc-cut | 2026-12-26 18:47 | 1.17 GB | 0 changed, 1 untracked: tools/tests/test_zz_esc_probe.py |
| C47-wt/rl-crash | rl-crash | 2026-12-26 18:32 | 1.17 GB | yes |
| C47-wt/pause-stats | pause-stats | 2026-12-26 18:26 | 1.35 GB | yes |
| C47-wt/c21-deal-load | c21-deal-load | 2026-12-26 18:03 | 51.9 MB | yes |
| C47-wt/space-hitch | space-hitch | 2026-12-26 17:51 | 1.34 GB | yes |
| C47-wt/world-spot-2 | world-spot-2 | 2026-12-26 17:21 | 1.32 GB | yes |
| C47-wt/long-sleep | long-sleep | 2026-12-26 17:10 | 1.17 GB | yes |
| C47-wt/mutate-nobase | mutate-nobase | 2026-12-26 16:52 | 52.1 MB | yes |
| C47-wt/q-fire-escape | j10-queue | 2026-12-26 16:29 | 1.17 GB | yes |
| C47-wt/next-047 | next-047 | 2026-12-26 16:17 | 1.37 GB | yes |
| C47-wt/j15-drown | j15-drown | 2026-12-26 16:15 | 1.46 GB | yes |
| C47-wt/j6-ag | j6-ag | 2026-12-26 15:37 | 214.7 MB | yes |
| C47-wt/j7-loud | j7-loud | 2026-12-26 15:25 | 72.1 MB | yes |
| C47-wt/j5-harness | j5-harness | 2026-12-26 15:06 | 1.19 GB | yes |
| C47-wt/gate-wing | gate-wing | 2026-12-26 15:03 | 52.1 MB | yes |
| C47-wt/scen-1226 | scen-1226 | 2026-12-26 15:02 | 1.33 GB | 0 changed, 11 untracked: tools/scratch/scen1226/gate_probe.py, tools/scratch/scen1226/gate_probe2.py, tools/scratch/scen1226/gate_probe3.py, ... |
| C47-wt/sig-static | sig-static | 2026-12-26 15:02 | 51.7 MB | yes |
| C47-wt/thumb-late | thumb-late | 2026-12-26 14:43 | 202.2 MB | yes |
| C47-wt/hud-settle | hud-settle | 2026-12-26 14:33 | 61.3 MB | yes |
| C47-wt/trial-fix | trial-fix | 2026-12-26 14:22 | 183.6 MB | 1 changed, 11 untracked: tools/tests/test_laptop_space.py, tools/scratch/esc_brief_timing.py, tools/scratch/esc_cut.py, ... |
| C47-wt/ar-presses | ar-presses | 2026-12-26 14:20 | 51.4 MB | yes |
| C47-wt/bp-frames | bp-frames | 2026-12-26 14:16 | 53.3 MB | yes |
| C47-wt/jungle-cover | jungle-cover | 2026-12-26 11:29 | 789.6 MB | 0 changed, 16 untracked: tools/scratch/bush_common.py, tools/scratch/cells41.npy, tools/scratch/cover_probe.py, ... |
| C47-wt/shop-2x-line | shop-2x-line | 2026-12-26 11:14 | 1.27 GB | yes |
| C47-wt/coin-walk | coin-load-test | 2026-12-26 11:04 | 224.3 MB | yes |
| C47-wt/garden-fix | garden-fix | 2026-12-26 10:51 | 1.78 GB | 0 changed, 1 untracked: tools/scratch/gf/ |
| C47-wt/hero-none | hero-none | 2026-12-26 10:13 | 201.9 MB | yes |
| C47-wt/coin-shop | coin-shop | 2026-12-26 06:10 | 1.45 GB | 3 changed, 11 untracked: plugins/c47menu/src/coin.rs, tools/tests/test_coin.py, tools/tests/test_coin_shop.py, ... |
| C47-wt/all-on | all-on | 2026-12-26 05:56 | 20.89 GB | 1 changed, 41 untracked: tools/scratch/ao_dist2.py, tools/scratch/ao_after_owner.sh, tools/scratch/ao_build.sh, ... |
| C47-wt/hear-tests | hear-tests | 2026-12-26 05:56 | 2.13 GB | yes |
| C47-wt/item-msg | item-msg | 2026-12-26 05:53 | 58.8 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/save-key-words | save-key-words | 2026-12-26 05:09 | 1.35 GB | 2 changed, 0 untracked: mod/assets/dsoal/c47load.dll, tools/re/headless.py |
| C47-wt/smith-ref-step2 | smith-ref-step2 | 2026-12-26 04:54 | 50.6 MB | yes |
| C47-wt/fire-escape | fire-escape-final | 2026-12-26 03:54 | 1.68 GB | 1 changed, 264 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/HOLD, tools/scratch/a_ud_nowall.log, ... |
| C47-wt/smith-ref | smith-ref | 2026-12-26 03:36 | 1.17 GB | 2 changed, 0 untracked: mod/assets/dsoal/c47load.dll, tools/tests/test_saves_escort_smith.py |
| C47-wt/lsp-keep-stall | lsp-keep-stall | 2026-12-26 02:31 | 181.3 MB | yes |
| C47-wt/step2-dry | step2-dry | 2026-12-26 00:09 | 227.7 MB | yes |
| C47/.claude/worktrees/agent-af43d4dc062be8e73 | throw-stale-body | 2026-12-25 23:53 | 5.08 GB | 1 changed, 21 untracked: tools/tests/test_throw_repeat.py, tools/scratch/drag_nth.py, tools/scratch/elev_with.py, ... |
| C47-wt/antigravity | antigravity | 2026-12-25 23:19 | 23.6 MB | 1 changed, 0 untracked: tasks/HANDOFF.md |
| C47-wt/hear-1226 | hear-1226 | 2026-12-25 22:53 | 1.42 GB | 1 changed, 0 untracked: tools/tests/test_playthrough_messy.py |
| C47-wt/rating-laptop | rating-laptop | 2026-12-25 22:26 | 137.1 MB | yes |
| C47-wt/new-mission | new-mission | 2026-12-25 21:51 | 207.1 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/install-loud | install-loud | 2026-12-25 20:49 | 66.3 MB | yes |
| C47-wt/loud-installer | loud-installer | 2026-12-25 20:35 | 654.5 MB | yes |
| C47-wt/a3-bridge | a3-bridge | 2026-12-25 20:10 | 1.15 GB | 0 changed, 3 untracked: tools/scratch/bridge_fence_probe.py, tools/scratch/c41_index_probe.py, tools/scratch/far_bank_solids.py |
| C47-wt/shift-1225e | shift-1225e | 2026-12-25 19:58 | 1.28 GB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/addr_probe.py |
| C47-wt/skip-prompt | skip-prompt | 2026-12-25 18:34 | 112.9 MB | yes |
| C47-wt/save-scene-cap | save-scene-cap | 2026-12-25 18:01 | 156.2 MB | 0 changed, 3 untracked: tools/scratch/ck.txt, tools/scratch/pu.txt, tools/scratch/ssc_edit.py |
| C47-wt/jungle-truck | jungle-truck | 2026-12-25 17:43 | 1.46 GB | 1 changed, 80 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/truck/CAMP.txt, tools/scratch/truck/ROAD.txt, ... |
| C47-wt/draw-save | draw-save | 2026-12-25 17:38 | 1.20 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/c4-3-suit | c4-3-suit | 2026-12-25 17:33 | 108.4 MB | 0 changed, 1 untracked: tools/scratch/c43/ |
| C47-wt/more-slots | more-slots | 2026-12-25 17:33 | 1.14 GB | 1 changed, 64 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/audit.txt, tools/scratch/audit_build.log, ... |
| C47-wt/disarm-room | disarm-room | 2026-12-25 16:59 | 59.1 MB | 0 changed, 3 untracked: tools/scratch/apply_dr.py, tools/scratch/rooms.py, tools/scratch/rooms2.py |
| C47-wt/feet-fpu | feet-fpu | 2026-12-25 16:33 | 59.1 MB | 0 changed, 1 untracked: tools/scratch/link_ret.py |
| C47-wt/c2-2-suit | c2-2-suit | 2026-12-25 16:00 | 100.4 MB | 0 changed, 1 untracked: tools/scratch/c22suit/ |
| C47-wt/q-c2-2-suit | (detached 8efd0c15) | 2026-12-25 16:00 | 1.16 GB | 1 changed, 1 untracked: mod/features.ini, tools/scratch/c22suit/ |
| C47-wt/hook-returns | hook-returns | 2026-12-25 15:58 | 105.6 MB | yes |
| C47-wt/fire-axe | fire-axe | 2026-12-25 15:56 | 146.9 MB | yes |
| C47-wt/q-fire-axe | (detached 99b56758) | 2026-12-25 15:56 | 1.20 GB | 1 changed, 0 untracked: mod/features.ini |
| C47-wt/a3-clone | a3-clone | 2026-12-25 14:56 | 59.6 MB | yes |
| C47-wt/ag-installer | ag-installer | 2026-12-25 14:28 | 1.14 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/jump-air | jump-air | 2026-12-25 13:23 | 1.57 GB | yes |
| C47-wt/map-draw | map-draw | 2026-12-25 12:53 | 65.1 MB | yes |
| C47-wt/a3-q1 | a3-q1 | 2026-12-25 12:25 | 2.55 GB | yes |
| C47-wt/a3-044 | a3-poison | 2026-12-25 06:30 | 1.24 GB | yes |
| C47-wt/fable-night-2 | fable-night-2 | 2026-12-24 23:05 | 62.0 MB | 0 changed, 1 untracked: tools/scratch/fable_night/ |
| C47-wt/ab-p-enforcer | ab-p-enforcer | 2026-12-24 23:04 | 1.43 GB | yes |
| C47-wt/fable-night | fable-night | 2026-12-24 20:51 | 60.1 MB | 0 changed, 1 untracked: tools/scratch/fable_night/ |
| C47-wt/ab-l-enforcer | ab-l-enforcer | 2026-12-24 20:41 | 2.05 GB | 3 changed, 51 untracked: mod/assets/dsoal/c47load.dll, tools/rr_enforcers.py, tools/tests/test_enforcer.py, ... |
| C47-wt/ab-l-wire | ab-l-wire | 2026-12-24 18:04 | 1.20 GB | 1 changed, 13 untracked: mod/assets/dsoal/c47load.dll, tools/scratch/p1.log, tools/scratch/p10.log, ... |
| C47-wt/a3-dxt2 | a3-dxt2 | 2026-12-24 17:52 | 132.4 MB | yes |
| C47-wt/ab-p-wire | ab-p-wire | 2026-12-24 16:03 | 1.35 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-dxt | a3-dxt | 2026-12-24 13:09 | 139.7 MB | yes |
| C47-wt/ab-p-review | ab-p-review | 2026-12-24 12:41 | 45.7 MB | yes |
| C47-wt/ab-l-review | ab-l-review | 2026-12-24 12:40 | 45.7 MB | yes |
| C47-wt/a3-lod2 | a3-lod2 | 2026-12-24 12:39 | 102.4 MB | yes |
| C47-wt/a3-linux-cloud | a3-linux-cloud | 2026-12-24 01:11 | 45.2 MB | yes |
| C47-wt/a3-gha-probe | a3-gha-probe | 2026-12-24 00:47 | 46.4 MB | yes |
| C47-wt/q64-untrack-c47load | q64-untrack-c47load | 2026-12-23 11:03 | 1.12 GB | yes |
| C47-wt/minigun-contracts | minigun-contracts | 2026-12-23 03:46 | 1.25 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a3-dsmute | a3-dsmute | 2026-12-23 03:14 | 1.12 GB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-afabec4e5699bafa5 | worktree-agent-afabec4e5699bafa5 | 2026-12-20 02:42 | 957.8 MB | yes |
| C47/.claude/worktrees/agent-aa80a823825736894 | worktree-agent-aa80a823825736894 | 2026-12-18 07:46 | 45.1 MB | yes |
| C47/.claude/worktrees/agent-aa450a47e85b3f010 | worktree-agent-aa450a47e85b3f010 | 2026-12-17 04:02 | 802.8 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47/.claude/worktrees/agent-a783771cae78ec0fc | worktree-agent-a783771cae78ec0fc | 2026-12-16 15:34 | 763.8 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a2-hud-design | a2-hud-design | 2026-12-09 19:16 | 48.2 MB | yes |
| C47-wt/a2-bmanim | a2-bmanim | 2026-12-08 09:38 | 33.3 MB | yes |
| C47-wt/a2-secure | a2-secure | 2026-12-07 13:51 | 914.7 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/gun-storage | gun-storage | 2026-12-07 10:26 | 739.0 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a2-uzi | a2-uzi | 2026-12-06 13:44 | 574.9 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a2-testdebt | a2-testdebt | 2026-12-06 13:21 | 620.0 MB | 2 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/tests/test_saves_ragdoll.py, tools/tests/test_saves_uzis.py |
| C47-wt/fp-look | fp-look | 2026-12-06 13:21 | 701.1 MB | yes |
| C47-wt/charpoly | charpoly | 2026-12-06 13:03 | 813.3 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a2-ragdoll-qa | a2-ragdoll-qa | 2026-12-05 12:04 | 697.2 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a2-walk | a2-walk | 2026-12-04 15:59 | 697.0 MB | yes |
| C47-wt/a2-saves | a2-saves | 2026-12-04 01:36 | 694.7 MB | 1 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/test-results |
| C47-wt/suspicion-ui | suspicion-ui | 2026-12-03 18:57 | 693.9 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a2-poison | a2-poison | 2026-12-03 12:18 | 697.3 MB | 3 changed, 1 untracked: mod/assets/dsoal/c47load.dll, tools/re/walklib.py, tools/re/walks/walk.ini, ... |
| C47-wt/coop | coop | 2026-12-03 03:47 | 26.4 MB | yes |
| C47-wt/a2-re-cutcontent | a2-re-cutcontent | 2026-12-02 20:46 | 803.6 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |
| C47-wt/a2-noise | a2-noise | 2026-12-02 20:22 | 701.1 MB | 1 changed, 0 untracked: mod/assets/dsoal/c47load.dll |

## C47-wt folders that are not registered worktrees

| Folder | Size | Has .git |
|---|---|---|
| _bisect_asi | 0.7 MB | no |
| _bisect_target | 2.5 MB | no |
| _fontscratch | 133.7 MB | no |
| _mp | 3.92 GB | no |
| _patdown_scratch | 139.1 MB | no |
| _ready_installs | 966.3 MB | no |
| _shift2226 | 0.1 MB | no |
| a2-buymenu | 0.0 MB | no |
| a2-controller | 0.0 MB | no |
| a2-crt | 0.0 MB | no |
| a2-cwalk | 0.0 MB | no |
| a2-deathspace | 0.0 MB | no |
| a2-diffpop | 0.0 MB | no |
| a2-doubleload | 0.0 MB | no |
| a2-grade | 0.0 MB | no |
| a2-graphics | 0.0 MB | no |
| a2-harness | 0.0 MB | no |
| a2-integrate | 0.0 MB | no |
| a2-knife | 0.0 MB | no |
| a2-laptop | 0.0 MB | no |
| a2-mute | 0.0 MB | no |
| a2-nonlethal | 0.0 MB | no |
| a2-options | 0.0 MB | no |
| a2-preship | 0.0 MB | no |
| a2-preship1217 | 0.0 MB | no |
| a2-profiles | 0.0 MB | no |
| a2-qa-fpjitter | 0.0 MB | no |
| a2-qa-ui4 | 0.0 MB | no |
| a2-re-weapons | 0.0 MB | no |
| a2-regress1216 | 0.0 MB | no |
| a2-saves-base | 0.0 MB | no |
| a2-saves-profiles | 0.0 MB | no |
| a2-td2 | 0.0 MB | no |
| a2-testfix | 0.0 MB | no |
| a3-scratch | 11.0 MB | no |
| ab-key | 0.0 MB | no |
| ab-p-tools | 5.3 MB | no |
| ai-fix-logs | 0.0 MB | no |
| ai-fix-prefix | 0.8 MB | no |
| alttab | 0.0 MB | no |
| audio-009 | 0.0 MB | no |
| badass-rating | 0.0 MB | no |
| bisect | 0.0 MB | no |
| bisect021 | 0.0 MB | no |
| bm-throw | 0.0 MB | no |
| camera | 0.0 MB | no |
| color-grade | 0.0 MB | no |
| controller | 0.0 MB | no |
| crashes | 0.0 MB | no |
| fixes-009 | 0.0 MB | no |
| font-fixes | 0.0 MB | no |
| fp-chk | 0.0 MB | no |
| fp-jitter | 0.0 MB | no |
| fp-re | 0.0 MB | no |
| fp-slide | 0.0 MB | no |
| fp-walk | 0.0 MB | no |
| fp-walk-bisect | 4.2 MB | no |
| fp-walk-shots | 71.9 MB | no |
| h2-ragdoll | 0.0 MB | no |
| join_logs | 0.1 MB | no |
| kf020-scratch | 0.0 MB | no |
| knife-fix020 | 0.0 MB | no |
| knife-flight | 0.0 MB | no |
| knives | 0.0 MB | no |
| laptop-comms | 202.9 MB | no |
| level-editor | 0.0 MB | no |
| levels | 0.0 MB | no |
| load-speed | 0.0 MB | no |
| menu-hang | 0.0 MB | no |
| menus-gfx | 0.0 MB | no |
| mind palace | 355.7 MB | no |
| movement | 0.0 MB | no |
| nonlethal | 0.0 MB | no |
| optcrash | 0.0 MB | no |
| patdowns | 0.0 MB | no |
| pt018-fixes | 0.0 MB | no |
| ptr-cache-fix | 0.0 MB | no |
| rating | 0.0 MB | no |
| re-anim-blend | 0.0 MB | no |
| re-contracts | 0.0 MB | no |
| re-cutcontent | 0.0 MB | no |
| re-objectives | 0.0 MB | no |
| re-weapons | 0.0 MB | no |
| runner | 0.0 MB | no |
| runner-scratch | 0.2 MB | no |
| saves-007 | 0.0 MB | no |
| saves-dead | 0.0 MB | no |
| saves-members | 0.0 MB | no |
| saves2 | 0.0 MB | no |
| settings-launcher | 0.0 MB | no |
| ship-speed | 0.0 MB | no |
| sm-scratch | 5.6 MB | no |
| soak | 0.0 MB | no |
| solid | 3.6 MB | no |
| steam | 0.0 MB | no |
| steam-scratch | 2.2 MB | no |
| sw-audio-q56 | 41.7 MB | no |
| throw-debug | 0.0 MB | no |
| throw-debug-tmp | 132.3 MB | no |
| throw-stage4 | 0.0 MB | no |
| tml-check | 0.0 MB | no |
| ui-3 | 0.0 MB | no |
| ui-4 | 0.0 MB | no |
| ui-4-int | 0.0 MB | no |
| ui-native | 0.0 MB | no |
| walk-020 | 0.0 MB | no |
| walkthrough | 0.0 MB | no |

## *.log files in C47-wt older than 14 days (oldest first)

| File | Modified | Size |
|---|---|---|
| C47-wt/tex-upscale/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/suspicion-ui/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/saves/tools/test-results/game_dsoal/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/saves/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/gun-storage/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/fp-third-person/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/fp-look/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/disarm-021/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/disarm/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/charpoly/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-walk/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-secure/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-saves/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-re-cutcontent/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-poison/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-noise/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/a2-bisect/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-11-30 | 0.0 MB |
| C47-wt/camera_setup.log | 2026-11-30 | 0.0 MB |
| C47-wt/cam_probe.log | 2026-11-30 | 0.0 MB |
| C47-wt/wheel.log | 2026-11-30 | 0.0 MB |
| C47-wt/cam_fall.log | 2026-11-30 | 0.0 MB |
| C47-wt/cam_fall_250.log | 2026-11-30 | 0.0 MB |
| C47-wt/cam_fall_500.log | 2026-11-30 | 0.0 MB |
| C47-wt/fall_a.log | 2026-11-30 | 0.0 MB |
| C47-wt/fall_b.log | 2026-11-30 | 0.0 MB |
| C47-wt/fall_c.log | 2026-11-30 | 0.0 MB |
| C47-wt/t_modes.log | 2026-11-30 | 0.0 MB |
| C47-wt/t_modes_stock.log | 2026-11-30 | 0.0 MB |
| C47-wt/t_scope.log | 2026-11-30 | 0.0 MB |
| C47-wt/t_scope_stock.log | 2026-11-30 | 0.0 MB |
| C47-wt/reg_test_wheel_items.log | 2026-11-30 | 0.0 MB |
| C47-wt/reg_test_quick_items.log | 2026-11-30 | 0.0 MB |
| C47-wt/reg_test_garrote_camera.log | 2026-11-30 | 0.0 MB |
| C47-wt/reg_test_sprint_modifier.log | 2026-11-30 | 0.0 MB |
| C47-wt/reg_done.log | 2026-11-30 | 0.0 MB |
| C47-wt/f2.log | 2026-11-30 | 0.0 MB |
| C47-wt/f1.log | 2026-11-30 | 0.0 MB |
| C47-wt/graphics_setup.log | 2026-11-30 | 0.0 MB |
| C47-wt/patdowns-setup.log | 2026-12-01 | 0.0 MB |
| C47-wt/patdowns-build.log | 2026-12-01 | 0.0 MB |
| C47-wt/patdowns-setup2.log | 2026-12-01 | 0.0 MB |
| C47-wt/_patdown_scratch/pkg.log | 2026-12-01 | 0.0 MB |
| C47-wt/steam-scratch/setup.log | 2026-12-01 | 0.0 MB |
| C47-wt/graphics/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-01 | 0.0 MB |
| C47-wt/rating_setup.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3b.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3c.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3d.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3f.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3e.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3g.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3n.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3h.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3i.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/fp3j.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/pqb.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/pqa.log | 2026-12-02 | 0.0 MB |
| C47-wt/fp-third-person/build/t1.log | 2026-12-02 | 0.0 MB |
| C47-wt/re-objectives-setup.log | 2026-12-02 | 0.0 MB |
| C47-wt/re-weapons-setup.log | 2026-12-02 | 0.0 MB |
| C47-wt/re-weapons-build.log | 2026-12-02 | 0.0 MB |
| C47-wt/re-weapons-build2.log | 2026-12-02 | 0.0 MB |
| C47-wt/controller-setup.log | 2026-12-02 | 0.0 MB |
| C47-wt/nonlethal-setup.log | 2026-12-02 | 0.0 MB |
| C47-wt/graphics/tools/test-results/eax_variants/default.log | 2026-12-03 | 0.0 MB |
| C47-wt/graphics/tools/test-results/eax_variants/a.log | 2026-12-03 | 0.0 MB |
| C47-wt/graphics/tools/test-results/eax_variants/c.log | 2026-12-03 | 0.0 MB |
| C47-wt/graphics/tools/test-results/eax_variants/stock.log | 2026-12-03 | 0.0 MB |
| C47-wt/graphics/tools/test-results/eax_variants/b.log | 2026-12-03 | 0.0 MB |
| C47-wt/graphics/build/Hitman Codename 47 TEST/scripts/c47gfx_textures.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/C1_1_probe_game/DDrawCompat-hitman.log | 2026-12-03 | 0.0 MB |
| C47-wt/a2-poison/walk_flyer.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/build_c1_1fix.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_fix1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_fix2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_fix3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_dbg.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_dbg2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_dbg3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_fixb1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_fixb2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_fixb3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_c.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_d.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_s127.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_s16.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_s8.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_r.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_ra.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/stockrs.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_lc.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_rows.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_open.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_open2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_up.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_cui.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_cui1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_cui2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_cui3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_st1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_st2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_st3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_bar1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_bar2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_bar3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_take1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_take2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/itemmenu_take3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/t_itemmenu.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/t_qi.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/c1_4_prog.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/c1_4_prog2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_test_saves_poison_dinner.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_test_saves_c1_4_flags.log | 2026-12-03 | 0.0 MB |
| C47-wt/fp-walk-setup.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_test_saves_items.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/wi_giveall.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_test_saves_c1_4.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_test_saves_item_menu.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_c14_skip1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_c14_reenter.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_items2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/wi_giveall2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/wi_g3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/wi_g3--nogive.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_al_c12.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_al_c12b.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/body_spot.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/body_spot2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/body_spot3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/body_spot4.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_c14_r2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/body_spot5.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/body_roof.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_c14_r3.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_bodies_before.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_bodies_after.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/rb_test_saves_poison_dinner.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/rb_test_saves_c1_4_flags.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/rb_test_saves.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/rb_test_saves_respawn.log | 2026-12-03 | 0.0 MB |
| C47-wt/fp-walk-bisect/bisect.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/rb_test_saves_all_levels.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_load.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_s32.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_s2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_s16.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_s1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_n30.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_items.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_s128.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_s256.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_t0.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_t100.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_v1.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_v12.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_tt.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/walk_flyer.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_mine.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/walk_flyer2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/diag_mine2.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/stuck_diff.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/stuck_flag.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/stuck_894.log | 2026-12-03 | 0.0 MB |
| C47-wt/saves/build/r_nodialog.log | 2026-12-03 | 0.0 MB |
| C47-wt/a2-saves/motion_a2.log | 2026-12-04 | 0.0 MB |
| C47-wt/saves/build/r_motion.log | 2026-12-04 | 0.0 MB |
| C47-wt/saves/build/r_motion2.log | 2026-12-04 | 0.0 MB |
| C47-wt/saves/build/r_motion3.log | 2026-12-04 | 0.0 MB |
| C47-wt/saves/build/r_motion4.log | 2026-12-04 | 0.0 MB |
| C47-wt/saves/build/r_saves_diff.log | 2026-12-04 | 0.0 MB |
| C47-wt/saves/build/r_bodies_diff.log | 2026-12-04 | 0.0 MB |
| C47-wt/saves/build/r_bodies_diff2.log | 2026-12-04 | 0.0 MB |
| C47-wt/a2-walk/walk_c1_4_saves.log | 2026-12-04 | 0.0 MB |
| C47-wt/a2-walk/walk_c1_4_saves2.log | 2026-12-04 | 0.0 MB |
| C47-wt/re-contracts-setup.log | 2026-12-04 | 0.0 MB |
| C47-wt/re-contracts-hc-error.log | 2026-12-04 | 0.0 MB |
| C47-wt/re-contracts-hc2-error-1907.log | 2026-12-04 | 0.0 MB |
| C47-wt/re-contracts-hc.log | 2026-12-04 | 0.0 MB |
| C47-wt/re-contracts-cmp.log | 2026-12-04 | 0.0 MB |
| C47-wt/re-contracts-cmp-run.log | 2026-12-04 | 0.0 MB |
| C47-wt/re-contracts-cmp-inst.log | 2026-12-05 | 0.0 MB |
| C47-wt/charpoly_setup.log | 2026-12-05 | 0.0 MB |
| C47-wt/charpoly_probe.log | 2026-12-05 | 0.0 MB |
| C47-wt/charpoly_probe2.log | 2026-12-05 | 0.0 MB |
| C47-wt/charpoly_bis3.log | 2026-12-05 | 0.0 MB |
| C47-wt/charpoly_ig.log | 2026-12-05 | 0.0 MB |
| C47-wt/charpoly_ig_stock.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/walk_c1_4_main.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/double_load_c14_main.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_basic.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_multi_C4_1.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_multi_C1_2.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_drag.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_anim.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_falling.log | 2026-12-05 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_twice.log | 2026-12-05 | 0.0 MB |
| C47-wt/fp-walk-bp.log | 2026-12-05 | 0.0 MB |
| C47-wt/fp-walk-buildmod.log | 2026-12-05 | 0.0 MB |
| C47-wt/fp-walk-run2.log | 2026-12-05 | 0.0 MB |
| C47-wt/fp-walk-regress.log | 2026-12-05 | 0.0 MB |
| C47-wt/fp-walk-regress2.log | 2026-12-05 | 0.0 MB |
| C47-wt/fp-walk-regress3.log | 2026-12-05 | 0.0 MB |
| C47-wt/fp-walk-regress4.log | 2026-12-05 | 0.0 MB |
| C47-wt/color-grade-setup.log | 2026-12-05 | 0.0 MB |
| C47-wt/color-grade-tests.log | 2026-12-06 | 0.0 MB |
| C47-wt/color-grade-tests2.log | 2026-12-06 | 0.0 MB |
| C47-wt/color-grade-build.log | 2026-12-06 | 0.0 MB |
| C47-wt/fp-look-setup.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run1.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run2.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run3.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run4.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run5.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-testdebt/wheel.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-testdebt/door_guard.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-testdebt/hitman_oneliners.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run6.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run7.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-ragdoll-qa/ragdoll_ctrl.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-testdebt/uzi_main_run.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run8.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-uzi/uzi_run9.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-testdebt/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-testdebt/ragdoll_on_testdebt.log | 2026-12-06 | 0.0 MB |
| C47-wt/a2-bisect/probe.log | 2026-12-06 | 0.0 MB |
| C47-wt/menu-hang-setup.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz2.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz3.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz4.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz5.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz6.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz7.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz8.log | 2026-12-06 | 0.0 MB |
| C47-wt/uz9.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzA1.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzA2.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzB.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzC.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzD.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzE.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzF.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzG1.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzG2.log | 2026-12-06 | 0.0 MB |
| C47-wt/uzH.log | 2026-12-06 | 0.0 MB |
| C47-wt/fp-re-setup.log | 2026-12-06 | 0.0 MB |
| C47-wt/disarm/tools/test-results/build_disarm.log | 2026-12-06 | 0.0 MB |
| C47-wt/disarm/tools/test-results/td_stack.log | 2026-12-06 | 0.0 MB |
| C47-wt/disarm/tools/test-results/td_stack2.log | 2026-12-06 | 0.0 MB |
| C47-wt/disarm/tools/test-results/td_stack3.log | 2026-12-06 | 0.0 MB |
| C47-wt/disarm/tools/test-results/td_stack4.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-setup.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run1.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run2.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run3.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run4.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run5.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run6.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run7.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-stock.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run8.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run9-1.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run9-2.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits1.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits2.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits3.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits4.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-run10.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits5.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits6.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits7.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-knives.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits8.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits9.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits10.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits11.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits12.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits13.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits14.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits15.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits16.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits17.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits18.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits-stock.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-any-reg.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-any-reg2.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits-alert.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-knives-check.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-noise1.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-noise2.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-noise3.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-reg-test_throw_noise.py-stock.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-reg-test_coin.py.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-reg-test_throw_any.py.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-reg-test_throw_hits.py.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-hits-log.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-nofb.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-cl.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-cl2.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-cl3.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-post.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-post-ctl.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-throw-chest-reg.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-arc1.log | 2026-12-06 | 0.0 MB |
| C47-wt/bm-arc2.log | 2026-12-06 | 0.0 MB |
| C47-wt/tex-upscale/build/Hitman Codename 47 TEST/scripts/c47gfx_textures.log | 2026-12-07 | 0.0 MB |
| C47-wt/gun-storage-setup.log | 2026-12-07 | 0.0 MB |
| C47-wt/gun-storage-test1.log | 2026-12-07 | 0.0 MB |
| C47-wt/gun-storage-test2.log | 2026-12-07 | 0.0 MB |
| C47-wt/gun-storage-base.log | 2026-12-07 | 0.0 MB |
| C47-wt/bp.log | 2026-12-07 | 0.0 MB |
| C47-wt/t3.log | 2026-12-07 | 0.0 MB |
| C47-wt/t4.log | 2026-12-07 | 0.0 MB |
| C47-wt/t5.log | 2026-12-07 | 0.0 MB |
| C47-wt/t6.log | 2026-12-07 | 0.0 MB |
| C47-wt/fp-slide-setup.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/setup.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/build_mod.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/secure_c14_run1.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/secure_c14_run2.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/secure_c14_run3.log | 2026-12-07 | 0.0 MB |
| C47-wt/fp-slide-build.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/secure_c14_run4.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/secure_c14_run5.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/secure_c14_run6.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/throw_any_default.log | 2026-12-07 | 0.0 MB |
| C47-wt/a2-secure/secure_c14_run7.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-setup.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-waiter1.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-waiter2.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-build.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-keys.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-overlap.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-many1.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-many2.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-many3.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-many4.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-many5.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-runall.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-plug.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-ckpt.log | 2026-12-07 | 0.0 MB |
| C47-wt/pt018-ptdbg.log | 2026-12-07 | 0.0 MB |
| C47-wt/saves-dead-setup.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-run1.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-run2.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-run3.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-stock.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-run4.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-run5.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-before.log | 2026-12-08 | 0.0 MB |
| C47-wt/saves-dead-run6.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-run1.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-probe.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-run2.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-lay3000.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-lay3000b.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-lift40.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-still.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-still2.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-net.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-net2.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-final.log | 2026-12-08 | 0.0 MB |
| C47-wt/dead-final.log | 2026-12-08 | 0.0 MB |
| C47-wt/dead-shift.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-shift.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-shift2.log | 2026-12-08 | 0.0 MB |
| C47-wt/drag-shift3.log | 2026-12-08 | 0.0 MB |
| C47-wt/_fontscratch/setup.log | 2026-12-08 | 0.0 MB |
| C47-wt/_fontscratch/build.log | 2026-12-08 | 0.0 MB |
| C47-wt/kf020-build.log | 2026-12-08 | 0.0 MB |
| C47-wt/build020.log | 2026-12-08 | 0.0 MB |
| C47-wt/kf020-setup.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-test_saves_items.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-items2.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-drag2.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-uzis2.log | 2026-12-08 | 0.0 MB |
| C47-wt/kf020-run1.log | 2026-12-08 | 0.0 MB |
| C47-wt/build020b.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-uzis3.log | 2026-12-08 | 0.0 MB |
| C47-wt/kf020-run2.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-uzis-lay0.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020-uzis4.log | 2026-12-08 | 0.0 MB |
| C47-wt/kf020-run3.log | 2026-12-08 | 0.0 MB |
| C47-wt/build020c.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020c-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/_fontscratch/lap.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020c-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020c-test_saves_dead.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020c-test_saves_items.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020d-uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/_fontscratch/build2.log | 2026-12-08 | 0.0 MB |
| C47-wt/build020d.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020b-uzis1.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020b-uzis2.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020b-uzis3.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020b-drag1.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020b-drag2.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020e-uzis1.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020e-uzis2.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020e-uzis3.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020e-drag1.log | 2026-12-08 | 0.0 MB |
| C47-wt/f020e-drag2.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_bodies.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_ragdoll.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_doors.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_members.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/near.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_poison_dinner.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/near2.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_alert.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/faces.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_syringe_sleep_saves.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/flags.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_c1_4.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/nearfaces.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_c1_4_flags.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/faces2.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_scene.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/faces3.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_many_items.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/build1.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_respawn.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/world1.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_giveall_uzi.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_item_menu.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/base-test_saves_no_dialog_save.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/build2.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/world2.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/ragdoll2.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/build3.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/on-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/on-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/on-test_saves_dead.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/on-test_saves_ragdoll.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/on-test_saves_bodies.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/build4.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/p-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/p-test_saves_dead.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/p-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/p2-drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/build5.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/build6.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/q-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/q-test_saves_dead.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/q-test_saves_ragdoll.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/q-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x1-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x1-test_saves_dead.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x1-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x1-test_saves_ragdoll.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x2-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x2-test_saves_dead.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x2-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x2-test_saves_ragdoll.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x3-test_saves_drag.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x3-test_saves_dead.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x3-test_saves_uzis.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/x3-test_saves_ragdoll.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/b2-test_saves_respawn.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/b2-test_saves.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/b2-test_saves_giveall_uzi.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/b2-test_saves_item_menu.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/b2-test_saves_no_dialog_save.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/b2-test_syringe_sleep_saves.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/old-build.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/sy-old.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/sy-crash.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/sy-crash2.log | 2026-12-08 | 0.0 MB |
| C47-wt/soak-setup.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/clothes_probe1.log | 2026-12-08 | 0.0 MB |
| C47-wt/soak-run1.log | 2026-12-08 | 0.0 MB |
| C47-wt/soak-run2.log | 2026-12-08 | 0.0 MB |
| C47-wt/soak-run3.log | 2026-12-08 | 0.0 MB |
| C47-wt/solid/sb1.log | 2026-12-08 | 0.0 MB |
| C47-wt/soak-light1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/sb2.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-build2.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-run4.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/sb3.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/sb_rep1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_fin1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/held1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/sb_rep2.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_fin2.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/held2.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/sb_rep3.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-seed1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_fin3.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/held3.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/sb_rep4.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_fin4.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_fin5.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/held4.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/sb_rep5.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_fin6.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_fin7.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_rr1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_rr2.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_rr3.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/fin_test_saves_special_bodies.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_rr4.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/fin_test_saves_held.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_rr5.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/fin_test_saves_dead.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/fin_test_saves_drag.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/fin_test_saves_ammo.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/fin_test_saves_respawn.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/c51_final.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/heldr1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/heldr2.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/heldr3.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-seed1b.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-seed2.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-ab-off.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-s1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/heldA1.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/heldA2.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-s2.log | 2026-12-09 | 0.0 MB |
| C47-wt/solid/heldA3.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-build3.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-m1.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-m2.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-m3.log | 2026-12-09 | 0.0 MB |
| C47-wt/soak-repro1.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-setup2.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-rep1.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-rep2.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-rep3.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-probe-stock.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-probe-throw.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-probe-noanim.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-probe-tap.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-probe-sendon.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-held.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-fix1.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-final1.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-final2.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-kfl.log | 2026-12-09 | 0.0 MB |
| C47-wt/kf020-hits.log | 2026-12-09 | 0.0 MB |
| C47-wt/walk-020-setup.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/build_disarm.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_anim1.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_anim2.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_before.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire1.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire2.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire3.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire4.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire5.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire6.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire7.log | 2026-12-09 | 0.0 MB |
| C47-wt/guards-clean-up/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/all-on/build/ao_044/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/_ready_installs/f199236f84e0_25dc6d04a95f/test/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/_mp/c14/C47 SCEN-LEE/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/world-spot-2/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/wall-blood/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/trespass-load/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/test-throughput/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-tools/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-saves/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-rating/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-movement/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-m60/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-jungle/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-gfx/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-firemode2/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-firemode/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-crash-c22/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sw-audio/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/space-hitch/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/smith-ref/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/silos/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/sight-shoulders/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/shop-2x-line/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/shift-1225e/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/scen-1226/build/Hitman Codename 47 PT1226-SCEN/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/saves-menu/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/saves-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/saves-fail/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/saves-browser/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/save-key-words/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/rl-crash/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/retirement/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/respawn-item/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/remote-bomb/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/rating-on-laptop/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/rating-off/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q7-menu-pointer/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q64-untrack-c47load/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q62-c3-1-compile/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q60b-take-timing/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q60-take-menu/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q6-stock-switches/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q54c-test-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q54b-installer-keys/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q5-judging-checks/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q43-freelook-run/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q42-sneak-nan/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q3-quick-items/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q28-startup/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q13-keys-page/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/q12-pause-difficulty/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1227-step2/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1227-round2/playtests/001 2026-12-26 pt-1227-round2/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1227-round2/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1227-round2/build/Hitman Codename 47 R2-SCEN/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1227-round2/build/Hitman Codename 47 P045-SCEN/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1227-round2/build/Hitman Codename 47 P044-SCEN/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1226-final/playtests/001 2026-12-25 pt-1226-final/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1226-final/build/preset_stand/pt-1226-final/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1226/build/preset_game/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pt-1226/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/play-c13/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pause-stats/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/patrol-face/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/pad-status-page/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/owner-1225/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/next-047/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/next-046/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/more-slots/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/minigun-walk/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/minigun-contracts/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/menus-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/menu-route/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/menu-load-045/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/mansion-patrols/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/look-045/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/long-sleep/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/load-guard-2/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/lei-split/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/laptop-space/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/laptop-dates/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/knife-aim/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/keyhole/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/keybinds/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/jungle-truck/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/jump-key/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/jump-air/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/jade-fable/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/j5-harness/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/j15-drown/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/item-wheel/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/hud-tv/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/head-pitch/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/guards-045/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/guard-density/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/golden/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/gfx-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/garden-route/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/garden-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/gameover/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/fp-lookdown/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/footstep-turn/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/focus-crt/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/focus/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/fire-escape/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/figure-045/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/f9-early/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/esc-cut/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/elevator-drag/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/draw-save/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/detect-clear/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/death-045/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/crouch-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/contract-shuffle/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/contract-core/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/combat-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/coin-shop/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/camera-045/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/c5-swat/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/c14-all/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/body-stack/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/boat-free/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/blood-trail/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/armory-all/build/pt045/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/armory-all/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/all-on/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/all-on/build/ao_game/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/ai-fix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/ag-installer/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/action-menu-2/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/ab-p-wire/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/ab-p-enforcer/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/ab-l-wire/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/ab-l-enforcer/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-wrap/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-wine-saves/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-syringe/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-sound/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-slot2/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-slot/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-save-state/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-q44/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-q1/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-laptopkey/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-keysrow/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-installer/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-dsmute/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-bridge/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-bomb-save/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-agfix/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a3-044/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a2-smgkey/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/a2-bandana/build/Hitman Codename 47 TEST/DDrawCompat-hitman.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire8.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire9.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire10.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire11.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire12.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fire13.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final14.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final15.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final16.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final17.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final18.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final19.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final20.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final21.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final22.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final23.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final24.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final25.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final26.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final27.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final28.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final29.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_final30.log | 2026-12-09 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fix2_1.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_fix2_2.log | 2026-12-10 | 0.0 MB |
| C47-wt/elevator-drag-setup.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_build.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_ride_1.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_ride_2.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_ride_3.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_ride_4.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_nosave_1.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_nosave_2.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_nosave_stock.log | 2026-12-10 | 0.0 MB |
| C47-wt/elev_ride_stock.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_vis_1.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_vis_c14.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_vis_c14b.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_vis_c14c.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_1.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_2.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_3.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_4.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_5.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_6.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_7.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c12_8.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c14_final.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c14_own.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c14_own2.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c14_base.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_c14_negctl.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_fin_c14.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_fin_c12a.log | 2026-12-10 | 0.0 MB |
| C47-wt/disarm-021/tools/test-results/td_023_fin_c12b.log | 2026-12-10 | 0.0 MB |
| C47-wt/re-anim-blend_setup.log | 2026-12-11 | 0.0 MB |
| C47-wt/probe_out.log | 2026-12-11 | 0.0 MB |
| C47-wt/probe_out2.log | 2026-12-11 | 0.0 MB |
| C47-wt/settings-launcher-setup.log | 2026-12-12 | 0.0 MB |
| C47-wt/settings-launcher-build.log | 2026-12-12 | 0.0 MB |
| C47-wt/settings-launcher-pkg.log | 2026-12-12 | 0.0 MB |
| C47-wt/settings-launcher-inst.log | 2026-12-12 | 0.0 MB |
