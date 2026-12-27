# Minigun walk (owner 12-23, before 042) - branch minigun-walk

Owner: "It appears we've broken the minigun walk cycle with our new walking animations. It's important when we're
carrying the minigun that we have to move slowly, although it would be nice to have a walking diagonal minigun
animation as well. Contract says this."

## What stock C47 does (measured, tools/tests/test_minigun_walk.py --stock, C2_2 quay spot, 2026-12-23)
- There is NO minigun walk clip for 47. Pack.ANM's Walk_Minigun / iWalk_Minigun / Walk_Minigun_*Turn* are the
  clones' (Hitman_Clone_Minigun); 47's set-up (0x0fdddc60) has only the stock walk slots.
- With RifleMiniGun in hand the engine plays his normal walk slots at ~0.7: Walk_Forward 108.2 cm/s (unarmed 154.6),
  toe-height steps 2.7 / s (unarmed 4.0, the same 0.67 ratio: the legs slow down with him), Run_Backward back-pedal
  122.8, Walk_Left 83.2, Walk_Right 75.7. Diagonals play Walk_Forward sliding sideways at 108. The run key does not run
  (Shift + W = the slow walk; Shift + S = the back-pedal).
- The engine's heavy check: HitmanDlc 0x0fda27c0 takes the right-hand item (hero vfunc 0x78c), its weapon group (item
  vfunc 0x464 = 0xfdac8d0) and compares group+0x34 with "RifleMiniGun" (the minigun aim pose). Only the minigun: the
  M60 is a normal rifle in stock.

## Cause
c47turn walk_clips ([Move] WalkDirections=1, from 020) puts the 8-direction walk in 47's walk slots by direction for
any weapon: S = RR_Walk_Backward, D = RR_Walk_Right_Shift with StrafeRightPace=105 (91 cm/s against stock 76),
W+A / W+D / S+A / S+D = RR_Walk_Fwd45_* / Back45_*. The engine's 0.7 still applied (forward 108 as stock), but the
back walk, strafe right and diagonals were the normal-walk clips, and strafe right was 20 % faster: the heavy walk
looked like the normal one.

## Fix (c47turn lib.rs heavy_in_hand + walk_clips; ini [Move])
- HeavyWalk=1: while the minigun is in hand the W / A / D / S slots keep C47's own clips with their stock slot data
  (swap_slot skips StrafeRightPace while HEAVY_NOW) = the original heavy walk. 0 = the 041 behaviour (MUTATE).
- HeavyDiagonal=1: the diagonals keep the RR diagonal walks (hips into the step) at the engine's heavy pace = the
  "diagonal minigun walk"; 0 = stock (Walk_Forward sliding sideways).
- Contracts (C00-1 / C02-1 / C01-1): Walk_Forward_Minigun, Walk_Backwards_Minigun (C01-1: Walk_Back_Minigun),
  Walk_Left_Minigun, Walk_Right_Minigun, UB_Hold / Aim / Reload_Minigun - no diagonal minigun clip anywhere. A port of
  those four would be the next step if the owner wants Contracts' heavy look (not done: brief said build from C47's
  own clips).
- Test export c47turn_heavy [steps with the minigun seen, in hand now].

## Test
tools/tests/test_minigun_walk.py (C2_2 ported, 47 put on an open bit of quay: the start pier walks into the water).
Straight phases must play the stock clip >= 80 % at <= stock speed + 5 %, diagonals RR diagonal at <= stock + 5 %,
c47turn saw the minigun, unarmed W >= 140. MUTATE HeavyWalk=0.
Gotcha: in C2_2 hero+0x4c holds a level object (+0x70 = 0), so test_quick_items.in_hand reads '-' with the minigun
in hand; the test takes it out with hero vfunc 0x5c8(item ref) and trusts c47turn_heavy / the clips.

## Results (2026-12-23, branch minigun-walk 3da390c6)
- mutate.py minigun_walk: baseline PASS 298 s; [Move] HeavyWalk=0 red (verdict) 246 s - proven.
- Gate run (minigun in hand), clip / cm/s / planted-toe slide median-95 % cm a frame:
  W Walk_Forward 108.2 (0.00/0.16), A Walk_Left 83.2, D Walk_Right 75.8, S Run_Backward 122.8 - all = stock;
  WA / WD RR_Walk_Fwd45_* 108.2, SA / SD RR_Walk_Back45_* 124.1; Shift + W / S / A / W+A still walks (108 / 123);
  c47turn_heavy saw the minigun; unarmed W Walk_Forward 154.6 and the walk-right slot back on RR_Walk_Right_Shift.
- Before (main 7fbdda45): S RR_Walk_Backward 124, D RR_Walk_Right_Shift 91 (StrafeRightPace), diagonals RR.
- Review fixes (3da390c6): group read via item+0xb9 ref + ZITEMGROUPWEAPON vtable check (no item vfunc call), a stock
  side slot paced in place is restored while heavy, export comment.

## Next: HeavyWalk=2 (branch minigun-contracts 25f775e8, off by default, NOT game-tested yet)
anm_crouch_port ports Contracts' Walk_Forward / Backwards / Left / Right_Minigun as RR_Walk_*_Minigun; HeavyWalk=2
puts them in the straight slots while the minigun is in hand (diagonals as HeavyDiagonal). Contracts' minigun clips
are slower on their own (forward 117 cm / 33 frames) and the engine's ~0.7 applies on top: measure with
test_minigun_walk --contracts, expect ~75 cm/s forward; a pace key may be needed for the owner to compare.
