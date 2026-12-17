# Saves lane: handoff (2026-12-04, branch `saves` at 673d0bd)

Design: `tasks/notes/saves-design-v2.md`. Findings log: `tasks/notes/saves.md` (newest first).

## Done (tests PASS on this branch)
| item | commit | test |
|---|---|---|
| C1_1 start crash (shop preview UV slots) | 863abb6 | test_lightmap_uv_slots, test_c1_1_menu_start |
| item menu after a load (test reading) | 742486f | test_saves_item_menu |
| 1.2 bodies (ragdoll torn to NaN when moved after the re-kill) | 3782204 | test_saves_bodies |
| 1.3 walkers (placement stopped path routines; RemovePath + re-enter) | 3782204 | test_saves_c1_4 walker check (15 of 21) |
| 1.4 C1_4 jade / poison come back as the level's own objects | 3782204 | probe c1_4_progress_probe |
| no saving during a dialog / cut sequence (owner) | ee03b21 | test_saves_no_dialog_save |
| post-load diff report | 673d0bd | test_saves_bodies (a report per load) |

## Open, in priority order
1. **Frozen movers after a load.** `tools/tests/walkthrough/test_saves_motion_a2.py` (A2's; frozen movers' states
   printed):
   - C4_1: 10 of 20 movers frozen. The patrol chains deadlock: the officer (c4_1_ColumbianPatrolOfficer.Patrol ->
     WaitForFollower) and his soldiers (c4_1_ColumbianPatrolSoldier.WalkToWayPoint) wait for each other. The soldier
     waits while DistanceToLeader() < 4 m. The officer's WaitForFollower loops forever while !deathInRanks (a script
     bug) once his follower is > 4 m away. The waypoint refs (PatrolConditionReturn.rBest, rCurrentWayPoint) are kept
     as the fresh level has them.
   - Tried and REVERTED: restoring refs to level-start objects by table index. It crashed C4_1 in gsc.dll+0x28a3c
     once, and the next run had 14 frozen.
   - Next idea: restart a patrol group as a unit after a load. Switch the officer to his Initialization state (it
     re-sends SetLeader and starts Patrol) and the soldiers to WaitForLeader, instead of their saved mid-walk
     states. This fits the "following" scripts' entry-replay guard (saves.rs guard_state).
   - C1_2: LimoDriver (C1_2_BlueBase.sLeaveCar).
   - C1_4: chef / waiters / herbalist (DoWork / IdleWorking).
