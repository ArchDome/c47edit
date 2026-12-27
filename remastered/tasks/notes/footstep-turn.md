# Footsteps make a guard turn round, and 47 can circle behind him (owner, 2026-12-25)

## Built (branch footstep-turn, 2026-12-25), switch `footstep_turn`, off by default
Plugin only: plugins/c47menu/src/footstep_turn.rs; noise.rs reports the steps. No script was changed, so it works for every guard in
every level and does not touch C1_4_TriadLeaderGuard.sdl (branch mansion-patrols). The planned tools/rr_footstep_turn.py was not needed.

**How.** LookAt() turns only the head. LockFacing() turns the body, but only in steps of 45 deg and it follows a moving target.
Turning by script would break off a patrol's leg. The engine has its own "hold" byte on a character (+0x8fe): his walking and his
clips' own turning stop, his path and script stay. While he is held the plugin turns him at exactly TurnSpeedDps and plays the stock
Turn_45 / 90 / 135 clip at the matching speed for the feet. Then the hold is taken off and he walks on along the same leg.

**[Noise] keys** (c47menu.ini): FootstepTurn, TurnSpeedDps=0 (= worked out from 47's sneak, below), LookMs=2500, PauseMs=300, AgainMs=1000 (at most one new spot per that),
BehindCm=60 and BehindDeg=110 (rule 4), FootstepTurnAll=0 (1 = also in public places). How near 47 must be: FootWalk / FootRun.
Works with noise_stance off. "Hostile place" = the same question the suspicion meter asks (trespass, alert, hostile suit).

**How fast he turns** (TurnSpeedDps=0; footstep_turn.rs auto_dps). Players' 47s sneak at two speeds:
- ~133 cm/s: the Contracts sneak at SneakPace=81 (movement-pace.md, from the drawn body). The clip comes with `crouch_walk` (on by
  default, needs the player's Contracts); `contracts_walk` has nothing to do with it (it swaps walk, run and idles). **This is the owner's**: preset
  playtest023 does not name contracts_walk (so: off), but playtests 042 and 043 have RR_Sneak_Forward in C1_4 and ship c47turn's
  ContractsSneak=1. The 165 cm/s used here before (crouch-fix.md) is too high: it took hero_pos, which jumps ~60 cm ahead of
  the body when he starts, over 2 s: (2 x 133 + 65) / 2 = 165.
- ~70 cm/s: C47's own sneak (no Contracts, or ContractsSneak=0).
The plugin works out which one this player has (the clip in the level, c47turn.ini) and takes the turn speed from it: for a step 135
deg off his facing, 47 at 1.2 m must get BehindDeg (110) round while the guard waits PauseMs and turns, with 0.25 s to lose.
**~80 deg/s at 133 cm/s, ~42 at 70 cm/s.** Steering without any mistake on paper (same steering as the test, step at 144 deg) ends ~138 deg off
his facing; 0.4 s lost at the start uses up what is above 110. Any other number in TurnSpeedDps is used as it is.

**Seen working in the game, with the first version** (90 deg/s, 47 placed every frame at 165 cm/s)
 (C1_4, Lee Hong's house, sound on, 30 frames a second; test_footstep_turn.py, run of 12:20):
- Walk up, 1.4 m behind: he turns 180 deg in 2.1 s to the step (0 deg off), looks 2.6 s, turns back to 0 deg off his old facing. 47 was
  gone at once and was not followed.
- Sneak to 0.9 m behind: no turn, not noticed.
- Step at his back to one side, 47 goes round the other way at 165 cm/s, 1.2 m off: he turned 113 deg in 1.57 s, 47 got 123 deg round
  and ended 145 deg off his facing; the engine never marked 47 as seen.
- Patrol: stops, turns 179 deg, looks, turns back, walks on along the same leg (4 deg off, no jump, script state never left).
- Hotel lobby (public): 8 steps heard, no turn.
Picture: footstep-turn/patrol-turn.png (47 was invisible to guards for these shots).

**Checked for the playtest, 2026-12-26** (branch footstep-check off f3e0681d, C1_4, 30 frames a second, the preset's c47menu.ini as it is:
FootstepTurn=1, [Noise] on with FootWalk 200/300/400, suspicion meter on, mansion rounds in the build). Both tests set FootstepTurn=1 themselves; they were red in
the trial because they picked guards who now walk mansion rounds, not because of a switch.
- One fault in the feature, cured: after turning back a guard swung 16 deg round again, because the rest of his turning clip still turned him when the hold came
  off. He is now held 0.4 s longer (phase 5). Off his old facing afterwards: 0 deg, two guards, two runs (hh_ft_owner6, hh_ft_owner7).
- Walk up behind: turns 177-180 deg in 2.4 s to the step (0 deg off), looks 2.6 s, turns back to 0 deg off. Sneak to 96 cm behind: no turn, not seen.
- Patrol and rounds: stops, turns, goes on along the same leg. He loses ~8 s once and is on the clock again a round later.
- Save in mid-turn: nobody stays held, facing right within 0.5 s, at his post (0 cm, 0 deg) a round later, clock right (66.7 s at the save, 66.8 after the load).
- 47 slips round him with W, mouse and Space, 1.2 m off, step at 125 / 135 / 145 deg off the guard's facing: six of six unseen in the last full run, and nobody
  alarmed in the second after it. Before that, with the guard standing still at the step, all tries were unseen too. Turn 146-170 deg in 2.2-2.4 s, 79 deg/s.
- Three "too fast" or failed circles were the test's: the guard had just come home from his round and was still turning in by himself (+0x941 = 1, 63 deg further
  than the test had noted) when he heard the step. The plugin turned him at 79 deg/s there too.

**Known limits**
- Slipping round is tight. Step at 125 deg off his facing: he ends 105-108 deg off 47, inside BehindDeg (110). Not noticed when 47 goes on at once; in one run
  a guard went for him when he stopped there for half a second. Step at 135-145 deg: 112-127 deg. A guard who is just turning in at his post cannot be slipped round.
- A walker caught in the first stride of his leg slid 21 cm (once).

**NOT proven / open**
- Only C1_4, only 30 frames a second. C47's own sneak (no Contracts) was not run with these tests. Not judged by eye.
- **test_footstep_turn.py --owner is still red in one check, for both guards:** "his idle goes on after it" (2 different poses in 4 s before, 1 a round later).
  Open whether that is the feature or the moment looked at: 47 is far off, where a guard has only 1-2 poses in 4 s anyway, and he does walk his next round.
  To settle it: the same look with the feature off, and for a guard without a round. Everything else in that run passed; the save test passed whole.
- The guards inside parent groups ("rooms"): their position is right (0 cm off), but none could be walked up to, so no turn was seen there.
- **Who turns** (ft_pure.rs ROUNDS): only men in a state named there: posts, stock patrols, and the mod's rounds RRPatrol and RRWay. RRShift and every other
  scene are refused; a new round's state must be added there. Dogs are left out. RRWay (basement-shift) was read, not run.
- Two test games ended with exit code 0x80000003 after 47 had been shot at for minutes: most likely the mission's end in a game started straight into a level
  (script-check-1224.md); not looked into further.
- Test runs with sound now and then die at the start in sound.dll+0x764a (open-items-1224.md; also without this feature). Test rig:
  Lee Hong or Zun moved out of the house crashes the game, also with the feature off.

# The write-up it was built from

Owner's idea: as in the later games, footsteps behind an NPC make him turn to face them. In Blood Money you can step on one
side of a guard and, while he turns, stay at his back and slip round him unseen.

## The later games
- **Blood Money** (re-bloodmoney-ai.md 1.3, 11.1; tables read + live at Rookie): CheckFootstepsBehindRange 2 / 3 / 3.5 / 4 m by
  difficulty x the floor's noise level. Live from 1.5 m behind: walk = one guard turned ~80 deg, another only registered it;
  run = one turned fully, another did nothing; crouch-sneak = nothing. Few samples. Quiet sounds: turn only, no walking over.
- **Hitman 2, Contracts:** both programs contain the event Msg_Sound_FootStep, sent to the guards' scripts. Contracts also has
  TurnToRef / TurnToActor / SetTurnToRef. Radii and exact reactions NOT traced yet.

## C47 with our mod
- Done already (noise.rs, [Noise]): walk heard at 2 / 3 / 4 m by difficulty, run 3 / 4.5 / 6 m, sneak 1.5 m, crouch and
  standing silent. Footstep events reach an idle guard's Msg_Sound handler as type 4 (FIXES, noise lure probe).
- Missing: Guard.sdl's idle handler ignores type 4. Heard steps only add suspicion, and only where guards react to 47.
- Blocker 1: [Detection] NearCm=200: a guard sees 47 within 2 m whatever way he faces (stock rule, detection-tuning.md).
  Harmless in an accepted outfit; in a hostile suit it kills the trick. NearCm=0 was tested: 1.5 m behind = not seen.
- Blocker 2: circling must be silent, but sneaking is heard within 1.5 m and crouching (~46 cm/s) is too slow.
  Sneak ~165 cm/s at 1.2 m from him = ~79 deg/s. A 180 deg turn at 90 deg/s takes 2 s, in which 47 gets ~158 deg round. Possible,
  tight; at 120 deg/s he gets only ~118 deg.

## Proposed rule
1. An idle guard hears 47 WALK or RUN behind him, 47 not visible -> short pause (~0.3 s), then he turns his whole body to the
   SPOT where the step was, the shorter way round. The spot is fixed: he does not track 47. That is what makes circling work.
2. He looks ~2-3 s, then goes back to his post / route. More steps heard = a new spot (at most one turn per ~1 s).
3. Sneaking makes no turn. Sees 47 = the normal reaction for that outfit and place.
4. Behind him the 2 m rule shrinks to touching distance; in front and at the sides it stays. Only for calm guards.
5. Civilians: head turn only (later). Repeated steps: suspicion as today; no walking over.
6. Switch `footstep_turn`, [Noise] TurnSpeedDps ~90, LookMs, PauseMs. Off = as today.

## To find out first
- The script command that turns the whole body. LookAt() is used for our glances and is said to turn only the head.
- Guards' own turn speed; patrols: stop, turn, then resume the same route; save / load during a turn.
- Crowds: no turning in public places where 47 is an ordinary visitor (or a head turn only), or everyone spins round.
- Stealth kills get easier (rule 4) and walking up to a guard gets harder (rule 1): judge the balance in a playtest.

Test (needs Sound.dll: sound=True, RUN_ALONE): walk 1.5 m behind = body turns to the spot; sneak = no turn; step on his left then
sneak round by the right = never seen; same on a patrol; save in mid-turn.
Order: Lee Hong's mansion guards first (goes with their new patrols, stealth-ideas/PLAN.md), then all levels.
