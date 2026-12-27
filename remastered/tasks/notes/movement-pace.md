# Movement pace fix (step 1 of the movement plan, 2026-12-20)

Brief: every movement state within +-10 % of Contracts' in-game speed (walk-compare.md section 6), using C47's own
clips where the owner picked them. Measured with `tools/movement_card.py skeleton` (capture_bvh + walk_gifs, 30 fps
lockstep, crouch-ported C1_4), Contracts' numbers from the card's contracts.json.

## How (runtime, not a resample at port time)
- `+0x1c` of a move slot (double, root motion per clip frame; c47turn swap_slot RUN_RATE_FIX sets it to the clip's
  length / frames) sets 47's ground speed AND the leg rate: scaling it by p scales both (cycle 0.79 -> 0.99 s for the
  sneak at 81 %, speed 167 -> 133; feet stay on the ground). That is the same lever SideStepSpeed / CrouchSpeed already
  used, so a per-slot percent is enough: no level rebuild, no new frames, and switchable per difficulty later (ini).
  A resample at port time (31/25 more frames) would give the same result and need a new level each time.
- New c47turn [Move] keys: `StrafeLeftClip` / `StrafeRightClip`, `Sneak{Fwd,Back,Left,Right,FwdLeft,FwdRight,BackLeft,
  BackRight}Clip` (0 = C47 stock, 1 = Contracts, 2 = mirror where one exists); `SneakPace` (Contracts' sneak clips only),
  `StrafeLeftPace` / `StrafeRightPace` (whatever clip is in the walk side slot, stock included: the stock clip is paced
  once in place, it never leaves the slot). Old StrafeRight / SneakFwdRight count only when the new key is missing.
- Crouch: `CrouchSpeed=85` + `CrouchSteps=1` (step lengths scaled to the crouch clip: legs cycle 1.3-1.8 s, Contracts'
  1.7-2.0; before 1.7-2.8 s with the body 20-50 % fast).
- Professional = slow stock sneak later: `ContractsSneak=0` (or the Sneak*Clip keys = 0) already does it.

## Shipped values and result (cm/s, Contracts in game -> mod before -> after)
walk 155 -> 155 -> 155; back 169 -> 178 -> 178 (+5 %); W+A / W+D 155 -> 155 / 155 -> 155 / 155 (unchanged).
strafe A 129 -> 155 -> 135 (+5 %, C47 Walk_Left, pace 100); D 129 -> 155 -> 127 (-1 %, C47 Walk_Right, pace 113).
sneak W 132 -> 167 -> 133; S 68 -> 81 -> 66; W+A 132 -> 170 -> 136; W+D 110 -> 167 -> 115 (Contracts' own W+D now).
sneak A / D 87 -> 100 / 107 -> 50 / 52 (C47's stock sneak strafes, owner's choice; slower by design).
crouch W 37 -> 44 -> 37; S 33 -> 35 -> 33; A 37 -> 45 -> 39; D 35 -> 42 -> 33; W+A 36 -> 47 -> 37; W+D 37 -> 55 -> 37.
run untouched (578 vs 535, +8 %).
Pops: strafe D 26.5 -> 14.9 cm (stock Walk_Right, pose 11.7 -> 4.3 cm); sneak W+D 42 -> 7.4 cm (pose 9.7 -> 6.1).

## Found on the way
- StrafeLeftPace=96 measured 111 cm/s (not ~130) while 100 = 135 and 104 = 133: the stock left side step's speed is
  not linear in +0x1c below 100 (or that run was off). Left at 100 (+5 %, inside the bar).
- Crouch pose error stays 10-20 cm and the kneeling leg still pops 15-26 cm: that is step 2 (kneel / foot IK), not pace.

## Tests (shipped ini, commit 31d0507)
- test_strafe_pose --sneak: FAIL only on sneak_dr (6.1 cm pose vs max 5; was 9.7 with the mirror). strafe_l Walk_Left
  4.1 / 13.1 ok, strafe_r Walk_Right 4.5 / 14.4 ok. Limits unchanged; the cases now name the clips shipped.
- test_crouch_pose: FAIL (pose 10.7-19.7 cm vs max 8 = the kneel, step 2; hips all ok; sync ok except crouch_dl 0.73).
- test_walk_feet --ported --crouch --sneak: FAIL: strafe_r SLIDE 95 % 0.95 cm a frame (max 0.6): the stock Walk_Right
  at StrafeRightPace=113 slides (the legs do not fully follow +0x1c on the unrecalculated stock slot); crouch_w / wa /
  wd / s SLIDE 0.77-1.50 (CrouchSteps=1: its known trade-off, fewer pops for more slide). Others ok (sneak_wd 0.16).
- Not run (stopped when the coordinator asked for the report): test_contracts_walk, test_crouch_turn,
  test_walk_directions; the `mod` filming step of the card.
Open: strafe right slide (try StrafeRightPace=100 = 114 cm/s, -11 %, or SlotRecalc on the stock slot); crouch slide
vs pace (CrouchSteps=0 keeps slide lower but legs 1.5x slow).

## Follow-up (coordinator 2026-12-20)
- Strafe D slide vs pace (test_walk_feet --ported --only strafe_r, 95 % planted-toe slide, limit 0.6 cm a frame):
  StrafeRightPace=113 0.95, 106 0.96, 100 0.91 - and **C47 with no plugins (--stock) 0.91**: the slide is C47's own
  Walk_Right clip, not the pace (no pace passes). Shipped 113 (127 cm/s); the slide is no worse than stock C47's. 100
  would cost 13 cm/s for nothing. strafe_r in test_walk_feet stays a known FAIL until the clip itself is fixed / swapped.
- Crouch: CrouchSteps=1 stays (leg cadence right: cycle 1.3-1.8 s vs Contracts' 1.7-2.0). The planted-toe slide it
  brings (test_walk_feet crouch_w / wa / wd / s 0.77-1.50 cm a frame) is a known FAIL until the step-2 kneel / foot IK work.
- Tests on the shipped ini: test_contracts_walk PASS, test_crouch_turn PASS, test_walk_directions --walkdirs --crouch
  --hcsneak ran (probe: W 155, A 118, D 128, S 177 cm/s).
- Card `mod` step (filmed, 30 fps, speed from the world position; cm/s mod / Contracts): walk 159/155, back 181/169,
  A 121/129, D 129/129, W+A 149/155, W+D 155/155, run 578/535, sneak W 138/132, S 64/68, A 57/87, D 57/87 (C47 clips),
  W+A 141/132, W+D 111/110, crouch W 38/37, S 36/33, A 36/37, D 36/35, W+A 37/36, W+D 38/37.

## Steps 2 and 4 (2026-12-21 evening, helper)

### Step 2 - crouch kneel
Already fixed this morning by d6ee2ee ([Move] CrouchLegs=1, CrouchLegPhase=1: leg IK off while crouch-walking, clip phase
from the ground covered; tasks/notes/crouch-kneel.md). Added the plan's second bar and a mutate proof:
- test_crouch_pose now also judges the worst one-frame ankle step (MAX_STEP 16 cm) and has MUTATE CrouchLegs=0.
- Shipped ini: pose 0.4-1.9 cm (max 8), worst ankle step 4.9-9.0 cm, hips / sync ok: PASS.
- mutate.py crouch_pose --only 1 (CrouchLegs=0): red (verdict): pose 10.7-19.6 cm, ankle step up to 26.0 cm.
- test_walk_feet --ported --crouch, 95 % planted-toe slide (max 0.6): crouch_w 0.11, wa 0.11, wd 0.13, s 0.17, a 0.12,
  d 0.56 (before the kneel fix 0.77-1.50): PASS. strafe_r 0.37 (step 3 settled it). test_crouch_turn PASS.

### Step 4 - sneak strides / sneak-left pop (re-measured, then fixed)
Re-measure (scratch capture of every sneak direction vs the clip in its slot, shipped ini, before this change):
| dir | clip | pose cm | worst ankle step cm | legs x speed |
|---|---|---|---|---|
| W | RR_Sneak_Forward | 7.5 | 8.8 | 0.96 |
| S | RR_Sneak_Backward | 2.2 | 14.4 | 0.99 |
| A | Sneak_Left (C47 stock) | 2.5 | 13.1 | 1.04 |
| D | Sneak_Right (C47 stock) | 4.6 | 13.2 | 0.92 |
| W+A | RR_Sneak_Fwd45_Left | 6.3 | 9.9 | 0.89 |
| W+D | RR_Sneak_Fwd45_Right | 6.1 | 7.4 | 1.08 |
- The sneak-left pop (32 cm) is gone: SneakLeftClip=0 (C47's stock strafe, owner's choice) plays now; 13.1 cm.
- Per joint (W, W+A, W+D): hands within 1-2 cm, feet / toes 7-13 cm off: lifted 2-5 cm and pulled 4-10 cm back = the
  "strides 10-20 % short". Same cause as the crouch: the engine's leg IK (hero vfuncs 0x734 / 0x738) on the Contracts clips.
Fix: c47turn crouch_legs.rs, new [Move] SneakLegs (missing / default 1): while a Contracts sneak clip (RR_Sneak_*) plays
in a moving sneak slot (not crouching), the IK-on calls become IK-off and the phase follows the ground covered, as for
the crouch. C47's stock sneak strafes (A / D) keep the IK.
After (same capture): W 0.9, S 0.6, W+A 0.9, W+D 0.7 cm pose; ankle steps 7.4-14.6; legs x speed 0.92-0.98. A / D unchanged.
Trade-off (as the crouch): sneaking with a Contracts clip, the feet no longer step up / down kerbs or stairs by IK.

Tests:
- test_strafe_pose: the Contracts sneak cases (W, S, W+A, W+D) are always run now (was --sneak, W+D only), MUTATE
  SneakLegs=0. Shipped: PASS. mutate.py strafe_pose: baseline PASS, SneakLegs=0 red (verdict): W 7.5, W+A 6.3, W+D 6.1.
- test_walk_feet --sneak: found that in the full run every sneak_* phase WALKED (Space toggle missed after the walk phases;
  body 0.94 cm a frame = walk speed, identical numbers with SneakLegs 0 / 1). The test now checks the sneak bit
  (hero+0x3034 & 0x40000) and retries (home() between), and FAILS if it cannot sneak. Added sneak_w / sneak_s; sneak_wa is
  judged now. 95 % slide, SneakLegs 0 -> 1 (--only, really sneaking): W+A 0.63 -> 0.40, W+D 0.29 -> 0.20, W 0.40 -> 0.28,
  S 0.24-0.46 -> 0.08; full --sneak run (shipped): wa 0.29, wd 0.20, w 0.27, s 0.08: PASS.