2. **47 frozen after a direct placement at a C1_4 bar spot** (RE session's flyer.sav; saves.md). Diagnosed, open.
   A teleport (vfunc 0x5a0) to (-1609, 114, 3938) traps 47 even with no load. The engine's own teleport is the
   MoveToPositionAndDir native (0xfdff3c0); calling its first vfunc 0x894 crashes.
3. Uzi drop retry after giveall: no repro yet (`tools/scratch/witems_giveall_probe.py`'s load never ran; use
   test_saves_all_levels' flow).
4. Alarms 0 -> 1 after a load (C1_4 HUD stats).
5. Loading curtain on by default (ini LoadScreen in tools/build_mod.py; test_loadscreen_f5f9 covers the curtain).
6. The diff report's first real output: in C1_4, four characters 9-70 m from their saved spots 8 s after a load
   (RedDragonMemberBsmtSewer, AsianBodyguard_sf_strg_HallRoomCorr4, GuardQ12 / Q13). Worth a look with item 1.

## How to test
- One game at a time. Two sessions' games at once broke the loads ("no load done").
- `C47_CRASHLOG=1 C47_REMOTE=0 python tools/tests/<test>.py`. Saves tests are RUN_ALONE.
- Restore bisect: `c47menu_sv_skip(mask)`:
  - 1: place the living
  - 2: states + members
  - 4: doors
  - 8: world items
  - 16: scene values
  - 32: 47 + kills + items
  - 64: ammo + bodies
  - 128: 47's items only
  - 256: 47's placement only

## Update (saves2 session, 2026-12-04): patrol restart
- guard_state: patrol officer (Patrol / WaitForFollower / Search) -> Initialization; patrol / plane soldier (WalkToWayPoint /
  WalkToLeader / WaitForFollower) -> WaitForLeader; C1_2_BlueBase.sLeaveCar -> Begin (LimoDriver, still frozen).
- Post-load watchdog (patrol_kick, 2.5 s then every 4 s x6): patrol characters that did not move 20 cm get the same restart.
- test_saves_motion_a2 C4_1: 10 -> 4 of 20 frozen (Delegation_Soldier_03/04, Patrol_02_Soldier_03 = chain-end soldiers in
  WaitForLeader that nobody re-sends a walk to; TribeMember6_2 = paired guard in Eating, probably fine). Tried: soldiers ->
  WalkToWayPoint instead = 6 frozen, worse. C1_2: LimoDriver still frozen (now in Begin).
- test_saves_bodies PASS. Open: the 4 frozen above, alarms 0->1, curtain default, C1_4 far characters.

## Update 2 (saves lane, 2026-12-04)
- Alarms 0 -> 1 after a load: scene_baseline() now runs at the START of sv_place_living (before states re-enter), and scene_restore
  puts every RR_St* int the save did not hold back to its baseline (0 if the store had no entry). test_rating_saves checks that a
  load adds no alarm (the C1_2 route never raises one, so the check guards the reset, it does not reproduce the C1_4 bump).
- patrol_kick also kicks the nearest patrol character into WalkToWayPoint when a soldier stands frozen in WaitForLeader: C4_1
  stays at 4 of 20 (the 3 chain-end soldiers still frozen). LimoDriver (C1_2) still frozen in Begin.
- test_saves_c1_4's walker check FAILS on 2f15207 too (waiters in DoWork, RestaurantGuard.Patrol, TriadHQ RunRoute): not a regression.
- Loading curtain on by default: tools/build_mod.py writes LoadScreen=1 into c47menu.ini ([Menu]); plugin default stays 0 (no ini = off).
  test_loadscreen_f5f9, test_saves_bodies PASS; test_saves_c1_4 only its old walker check fails. There is no Sounds\LoadScreen.wav
  in the build (curtain silent until the owner supplies a track); the installer/package needs no change (ini only).

## VM-image differential (saves lane, 2026-12-04; tools/scratch/vm_image_probe.py, C4_1)
Dumps VM +0x20..+0x120 and the member block of every patrol-chain member at: fresh start, before F5, 3 s / 14 s after F9.
- IP (+0xe8) is an ABSOLUTE heap pointer into the script's own code buffer (different per load: 0x1602.. vs 0x1582..), so a saved IP
  would have to be stored relative to code begin (vm+0xce -> +0xd3). Wake time (+0xfb) is on the level clock, same scale as the
  rebased script time. Mode (+0xff): 1 = blocked on an event (path finished), 2 = sleeping (wake) or, with +0x3d depth 0 and +0xfb 0,
  the state RAN OFF ITS END and the script idles.
- The frozen chain soldiers 14 s after the load are exactly that: mode 2, depth 0, wake constant: WalkToWayPoint ran to its end
  at once (no walk, 0 cm) and nothing else is pending. The walkers are mode 1 (waiting for their path). So the freeze is not
  a deadlock but a WalkToWayPoint that finishes instantly (the walk target / path call returns at once after our placement).
- Object refs are RENUMBERED by a load (member refs 0x405ef at the first start, 0x81db9 after F9: generation 1 -> 2), so a saved
  ref can never be written back as is; the fresh copy's members stay consistent among themselves.
- Not tried: writing IP / stacks back. Worth checking first why WalkToRefLocationWait(rCurrentWayPoint) returns at once: the
  engine path call after placement (remove_path + a second placement-style reset?) rather than the script image.
- Tried today: soldiers -> Guard (no events sent) instead of WaitForLeader: 6 frozen (worse). Reverted; tip stays 6caa7c7.
- Also tried: for a soldier in WalkToWayPoint with an idle VM (mode 2, depth 0) that stands still, remove_path + re-enter the state
  from the watchdog: 6 frozen (different members, one officer back in WaitForFollower). Reverted. Run-to-run noise is real
  (the same build gave 4 and 6): judge a change over 3 runs, not one.

## Frozen movers re-examined (saves lane, 2026-12-04, later)
- Most of what test_saves_motion_a2 called frozen is NOT frozen: the chain soldiers (Delegation_Soldier_03/04/05, Patrol_02_Soldier_03) stand
  idle because they reached their (stale, level-start) waypoint before the officer, who restarts his leg from the first waypoint
  after the load; they walk again when he arrives. `--late` (new) looks again 33-41 s after the load: C4_1 then has only
  TribeMember6_2 (IndianPairedGuard Eating: sat down at/near its eat point, eats for eatingDuration - looks legitimate) and C1_2
  only LimoDriver.
- Member +0x64 (PatrolSoldier iPathResult) is 2 after any finished walk (also in the walking-then-arrived soldier), so it is NOT a
  failed-path marker; writing it back to 0 and re-entering WalkToWayPoint changed nothing (5,4,4 frozen over 3 runs).
- LimoDriver: his VM sits in run mode 4 (blocked on CutSequence_End, sLeaveCar) fresh, before the save AND after the load, i.e. the
  "337 cm walked" is the LIMO driving him in (arrival cut sequence); after a load the car sequence is not replayed and he waits.
  sLeaveCar -> LimoDriver.Guard (with and without remove_path) did not move him. Left as is; a real fix = finish or skip the limo's
  arrival (vehicle script) after a load.
- Probe: tools/scratch/vm_image_probe.py (now also prints member refs/small ints; LimoDriver included; --level C1_2).
- C1_4 "4 characters 9-70 m from their saved spots": a REPORT bug, not a load bug. The save stores a character's own position (vfunc
  0x190) but the diff report read the group's position (+0x44 -> +8), which lies in another frame for some guards; before the
  save and 2 / 6 / 10 s after the load these four stand at identical spots (tools/scratch/diff_report_probe.py). The report now
  reads vfunc 0x190 too: 0 differences in C1_4.
- LimoDriver (C1_2) fixed for saves made while the limo drives in (arrival cut sequence still running) and after it: the old
  sLeaveCar -> Begin mapping resolved to the EMPTY Being.Begin (he and the car guards / negotiator never left the car state);
  removed. exact_state now leaves a fresh sLeaveCar wait alone (re-entering it lost the CutSequence_End event). Reference
  (probe NOLOAD=1) vs loaded (SETTLE=10 / 24): he reaches Begin ~30 s, GoForAPiss ~50 s in both.
- Still open edge: a save at ~18 s (car parked, sLeaveCar not yet ended): after the load he stays in sLeaveCar for good (the end event
  never reaches him). Not fixed: `tools/scratch/diff_report_probe.py --level C1_2` with SETTLE=18 WATCH=LimoDriver LONG=30,50,80
  reproduces it. Saving in that window could be blocked like a cut sequence instead.
- test_saves_motion_a2 --late now looks 70-82 s after the load (Limo's Begin sleeps 15 s). C4_1 PASSes with it.

## ROADMAP 1.7 matrix, full run on saves 345d708 (2026-12-04): C1_4 C4_2 C3_1 C2_1 C2_2 C5_2 PASS; C1_2 C1_3 PASS alone (they failed inside
## the full run: C1_2 entered C1_1 after C1_1's failed load, C1_3 a remote-call timeout); C4_1 PASS after a test fix; open: C0_1, C1_1, C4_3
- C4_1: not a load bug. The restarted level's intro keeps 47 at (0,0,0) for ~30 s (heli arrival), the test read him after 5 s.
  test_saves_all_levels now waits up to 60 s for a non-zero 47. 47 comes back at the saved spot (0 cm).
- C1_1 OPEN: after the F9 restart 47 stands at (4, y, 28) and FALLS for ever (y -1e6) once the 20 s HitmanArrive cutscene is over; the load
  never completes (plugin state stays "loading"). Same with EVERY restore skipped (c47menu_sv_skip(511)): the restart itself leaves
  47 unplaced in C1_1 (the log shows no 'Starting cs' / 'Setting HM pos' after the restart's level start, unlike the first start).
  Reproduce: `HERO=1 WATCH=NONE LONG=20,40 python tools/scratch/diff_report_probe.py --level C1_1` (SKIP=511 for the pure restart).
  Probably the same class as the owner's death-restart repro for C1_1; the stock death restart there is not verified.
- C4_3 OPEN (also on 2f15207): F5 is refused ("Cannot save now") for ~60 s (intro cut sequence / dialog), after that it is silently ignored:
  no message, no save (probe: SETTLE=100 WATCH=NONE python tools/scratch/diff_report_probe.py --level C4_3 prints sv_dbg / state / msg / shots).
  The test now retries F5 every 6 s for 84 s and still fails.
- C0_1 OPEN (known): load error 7, game time stands still after the load's kill.
- Probe additions: SETTLE / SKIP / HERO / NOLOAD / LONG / WATCH env switches.

## C1_1 "47 falls after the restart": a HARNESS artefact, C1_1 PASSES now (2026-12-04, later)
- With the plugin only watching (tools/scratch/restart_log_probe.py: first-start log vs restart log are identical, 47 back at 1222,-6,-4932
  = the saved spot) the C1_1 restart is fine. The test read `g.hero()` = the FIRST object with the player vtable, which in C1_1 is the
  dead 47 of the old copy (it keeps falling for ever: y -1e6). headless.hero now prefers a 47 with health > 0; plugin hero() (restart.rs)
  does the same (harmless where there was only one). test_saves_all_levels: wait_load also treats 70 s as "powered" (C1_1's intro
  cutscene follows the laptop, the scene lines never look like a briefing); a heli passenger is not a body victim (the body rides the
  helicopter's own timeline). C1_1 PASS, test_saves_bodies PASS, test_checkpoint PASS.
- C4_3 still open: a tried theory (stale dead 47 picked by the plugin's hero()) was not it: with the fix F5 is still ignored after the
  intro (no message, no save, sv_dbg 0). The key reaches the plugin during the intro (NOT_NOW message), later nothing visible.

## Owner repros on the current build (2026-12-04, saves f830c4b + merge of main c602422)
- Health after a death restart: test_saves_respawn PASS (saved health 80 loaded, still 80 10 s later; 47 4 cm from the quicksave spot).
- Uzi drop retry after giveall: NOT reproduced. New test tools/tests/test_saves_giveall_uzi.py (giveall: 2 Uzi, Deagle, MP5; kills; F5; F9):
  inventory as saved, world items as at the save, hand empty for 10 s (no drop attempts), bodies dead and back: PASS.
  Test lesson: after tc.give + walking, a menu pointer can be up (state bit 1) and F9 is then ignored BY DESIGN: press Esc first.
- C1_4 walkers (Madam / patrol guard): the Madam idles (check ok). test_saves_c1_4's walker check now looks again 55-75 s after the load; five
  characters stay put even then and are the same five as before the late check: AsianBodyguardRest2NearBar2 / RestCorr1Dooor
  (C1_4_RestaurantGuard.Patrol), AsianWaiter_Green / Yellow (C1_4_Waiter.DoWork), HerbalShopowner (IdleWorking). VM probe
  (MEMBERS=AsianWaiter,AsianBodyguardRest,HerbalShop python tools/scratch/vm_image_probe.py --level C1_4): the waiters sit in run mode 4 (blocked,
  stack depth 0) before the save and after the load alike, the two guards in mode 1 (blocked on a path event) both before and after, so the
  engine walk simply is not running after the placement for these five (a re-entered walk state waits for a path event that never comes).
  Open; not the patrol-chain case (those are officer-timing).

## A2's C1_4 double-load bug: inventory race (2026-12-04, later)
- Cycle 2 of test_saves_double_load --level C1_4 (drop Hardballer, F5, pick it up, F9) sometimes (A2's run: always, mine: 1 in 3) left the
  Hardballer in the inventory. Cause: a race. C1_4's start loadout holds a Hardballer; ck_items removes it by MSG_REMOVEITEMFROMINVENTORY
  (queued), while witems_restore (the saved world Hardballer) makes / drops "47's last Hardballer" in the same moment. Depending on
  which message lands first the wrong one goes or the loadout one stays.
- Fix: 1.5 s after a load's placement (WM_SV 10, SV_ITEMS_AT) checkpoint.rs ck_items_trim() runs: it only REMOVES what 47 holds and the save
  did not (never adds: a level instance like the R93 must not be made twice - the first try with the full ck_items broke test_saves_items).
  Side effect to know: an item 47 picks up inside those 1.5 s after a load that is not in the save is taken away again.
- C1_4 --cycles 3 PASS 3 of 3 after the fix; test_saves_items, bodies, poison_dinner PASS. Also: no raw NULs in sources (use \0 escapes;
  a bash heredoc turns "\0" into a raw NUL - tools write files, or fixnul-style scripts).

## The 5 idle C1_4 walkers (waiters, herbalist, restaurant guards): bisected, not fixed (2026-12-04, later)
- Bisect with c47menu_sv_skip (tools/scratch/diff_report_probe.py, SKIP=n WATCH=AsianWaiter,HerbalShop,Rest2NearBar2 LONG=20,35):
  everything skipped (511) or both placement and states skipped (3): they walk. Placement only (2): static. States + members only (1): static.
  RemovePath after / not at all (new bits tried, 512 / 1024): static. So EACH of placement and state re-entry alone stops them for good.
- Their VM is idle: run mode 4, stack depth 0, no wake time, before the save and after the load alike (vm_image_probe MEMBERS=AsianWaiter,...).
  C1_4_Waiter.DoWork walks with `waitForNifEvent(OBS_PATHFINISHED, TrackLinkObj.WalkToRefLocation(ref))`: the walk is an engine-side
  NIF action, not a gsc loop. Placement cancels that action (no OBS_PATHFINISHED ever comes) and a switchState to DoWork does not start a
  new one for these scripts, unlike the StartPath / WalkToRefLocationWait scripts (patrol guards), which restart fine.
- Next lead: find what cancels / re-arms a NIF action (the engine's own teleport MoveToPositionAndDir 0xfdff3c0 or the NIF queue object on the
  character) and clear it before the re-entry; or start the walk from the plugin (WalkToRefLocation native) after the state is set.

## C4_3 explained (2026-12-04, later): no plugin bug - the level cannot be saved in the headless test
- Plugin counter c47menu_sv_f5 (how far the last F5 got: 1 key, 2 pointer / laptop, 3 busy, 4 / 14 / 24 no hero / unreadable / DEAD, 5 thumbnail
  asked, 6 WM 7 reached). C4_3: F5 reaches WM 7 but the save is refused as busy (cut sequence / dialog, by the owner rule) for 60+ s; 47 is
  alive at 60 s (health 150) and dead (-10) by ~70-100 s even when the test kills nobody and stands still (god 1 does not hold there), after
  which F5 is silently ignored (stage 24). So there is no window to save in a standing test; test_saves_all_levels now presses F5 before it
  kills anyone and still ends with 47 dead. Fix idea for the test: walk 47 away / kill the attackers, or save at 55-62 s only.

## Path-end re-request for the 5 idle C1_4 walkers (re-h2-walkers.md suggestion) - tried, NOT shipped (2026-12-04, later)
- Experiment (reverted, saves.rs untouched): at F5 store each walker's path end (TLO +0x8c5 last point), 2.5 s after F9 for a character with no path
  and a waiting observer (+0xa43): vfunc 0x85c(tlo,&from,&to) if > 50 cm from the end, else +0x7db = 0 and vfunc 0x884. The first run did nothing for
  the five (positions identical +6..+35 s) and the counters were garbage (the debug exports returned impossible numbers: 255+ walkers
  "with a path", 109 "fired"): do NOT ship a version that fires 0x884 on every character; it needs a per-character check (path really
  existed AND the script is in a path wait) and the capture index must be verified first.
- A direct call of vfunc 0x85c from the harness (tools/scratch/diff_report_probe.py REQPATH=AsianWaiter_Green; from = current spot, to = +5 m)
  made the game exit at once (no crash log): the request needs more than (tlo, from, to) - probably a request id / walk-speed setup the
  script native does first (re-h2-walkers.md section 4 item 3 says TLO +0x914) - or the caller must be the game thread's own context.
- Cheaper idea not tried yet: let the script do it. Call the NATIVE the script calls (TrackLinkObj.WalkToRefLocation, not the vfunc) from the plugin
  with the saved target ref, or set the waiter's state to its Idle/previous state and let its own routine pick the next DoWork walk.
- Also useful: the restaurant guards had paths at F5? (vm_image_probe showed both guards in run mode 1 before and after: check +0x8c5 at F5).

## "Set the state back one step" for the C1_4 waiters (2026-12-04, last): no (reverted)
- Mapped C1_4_Waiter.DoWork -> C1_4_Waiter.StartingPoint (PlayAnim("Ub_Waiter"), then SwitchState(DoWork)) at the load: both waiters then sit in
  StartingPoint for 35 s, VM run mode 4 / stack depth 0, i.e. the script does not even get past its first PlayAnim. So it is not the walk
  call that fails: after the placement these characters' engine-side action queue (the waitForNifEvent / animation completion that
  resumes the VM) never delivers its event, whatever state is entered. A fix has to reset that queue (or the character's action state)
  - not found: no 'NifEvent' string in the gsc / HitmanDlc decompiles, so the owner of that queue is still to be located
  (TLO +0x8c5 path is a different object; ZTRACKLNKHM2 animation / action members next to +0x7db are the first place to diff
  a waiter before F5 vs after F9).
- Everything else about the five stays as in the earlier notes. Nothing from this experiment is in the code.

## Walk restart for the C1_4 NIF walkers: WORKS partly (2026-12-04, last) - saves.rs pw_capture / pw_restore, WM_SV 11
- Recipe from re-h2-walkers.md: at F5 each walker's path END (TLO +0x8c5 last point) + gait (+0x8ee) are kept (PW_END, THIS SESSION ONLY: not in the
  save file yet, so it works for F5 / F9 and a respawn in one game run, not after restarting the game). 2.5 s after a load, a living walker with a
  skeleton, no path now and an observer: WalkToAbsolute 0xfdfebd0 (RunToAbsolute 0xfdfee20 for gait 0xc) to the saved end; within 50 cm of it:
  +0x7db = 0 and vfunc 0x884. Never touches a character that has a path. Counters: c47menu_sv_pw = saved paths | walks << 8 | handlers << 16 | skipped << 24.
- Results (tools/scratch/diff_report_probe.py --level C1_4, WATCH=AsianWaiter,HerbalShop LONG=20,35): before: 0 of the 3 NIF walkers ever moved;
  now Yellow walks in 3 of 3 runs, the herbalist in 2 of 3, Green in 2 of 3 (the same pw counters: 8-9 walks, 1-3 handlers). test_saves_c1_4's late check
  still lists AsianWaiter_Green + the two RestaurantGuards (patrol pauses, see above) in its own flow. test_saves_bodies and test_saves PASS.
- To do: write the path ends into the save file (a third block after the poses, tail.spare flag like EXTRA / RG), then verify the misses (Green /
  herbalist: a walk that finishes at once? no path appears after the call: unreachable end -> OBS_PATHERROR).

## The C1_4 NIF walkers: FIXED with the coordinator's root cause (2026-12-04, last)
- Root cause (re-h2-walkers.md section 6): the placement (vfunc 0x5a0) of a walking character RemovePath(1)s -> OBS_PATHCANCELED, but the script waits for
  OBS_PATHFINISHED. Fix in saves.rs (pw_fresh + pw_restore, WM_SV 11): just BEFORE the placement the fresh level's own walk is read
  (+0x941 != 0, path end = last point of +0x8c5, gait +0x8ee); 2.5 s after the load a walker with a skeleton, no path and an observer is sent to
  that end by WalkToAbsolute 0xfdfebd0 (RunToAbsolute 0xfdfee20 for gait 0xc), or within 50 cm gets +0x7db = 0 + vfunc 0x884. Nothing is saved in
  the file (the earlier session-only save-time capture was dropped), so it works after a game restart too.
- Results: probe (C1_4): Waiter_Yellow and Waiter_Green walk in 2 of 2 runs; test_saves_c1_4 PASS INCLUDING the walker check (late look: no idle walker);
  test_saves_bodies and test_saves PASS. Counter c47menu_sv_pw = fresh walks seen | walks started << 8 | handlers fired << 16 | skipped << 24.
- Still open overall: C0_1 (known stall), the C1_2 limo edge (a save at ~18 s), TribeMember6_2 (eating, probably fine).

## 2026-12-04 C1_2 limo edge: scene_busy now also counts sLeaveCar, so F5 is refused until the passengers left the car (~30 s); the 18 s save can no longer be made. test_saves_motion_a2 retries F5 (12x). C4_1 motion --late: 3/3 PASS on 141ea91; C1_2 --late PASS.

## 2026-12-04 C0_1 stall: diagnosed, NOT fixed
- test_saves_all_levels --levels C0_1: after F9 the load stays in phase 2 (CK_PHASE never ends) -> load error 7 after RS_BUDGET+60 s. Probe:
  `BTN=1 SHOT=1 python tools/scratch/restart_log_probe.py --level C0_1` (KEYS=enter presses a key; BTN prints buttons / rs / state / err).
- After the kill the restart state machine sits in RS state 1 for good: no ButtonPower / laptop ever shows (0 buttons), the restart log has no
  'Execute Push Scene' lines. The screen (curtain off, c47menu_ck_no_curtain 1) shows the C0_1 padded-cell cutscene at its start
  ('CUTSEQUENCE TIME 32.00 SEC') frozen for 50+ s; the first start plays a different, running intro (19.99 s with subtitles). Enter does nothing.
- So in the training level the death does not lead to the laptop (Hitman died -> a cutscene scene with frozen time). Next step would be the stock
  death restart there (is it the same freeze?) and what clears the time freeze; or simply no saves/loads in C0_1 (one character, training).

## 2026-12-04 C0_1: soft load (3f98370); training checkpoint NOT built
- Cause of the stall: 47's death in C0_1 leads nowhere - no death screen, laptop, main menu or scene change, ever (hero hp 0, dead flag set, game
  time running; calling the C0_1 LevelControl's HitmanDied by guesswork made the game process exit with no log, so not used). So the restart
  route cannot work there. Fix: a load in C0_1 with 47 alive is SOFT (checkpoint.rs ck_soft_start: no kill/restart; the replay + restore run on
  the live level). Characters killed after the save stay dead. test_saves_all_levels --levels C0_1 PASS (those two checks are skipped there).
- Training checkpoint (owner: guard knocks 47 out at the end -> cutscene -> respawn at the elevator top facing the guard, not on Professional):
  not started. The guards (Sanatarium_Personnel*, Madman) have no skeleton / position (0,0,0) until 47 gets near (streaming), so their spots are
  unknown to the harness; probe tools/scratch/c01_knockout_probe.py needs the guard's coordinates (DX = offset from him).
  Needed: (a) what the real knockout does to 47 (hp 0 / dead flag? cutscene name?), (b) the elevator-top spot + facing.
  Plan: reuse the soft load - an auto checkpoint when 47 first stands at the elevator top, and on 47's death in C0_1 (non-Professional,
  difficulty from the profile) load it after the cutscene.

## 2026-12-11 Shared group names: a load killed every character of a body's name (branch shared-names)
- Bug (player-facing): bodies were matched by group name alone. C4_1's vehicle crew are 23 characters all named
  "ColumbianSoldier_01": shoot one, save, load -> all 23 dead, stacked on the one body spot.
- Fix (checkpoint.rs "characters that share a group name"): a saved body also keeps WHICH character of its name it was -
  its ordinal among that name's characters in the object table's order (a fresh copy of the level builds them in the same
  order; saves.rs already matches the living that way). Stored after the name's NUL (name[45] = 0xa7, name[46] = ordinal),
  names up to 44 characters; no save format change. A save without it (older file, longer name, ordinal gone / taken)
  gets the NEAREST living character of that name. One body -> one character: CK_BODY (step 1) is reused by step 2 (far
  re-place), the stripped bodies and the load_diff report; ragdoll_pose.rs keeps the ordinal with each saved pose.
  Test export c47menu_ck_shared: bodies saved with an ordinal | shared-name bodies << 8 | bodies given a character << 16 |
  killed << 24.
- test_saves_all_levels: new check "no extra dead of a shared name" (dead of each victim's name after the load == at the
  save); bodies of a shared name judged on the dead one nearest the saved spot (tc.chars keeps one per name); a victim
  riding a moving vehicle is not held to the 1 m check (its body is saved where the vehicle carried it: known, open).
  `--names` lists each level's shared names and stops. SAVES_KILL=a,b forces the victims.
- Results (alone): C4_1 SAVES_KILL=ColumbianSoldier_01 (rider): 1 dead of the name after the load (was 23), PASS;
  SAVES_KILL=ColumbianSoldier_02 (22 share it, standing): 1 dead, body 0 cm from its spot, PASS; plain C4_1 PASS;
  test_saves_bodies PASS.
- Shared group names per level (test profile, 10 s into the mission; 47 not counted):
  - C0_1: Sanatarium_Personnel 2, Sanatarium_Personnel_SteelDoor 2
  - C1_3: Hero 3 (not 47: other "Hero" objects), PoliceChief 2
  - C4_1: ColumbianSoldier_01 23, ColumbianSoldier_02 22, TribeMember1..4 2 each
  - C4_3: ColumbianOfficer_01 8, ColumbianOfficer_02 6, ColumbianOfficer_02#0 4, ColumbianSoldier_01 13, ColumbianSoldier_02 17,
    ColumbianSoldier_02#0 5, ColumbianSoldier_02#1 4
  - C2_1: Gangmember01 2, Gangmember03 2, Gangmember05 2
  - C5_2: Clone 2, Hero 2
  - none: C1_1, C1_2, C1_4, C4_2, C3_1, C2_2. C5_1 not scanned (greyed out in the test profile's level list).
- Open: a body killed in a moving vehicle (C4_1's crew at the start) is still placed ~17-19 m off after a load.

## 2026-12-12 Messy-playthrough fails (A2's soak on main 6742348, logs J:/tmp/kf)
- **C5_1 AntiDope / Poison counts off by one: fixed.** In C5_1, hero +0x4c (which the hand code reads as the item in
  hand) holds an "OutLine" object from the level start. The item in hand is a child of the "Hero" group, OutLine's
  parent (+0x44); inventory items hang under ROOT. held_capture never saw the held item, so a load put it back in the
  inventory, and the soak counted one item fewer under 'Hero'. The new checkpoint.rs held_wrapper() reads +0x4c when it
  is an item and otherwise searches the Hero group's children. Probe tools/scratch/messy_items_probe.py --hold
  PoisonInjection: ck_held 3 after F9, and the syringe is back in hand.
  - Not changed: knives.rs, throw_any.rs, firemode.rs, hud_hide.rs, sedative.rs and playtest.rs read +0x4c the same
    way and may misread in C5_1.
  - The soak's own held() reads '?' there for the same reason.
- **C5_1 F9 NOT DONE (sv_err 9, Options screen pushed): recovery added, not reproduced.**
  - What the soak saw: the load's last scenes were c5_1_laptop popped, then optionsscreen pushed. hero_ids_ok stayed
    false and the load gave up after ~25 s.
  - The player's own Esc can't cause this: the load's input lock swallows it, and F9 is ignored while Options is up
    (tools/scratch/options_load_probe.py, both orders).
  - So the cause is one of the plugin's own posted Escs: the briefing power presses every 1.5 s (checkpoint.rs, phase
    2) or the "restart?" re-press, landing after the laptop had gone.
  - New in saves.rs sv_message wp 2 (the wait for 47's scene): when a menu pointer is up and no laptop is shown, the
    load presses Esc (every 1.6 s, 3 times at most). Test export c47menu_sv_menu_esc.
- **47 under the map after a load (y -999883, health 0): root cause found, not fixed.**
  - (4, y, 28) is simply where the engine puts a DEAD 47. The plugin's drown.rs killed him 20 m down a fall.
  - Reproduced by tools/scratch/messy_wire_probe.py (C1_2), every run: the soak's wire attempt on RegularAsianMale_1
    misses, the test kills the victim by the engine death path, and 47 stays 44 cm INSIDE the pavement (y -30; the
    pavement is at 14).
  - F5 saves that spot. On every load of it, 47 falls through the street. Neither +0x3034's busy bit nor
    sv_falling is set at the save.
  - Tried and dropped (scratchpad copy checkpoint_landguard.rs):
    - a landing guard after the load's placement: re-place 47 60-300 cm higher, pinned 0.5 s; 12 spots 60-120 cm
      around the saved one; the load's own placement 50 cm higher.
    - Every placement IN THE AIR after a load fell to y -170 (a layer under the street) and stayed there. Mid-mission
      the same drop lands on the pavement (fall_probe3 --spot -4,60,-476), and a save taken standing ON the pavement
      loads fine.
  - Open question: whether a real (non-missed) strangle also leaves 47 sunk. If it does, it is a player bug: refuse F5
    while 47 is below the floor he stood on before the strike. If not, it is a test artifact (an engine kill mid-
    strangle).
- **Respawn / F9 "level gone" (c1_2_laptop pushed, no buttons, game time ~stopped): not explained.**
  - Hit once in my C1_2 soak on the unchanged main-tip build (a respawn after 7 F9s) and once in a probe. A2 hit it
    twice.
  - Plugin state at the hang: load phase 0, restart 0, checkpoint 0, a menu pointer up. The plugin thinks no load is
    running.

## 2026-12-12 (later) 47 under the map: saves refused with the fibre wire in hand
- **Real kills don't sink 47.** scratch/real_kill_sink_probe.py, C1_2 with "invisible 1": completed wire and knife kills
  leave 47 on a floor he walks on (feet -28..-50 = the street's road level; he walks 2 m after).
  - The soak's teleports (face_place) can wedge him at a curb edge. The soak now walks him ~1 s off a teleport spot
    before F5 (PLACED / step_off), and face_place takes the victim's world spot (al.wpos).
- **The common factor is the fibre wire in hand.** Every save that loaded 47 dead or lost had the wire out, including
  one after a real, completed wire kill plus a 147 cm walk (C1_4).
  - A plain F5/F9 at C1_2's start spot with only the wire out once lost 47; with a pistol out it loaded fine. Another
    run with the wire out loaded fine, so the trigger is not 100%.
  - Bisect: leaving out 47's placement (sv_skip 256) avoided it; his saved matrix is the same with and without the
    wire. No simple safe fix found.
- **The respawn "level gone" hang** (laptop pushed, no buttons, plugin phases 0) reproduces after such a load: 47 dead
  on load, respawn, dead again, then the second respawn never loads (scratch/messy_wire_probe.py --respawns 3). One
  case had no wire (my first C1_2 soak: a respawn after 7 F9s), so there may be a second cause.
- **(DROPPED, never merged: commit dd3b7b7) Fix tried: sv_save refuses while the wire is in 47's hand.**
  - The message reads "Put the fibre wire away to save" (MSG_WIRE 19, block code 4).
  - F5, the save screen and autosaves are covered; autosaves try again every second.
  - Detection: held_wrapper's model or template name starting "PianoWire".
  - tests/test_saves_wire.py: refused with the wire out, saves with a pistol out, F9 brings 47 back alive.
- **Verification soak (seed 47, 3 levels, with the wire refusal): still FAIL.**
  - C1_2 #24 saved with a PISTOL in hand: 47 was stuck at y -28 next to RegularAsianMale_1 after a missed kill (the
    step-off moved 0 cm); the load came back dead at -999883.
  - C5_1 #24: a respawn into a save made after a normal 147 cm walk (hand '?') also came back dead.
  - So the wire was a coincidence. The trigger is still unknown; it is spot- or state-dependent.
  - Next: a deterministic plain F5/F9 at C5_1 (179, -29, -400) and at the C1_2 stuck spot, without teleports.
  - The wire refusal is its own commit, so it can be dropped.

## 2026-12-12 (last) "Loads 47 dead": PARKED, test-only state
- **No repro without the test teleports.** scratch/spot_load_probe.py (branch messy-spot, d1d74d5): plain F5 then
  F9 x3 at C5_1 (179,-29,-400) and C1_2 (1336,-28,-2865), also placed at the soak's exact height: alive 3/3 both.
  47 always ends up standing on the floor at y 14.
- **The trigger is 47 wedged under the floor.** The soak's bad saves had his feet at y -28/-30, ~45 cm below the
  pavement at 14, and he could not walk (step-off moved 0 cm). Only face_place teleports put him there.
- **Reliable repro:** scratch/messy_wire_probe.py on C1_2 (face_place behind RegularAsianMale_1, missed wire, engine
  kill) leaves 47 stuck at -30; F5 + F9 loads him dead / falling every run. The respawn hang follows from it
  (--respawns 3).
- **Not done:** the skip-bisect (messy_wire_probe.py --skip 256/32/128/64/1/2/8/16) to find which load step kills him.
  Earlier one-off: sv_skip 256 (placement) avoided it.
- **No player-facing refusal** (coordinator's call): players can't reach the wedged state.
- **Soak:** test_playthrough_messy's act_save now skips F5 when step_off moves 47 < 40 cm after a teleport
  (logged "F5 skipped: 47 can't walk off the teleport spot").
- Still open: C5_1 #24 in the verification soak, a respawn into a save after a normal 147 cm walk (hand '?') came
  back dead. That save may have followed a teleport the walk didn't clear; re-check if a non-teleport case shows up.
