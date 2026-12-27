# sw-jungle (Q32): jungle detection range + the guard behind the root (2026-12-22)

Owner, playtest 041 (C4_1, 12:19 / 12:23, F12 006-007): "Jungle detection ranges too long; a guard behind a tree root
does nothing at all."

## 1. The ranges: the mod's meter, at the engine's 30-50 m sight
- The playtest ran Suspicion=1 and `[Spotting] Enabled=1` (detection-warning.md). The meter fills along the 2..30 m
  curve wherever the engine reports that a guard sees 47. The engine's sight range comes from
  Guard.sdl `SetVisRange`: 30 m relaxed, 35 m alert in C4_1_ColumbianGuard, 50 m in Guard.sdl's alert. The trees and
  the fog don't count. The jungle suit is hostile in C4_1 (rr_jungle_hostile), and a gun out counts x1.5, so a
  soldier 25-30 m away filled the meter in 4-6 s.
- So the long ranges come from the mod's curve on top of stock sight, not from new C4_1 values. Stock (Suspicion off)
  attacks in the frame the engine sees 47, out to the same 30 m; the mod only added the fill time.
- Why 20 m: C4_1's ZENVIRONMENT fog zones have FarRange 80..1875 cm (bonus-jungle.md), so the player cannot see a
  guard beyond about 19 m in the jungle. A guard who spots 47 from farther is unfair. Other levels are unchanged
  (JungleLevels=C4_1).
- Fix (spotting.rs `sp_secs_here`, suspicion.rs `HOLD_FAR`):
  - In `JungleLevels` (default `C4_1`; level-code prefixes, so `C4_` would take all three C4 levels), the curve is
    squeezed into `JungleFarCm` (default 2000): its 30 m point lands at 20 m.
  - Beyond 20 m the record is held with no rise. The meter decays as usual, and nothing reaches the stock script.
  - A guard who already saw 47 (record sent) keeps him until he loses sight, so a firefight isn't cut at 20 m.
  - `[Spotting] Level=` names the level for a headless copy, because there no level scene is pushed.
  - `c47menu_spot` grew to 20 words: [16] jungle on, [17] sights held past the cap, [18] the level code.

| distance (standing, view centre, Normal) | before (30 m curve) | after (jungle curve) | stock engine |
|---|---|---|---|
| 5 m | 0.9 s | 1.35 s | at once |
| 10 m | 1.8 s | 2.65 s | at once |
| 12 m | 2.1 s | 3.16 s | at once |
| 19 m | 3.35 s | 5.6 s | at once |
| 20 m | 3.5 s | 6.0 s | at once |
| 25 m | 4.75 s | never | at once (up to 30 m relaxed / 35-50 m alert) |

Gun out: the rate is x1.5, so the times are /1.5. Still: x0.8, so the times are x1.25. Camo applies as before.
**For the owner:** `JungleFarCm` (2000) is the one number. 1500 would be close to the thickest fog; 2500 is gentler.

## 2. The root guard: stock Guard.sdl dead end at close range with no path
- The playtest log: Patrol_03_Solder_02 HuntTarget -> EvadeLeftRight -> **Dist3Meters from 14.4 to 25.3 s** (11 s),
  2.7-3.5 m from 47.
  - There was no LOST TARGET and no move: his position is identical in 006 and 007.
  - Every RR_StShots shot was 47's, and 47 killed him at 28.3.
- Headless at the snapshot spots (the probes `tools/test-results/sw_jungle_root_*.py`, 3 runs, 23 placements around
  the root, with and without the playtest's [Hunt] / [Npc]):
  - After AttackTarget, the root cuts his sight: LOST TARGET -> HuntTarget -> SlowApproachAiming.
  - He moves 0-1 cm, does 0 damage, and stands down at about 12 s, with 47 2.7 m away.
- The cause, in stock Guard.sdl:
  - HuntTarget's first line: still aiming and 47 within 4 m -> SlowApproachAiming. This runs before rr_hunt_ai's code,
    so its direct legs never run.
  - SlowApproachAiming walks to the last seen spot. In C4_1 the pathfinder has no path off the trails ("Unresolvable
    path for Patrol_03_Solder_02" every frame), so the walk returns at once.
  - Then Stand_Tense, sleep(10), StandDown.
- The exact playtest variant (he kept sight, sat in Dist3Meters 11 s) did not reproduce headless. Its likely cause is
  also stock: Dist3Meters runs once.
  - PrepareStdGuardAttack needs CheckFireTarget, the weapon's line, which the root blocks. It tries TryWalkLeftOrRight
    5 x 1.5 s, but CheckPlayAnim("Walk_Left/Right") refuses next to the root.
  - Then the state body ends and nothing re-enters it while the engine still sees 47. Only 47's shot (Msg ->
    EvadeLeftRight) woke him.
  - **Not fixed, not proven.**
- Fix (`tools/rr_close_hunt.py`, C4_1's Guard.sdl, after rr_hunt_ai; build_mod wiring under hunt_ai):
  - In SlowApproachAiming, when the walk ends more than 1.5 m short of the spot, he closes in on a direct run.
  - The run is the hunt AI's `RRHuntGo` in direct mode: the pathfinder off, side steps round the obstacle.
  - Then he aims at the spot again and goes on as stock. Log: `RRCLOSE direct`.

## 3. Tests
- `tools/tests/test_jungle_spot_range.py` (d1200 d1900 d2500; `--stock` = JungleFarCm 0; `--engine` = Spotting off).
- `tools/tests/test_jungle_root_guard.py` (the snapshot spot +90 / +120 degrees; `--stock` = rr_close_hunt taken out).
- Results (2026-12-22):
  - `mutate.py jungle_spot_range`: **proven**. The baseline PASSes d1200 / d1900 / d2500. STOCK (JungleFarCm 0) is red:
    d2500 spotted, d1200 fill 2.13 s vs 3.16 s.
    - Single runs: d2500, Patrol_02_Officer saw 47 for 568 frames and the meter never rose. Before: fill 4.6 s, attack
      7.5 s after placing.
    - d1200: fill 3.13 s at 10.7 m (jungle curve 2.83 s).
  - `mutate.py jungle_root_guard`: STOCK is red. At the snapshot spot he loses sight and does nothing for 12 s.
    - The baseline then failed on my own first check ("2 of 3 spots": in one game the guard is walking back to his
      post and doesn't re-attack for more spots), so that check was dropped in 3901a676.
    - The corrected test PASSes (separate run): lost sight -> SlowApproachAiming -> RRCLOSE direct -> moved 338 cm round
      the root -> AttackTarget again at 4.9 s, 47 hurt 138.
  - `lint_plugins.py`: clean.
  - Regression (`run_all.py detection_warning foliage_camo suspicion_gates test_suspicion.py jungle_suit_hostile`; it
    matched 9 tests, all the test_suspicion* among them): **9 of 9 PASS** in 2648 s (5 on the laptop, 4 on this PC).

## Done
- ec73ce45: the jungle sight cap.
- 350ca24e: rr_close_hunt + test_jungle_root_guard + these notes; 3901a676 test check fix.

## Open
- The Dist3Meters "keeps sight but has no firing line" hang (section 2) did not reproduce headless, so it is unfixed.
- Real-game level detection is not tested in the real game.
  - `level_from_scene()` is the same call hunt.rs uses for its C4_1 flank cells. In playtest 041 they worked ("RRHUNT
    pack 1..3") with no [Hunt] Level key, so the scene gives "C4_1" in a played mission.
  - Headless doesn't push the scene, so the tests set `[Spotting] Level=C4_1`.
