# C4_1 guards: the partner who waits for a dead man, the guard who only dodges (2026-12-24)

Jobs 3 and 4 of `ready-jobs-1224.md`, both from playtest 038. Level patches, C4_1 only, each with its own switch.

## 1. "I just shot their friends and they're looking at nothing right now" (18:08)
**Cause (seen in the game, today's level):** `C4_1_ColumbianPairedGuard.sdl`. `Listen` and `WaitingToTalk` loop for ever, facing
the partner; only a message from the partner ends them, and the `PartnerDeath` handler only cleared `rPartner`.
Probe: one of a pair killed by a real bullet hit, 47 far away, 45 s watched. The survivor was in Listen or WaitingToTalk in 4
cases and stayed there in all 4; one who was talking finished and went back to guarding; one who was guarding kept guarding.
None of the 6 moved or looked at the body.

**Fix:** `tools/rr_pair_death.py`, switch `pair_death`. The survivor, if not alarmed, waits 0.5-1 s and goes to the stock
`Alert.ApproachDeadBody` on his partner. The wait lets the stock reaction to a death scream win.

**Test:** `tools/tests/test_pair_death.py` (`--stock` = patch taken out, expected FAIL).

## 2. "when i'm right up next to them they don't even try and fight me ... he just tries to path around me" (18:13)
Two causes; the 038 log cannot say how much each one did:
- **Attack on object 0.** The 038 log has 7448 "unable to locate object 0" lines in C4_1, and `RRCOOL` (our own body-blame
  cooldown clearing the target) just before and during these fights. Fixed on 12-19 by ab485282, after that playtest. The logs of 040-042
  have none, but they hold little C4 play. Not measured again here.
- **The dodge.** The job list's guess was half right. A pointer that RESTS on a guard sends one message and he shoots normally
  (first shot after about 1 s). A pointer that slides on and off him sends a new message each time, and stock answers each one
  with `EvadeLeftRight` and then starts the attack over.

Close-range probe: 47 in god mode kept about 2.5 m in front of one guard, 15 s from the moment he attacks. Old = the level before
this patch, new = with it (Delegation_Soldier_04; one row per run), stock = the unmodified game with 47 counted as armed
(Patrol_02_Soldier_02; the other stock guards stopped attacking or died before the sweeps):

| level | pointer | first shot | shots | dodges | time in them |
|---|---|---|---|---|---|
| stock | on him | 1.1 s | 30 | 2 | 2.6 s |
| stock | on and off every 1.2 s | 0.7 s | 15 | 9 | 10.1 s |
| stock | on and off every 0.5 s | 1.0 s | 10 | 8 | 11.4 s |
| old | on him | 1.1 s | 41 | 0 | 0 s |
| old | on and off every 1.2 s | 1.4 / 1.2 s | 19 / 20 | 6 / 6 | 10.2 s / - |
| old | on and off every 0.5 s | 13.7 s / never | 2 / 0 | 4 / 1 | 8.8 s / - |
| new | on him | 1.1 / 1.2 s | 21 / 20 | 0 | 0 s |
| new | every 1.2 s (4 runs) | 1.0 - 1.2 s | 20 - 27 | 0 | 0 s |
| new | every 0.5 s (2 runs) | 1.0 / 1.1 s | 21 / 19 | 0 | 0 s |

So the dodging is stock behaviour. The gain in shots is clear for the fast sweep only: at 1.2 s he fires about as often as before,
but stands and fights instead of spending two thirds of the time side-stepping. An undisturbed guard's count varies a lot
(20 to 41), so the test judges the longest pause between shots (new: 1.3 to 1.7 s), not the count.

**Fix:** `tools/rr_dodge.py`, switch `dodge_cooldown`: he answers the pointer with a dodge only from 6 m away and at most every
6-9 s. `Dist3Meters` keeps its own side steps.

**Test:** `tools/tests/test_dodge_cooldown.py`. 47 held about 8 m away, pointer sweeping, 30 s: 17 dodges in the unmodified game
(`--gog`), 20 in ours without the patch (`--stock`), 4 with it, never less than 7.5 s apart. 1 to 2 s between dodges is the
same flipping as in the 038 log.

## 3. The U'wa pairs (same fault as 1)
`C4_1_IndianPairedGuard.sdl`, four pairs: one eats, one guards; the eater walks over, talks about 10 s, they swap. The listener loops
until the talker's `StartEating`. Talker killed while talking: the listener 1 m away went on listening for the 25 s watched, in
the unmodified game and in ours. `rr_pair_death.py` now patches this script too (same switch): he goes to look at the body.
As with any body an U'wa finds, he holds it against 47 afterwards, even if 47 was not seen (stock, `OnEndExamineBody`).

## Test runs (12-24, on a full build_mod.py build)
| | patched | `--stock` | `--gog` (unmodified level) |
|---|---|---|---|
| test_pair_death (5 soldier pairs + 1 U'wa pair) | PASS | FAIL, all 6 | FAIL, all 6 |
| test_dodge_cooldown (2 close, 1 far) | PASS | FAIL, all 3 | FAIL, all 3 |

`--gog` makes every guard attack on sight and the three used ones unhurt; the chats come more often in every mode.
`compile_check.py C4_ColombianRainForest/C4_1.zip`: OK, 16 scripts.

## Not proven, and seen on the way
- Which guard the owner meant, and how much of it was the object-0 fault. Needs a playtest: walk up to an armed soldier in C4_1
  and sweep the pointer over him.
- Without the dodge patch, a guard whose pointer flickers every 0.5 s dropped the attack after about 4 s, walked on with his patrol
  and (unmodified game) ignored 47 from then on. Not seen with the patch; the cause was not looked for.
- Paired soldiers can both end in `WaitingToTalk`, each waiting for the other. Seen when the probe raised the chance of a chat;
  not looked for at the normal chance.
