# Q6: stale `--stock` switches (c47-work-shift, 12-22 18:48)

Newest first.

## What changed
- test_sa_circle, test_profiles, test_respawns: the `--stock` runs copied `J:\GameDev\C47\mod\assets\plugins\c47menu.asi`
  (main's plugin). Main has had each fix for weeks, so those runs passed and proved nothing (audit batch 9, item 36).
  Removed (flag, STOCK_SRC / STOCK_ASI, docstring lines).
- test_rating_stats: the docstring promised a `--stock` the code never had. Now it names its sabotage ([Menu] Rating=0).
- test_respawns' MUTATE was [Menu] LaptopKeys=0, which only took rp_init out with the whole laptop block (red at
  "hook in", a set-up failure). New switch c47menu [Menu] EngineRespawnOff (default 1; respawn.rs RP_ZERO_ON, read in
  lib.rs next to rp_init): 0 keeps the hooks in and skips the total = left = 0 write, so the engine's respawn is back.
  MUTATE is now that switch alone. Not written by build_mod (default in code; only tests set it).
- test_sa_circle keeps [Menu] RatingCircle=0 (red at step 1). Its step 2 (the circle not auto-hidden with an old
  HUDMode=1) has no sabotage: the auto-hide code is gone, there is nothing to switch back on.
- test_profiles keeps [Profiles] Enabled=0; test_rating_stats keeps [Menu] Rating=0.

## Proof
See tasks/QUEUE.md Q6 and tasks/PROGRESS.md (mutate.py result per test).

## Proof (12-22 18:51-20:17, mutate.py, worktree plugins)
- respawns: baseline PASS; EngineRespawnOff=0 red (verdict): no continue text, Space does not respawn, mission failed held.
  First try had red at "LevelControl seen" too: the switch also stopped RP_LC (c47menu_lc), so rp_zero now records
  the LevelControl before the switch check and skips only the writes.
- sa_circle: baseline PASS; RatingCircle=0 red (verdict) at steps 2, 3a, 3b.
- profiles: baseline PASS; Enabled=0 first went red by a crash (times.ini written into the never-made profile folder);
  the test now makes the folder before seeding it, so the run reaches its verdict: red at record + gold, progress.ini,
  times.ini + trophies.ini.
- rating_stats: baseline PASS (an earlier baseline timed out waiting for the slot gate behind another session's game);
  Rating=0 red (verdict): kill, alarm / witness, SA lost.
