# C2_2 pier: walking on water + the second ladder (playtest 030 snapshots 014, 015)

The F12 snapshots / pos log name the level "C2_1", but the scene is C2_2 (log: "Push Scene C2_2", hero start (-8368, 459, -4574)
= the C2-2_Pier_01 platform). So the ladder and the water are C2_2's. (The label comes from the F12 level name: separate bug, not looked at.)

## 014 walks on water
- Cause: C2_2's water sheets (WaterTop/WaterBottom, 14 each) are Background 1 = solid; switch `water_splash` (open_floor) was default off.
- Repro (tools/scratch/water014_probe.py, C47_TAG=C2_2, hold-place at (-7946, 440, 4580) every 0.2 s): 47 stands at y 376 (lower sheet), walks
  8 s across the water, health 150. With the sheets opened: he falls to y -1916 and drowns (c47menu drown count +1).
- Fix: `water_splash = yes` is now the default. Trade-off: items and bodies sink in C2_2 too (no splash effect, as in C2_1).
- Test: tools/tests/test_c2_2_water_walk.py (--stock FAIL, fixed PASS).
- Not a missed quay box: collision streaming was not the problem; the owner's earlier teleports into C2_1 coordinates were in the wrong level.

## 015 ladder
- Ladder6_01 (PierPlatform6_01, z +4755) vs Ladder6_00 (z -4845): objects identical (same DBL). Only difference: the clean level has a
  ZSHAPE T1Guide_Stairs_01 (ZSHAPE_T1GuideControler, no mesh, 90 units in front of ladder 00) and none for ladder 01. The owner climbed 00
  (pos log 20:08:37, y 459 -> 768 at x -8504, z -4799) and stood in front of 01 (snapshot 015).
- Fix: tools/rr_pier_ladder.py (switch `pier_ladder`, default yes) clones the guide as T1Guide_Stairs_02 at +9600 in z.
- Test: tools/tests/test_pier_ladder.py (static; --stock FAIL, fixed PASS).
- NOT verified in game: headless 47 does not start climbing even at the working ladder 00 (walk / action key at x -8504, 4 s), so no climb
  could be shown on either ladder. Owner: check the second ladder in the next playtest.
