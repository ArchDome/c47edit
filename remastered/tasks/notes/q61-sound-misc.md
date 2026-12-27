# Q61 / Q62 follow-up / Q63 (swarm helper, 2026-12-24)

- Q61 test_sound_channels: already fixed before tonight (20ff850e / sw-audio 39516901, 12-23): the test looked for the
  fixed volumes 80/80/90, the test install had MusicVol 90. It now reads them from Hitman.cfg. The engine does take
  16. PASS tonight, unchanged. QUEUE.md still shows Q61 open: tick it.
- Q62 follow-up test_cut_chats: rewritten. Scripts untouched: 47 at his start (39.7 m) -> silence; teleported to
  1.5 m from the barman -> 1B then 2H, once. --stock and --old-call (Q62's nested native call back) must fail.
- Q63 test_m60_model: the golden already exists in the MAIN checkout (blessed 2026-12-23 10:48 by sw-m60, head
  e21467d9, git-ignored). Nothing blessed tonight. A worktree has no goldens of its own: run with
  C47_GOLDENS=J:/GameDev/C47/tools/test-results/goldens/PC47. Picture: the 35 shop pieces as one gun, both rows
  identical, no gaps; in hand in third person. The bipod is deployed (as the shop shows it) - owner may want to judge.
- Worktrees under .claude/worktrees need PYTHONPATH="J:/GameDev/mind palace/tools" for tests that import build_mod
  (worktree_setup.py sets it only for its own build).
