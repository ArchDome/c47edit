# C5_1 hospital SWAT: fair search (part A) and ID checks by disguise (part B) - Q57

Owner-approved 12-23. Branch `c5-swat` (worktree `C47-wt/c5-swat`). Newest first.

## Part A: fair search (switch `swat_fair_search`, `tools/rr_swat.py`)

### What the stock scripts did (C5_1 `Scripts/C5_Sanitarium/5_1/SWAT_FINAL`)
- 12 men (`Police SWAT Team` .. `#11`), 4 squads of 3 (TeamCtrl), one CentralControl (CenCtrl). Each man waits hidden
  (WaitForGoAhead) until the go code and until 47 can't see his spawn, then shows up. Rank 0 = point man (Control
  states: SweepPremises along the squad's WayPoints), ranks 1-2 follow (Active / MoveHot).
- Every "where is 47" read was his TRUE position, seen or not:
  - SwatBase takecover: `tTargetPos = GetObjectPos(iRefTarget)` -> CenCtrl `RequestCornerLoc` -> `SwatCorners.GetAttackCorner`
    (an attack corner near that spot). takecover's wait loop re-reads every 1.7 s and re-enters itself; it is also
    re-read on a failed path, after AttackTarget and SprayAroundCorner, on TakeCover and on PM command 2.
  - A member who can't see 47 sends PromptAction; the point man (in CoordAttack, iCommand 2) answers PMCommand 2 =
    takecover again = a new corner near 47's real position. **This loop is the homing**: it never ends.
  - takecover at a corner with 47 unseen: "Target behind me!" turned the man round to 47 and locked aim + facing on
    him through the wall.
  - TeamCtrl ActOnTargetLost with nothing seen / heard: PrepareCoordAttack (= the loop).
  - CenCtrl TeamSpottedTarget: one squad's first sighting sent EVERY other squad PrepareCoordAttack - squads that
    never saw 47 closed in on him from anywhere in the building.
  - Bullet impact (Msg_Sound 6): BulletHit sent 47's position (the impact `ev.fx` was commented out).
  - HeardTarget sent TakeCover / PrepareCoordAttack to a stale `eMember`.
  - ValidateAttackForSwat: `IsDraggingBody(iRefHitman)` checked for every living object a man saw.
- The coin (type 21) and the noise lure did nothing to them.
- Probe (tools/scratch/swat_probe.py, stock): 47 parked at TriggerSwat (2nd floor). The squads appear ~14 s after
  the trigger; squad m#3-5 spots 47 at 76 s; squad m#9-11, which never saw him, goes 18 m -> 9 m from him in 3 s
  through the building (TeamSpottedTarget -> takecover loop).

### The change
See the docstring of `tools/rr_swat.py`. In short: a per-squad last known spot (LKP), set only by seeing (SpotTarget,
takecover while visible), losing sight (the stock LostTarget moment) or hearing (shot / running feet); members aim and
pick corners from it while they can't see 47; after 6 s lost and unheard -> stock CheckOutLastTgtSpot (each member to
an attack corner near the LKP, point man holds 6 s, then ResumeMission = back on the waypoint sweep). Another squad's
sighting is radioed as that spot. Coin / impact near a calm squad: one / two members walk over and look ~5 s while
the point man holds (RRHold), then the sweep resumes.
- The unhide code (SwatMember WaitForGoAhead 87-120) reads 47's angle / distance only so the man appears out of view;
  it does not steer anyone: left alone.

### Pitfalls found
- **GSC cannot call a value-returning function defined further down the file** (here `IsTarget()` from a new function
  placed above it): it compiles as an unknown "Parent" method ("Invalid method/function indexed: 'Parent' is
  undefined") and the WHOLE script is dropped at load - the SWAT simply never appear (TeamCtrl was dropped with it).
  Void forward calls are fine (stock does them). New functions go after the ones they call.
- `re/compile_check.py --errors` recompiles without the level's NativeImports, so its messages ("nonexistent NIF
  method: Hitman / WayPoints") hide the real error. `tools/scratch/swat_compile.py` compiles stock and patched SWAT
  scripts in a running C5_1 with the imports stubbed: stock 0 errors, patched 0 errors (after the fix above).
- `place()` during the arrival cut sequence (first ~25 s) is undone when it ends; the tests wait 40 s.
- Standing at TriggerSwat starts the raid even with "invisible 1"; the SWAT come out ~15 s after (58 s game time).

### Results (headless, tools/tests/test_c5_swat_search.py)
- Patched (commit after 2efb8fdf): coin 14 m from a calm squad -> RRSWAT noise/hold/investigate: one man walked
  511 -> 98 cm from the landing, the point man held, "noise done", sweep resumed. Contact on the 2nd floor, 47 hidden
  (invisible + teleported 31 m away to the ground-floor lobby): **0** SWAT men from > 15 m came within 8 m of him in
  25 s; the squad went to the last known spot (closest 14 cm), searched, "RRSWAT resume". All checks pass except one
  log line judged then: "DialogScript.cpp: Not in dialog mode" (another C5_1 script's Dialog call, not the SWAT's) -
  now reported, not judged.
- `--stock` (clean SWAT scripts, same copy): FAIL as expected - nobody walked to the coin; **6** SWAT men who were
  20-48 m away on the other floor reached 4.7-7 m of the hidden, invisible 47 within 25 s (the homing).
- Not covered yet: the bullet-impact spot (needs sound=True and an aimed silenced shot, like test_lure; next).

## Review fix 12-23 (branch c5-swat-lockfix, rr_swat.LOCKFIX)
- Lock-up: HeardTarget (rank 0) / ActOnTargetContact during a search (bRRSearch true) -> point man PrepareCoordAttack
  -> CoordAttack with nobody seeing 47. TeamCtrl CoordAttack only acts on members that see him (mindist 9999999999),
  members sleep after one PromptAction, no ResumeMission: the squad stood still for ever (e.g. 47 runs from the
  search and the point man hears his feet).
- Fix: HeardTarget and ActOnTargetContact clear bRRSearch. TeamCtrl CoordAttack, after switchDist, when no command
  went out (mindist > 15: nobody sees him, only past 15 m, or a stale / not-47 sighting slot - 2nd review) ->
  "RRSWAT coord unseen", bRRSearch = true, scene RR_CoordX/Y/Z = the last known spot and RR_CoordGo = the point man
  (no spot yet: RR_CoordGo = minus him); his Control.CoordAttack polls RR_CoordGo for 1 s and switches itself to
  CheckOutLastTgtSpot ("RRSWAT coord search") or ResumeMission ("RRSWAT coord sweep"); nothing in 1 s (also a
  FireCover / TakeCover within 15 m, sent from inside his call = lost) -> ResumeMissionDelayed ("RRSWAT coord none").
- takecover: running to the corner, the aim lock goes when 47 is out of sight (stock kept the last one).
- **GSC pitfall (found here):** TeamCtrl's CoordAttack handler runs INSIDE the point man's own SendScriptCommand
  (from his CoordAttack state). A command sent back to him from there is lost: first try (RRSearch ->
  CheckOutLastTgtSpot to him) and second (a new RRCoordUnseen event + flag) both left him in CoordAttack ("RRT cos
  enter" never printed). Hence the scene variables.
- SwatBase takecover: LockAim(iRefHitman) after RequestCornerLoc only if bHitmanVisible (aimed through the wall).
- Test: tools/tests/test_c5_swat_lockup.py (test copy injects, once, HeardTarget rank 0 / with --contact
  ActOnTargetContact rank 1, with --stale a non-47 SpotTarget rank 2 then ActOnTargetContact rank 1, when a
  point man reaches his search spot; pass = TeamCtrl PMCommand 1 from that same
  point man ("RRT sweep <ref>") within 90 s). `--nofix` (MUTATE) = LOCKFIX off.
  Test pitfalls: "invisible 1" does not stop a close SWAT man seeing 47, and does not fire ObjectNotVisible;
  TeamCtrl LostTarget reads 47's position when the last viewer loses him (after a teleport: the new place). So:
  contact -> teleport visible to the lobby (= last known spot) -> invisible -> 1 s later to his start outside.
  The heard case sets the spot to his true position (stock HeardTarget semantics), here 57 m outside.

### 08:00 proof run 12-23: FAILED (all 3 cases STUCK, fix and --nofix alike)
- Compile: stock/patched member+team 0 errors.
- TeamCtrl's new block runs ("RRSWAT coord unseen N", "RRSWAT search ..." -> RR_CoordGo = pm), but the point man never prints
  "RRSWAT coord search/sweep/none": his CoordAttack state never gets past its own SendScriptCommand_i("CoordAttack").
  So any poll/fallback placed AFTER that call in the same state is dead code. Next idea: do the poll in a separate state
  (e.g. switchState to a new RRCoordWait state BEFORE sending, or have a timer/other member drive him), and re-test.
- Logs: J:\GameDev\C47-wt\c5-lockup-*.log

### Fix v4 (12-23 09:30): the order goes out from TeamCtrl's own loop
- Cause of the 08:00 failure: HeardTarget/ActOnTargetContact come from inside the point man's own state code; TeamCtrl
  answers with PrepareCoordAttack, his handler switches to CoordAttack inside that nested call, and CoordAttack's body
  never runs past its own SendScriptCommand_i("CoordAttack"). Anything after that send (the v3 scene-variable poll and
  the ResumeMissionDelayed net) was dead code; a command TeamCtrl sends him from the CoordAttack handler is lost too.
- v4: the CoordAttack handler only stores the order in iRRCoordCmd (1 search the last known spot = RRSearch(),
  2 back on the sweep = ResumeMission, 3 TakeCover, 4 FireCover when he is the closest within 12 m: the cover
  commands re-sent because his copy was lost). TeamCtrl's Control loop (every 0.4-1.4 s, its own thread) sends it
  and prints "RRSWAT coord order N". The point man's CoordAttack is stock again.
- Proof 12-23 10:30 (logs ../c5-lockup6-*.log, ../c5-compile-lock6.log): compile stock/patched member+team 0 errors.
  --heard, --contact, --stale PASS (point man back on the sweep 21-22 s after; "coord order 1" = search).
  The same three with --nofix FAIL (STUCK). The first sighting (within 12 m) also showed "coord order 4": the lost
  FireCover re-sent from the loop.

## Part B: ID checks by disguise (tools/rr_swat_ids.py, switches swat_id_checks / swat_yell; swat_walkie apart)
Patched on top of rr_swat (only when swat_fair_search is on too).
- A member that sees 47 disguised (`TargetSpottedDisguised`, 2 places in SwatMember) calls `RRIdSaw()`: by outfit
  (RRIdDress: SWAT 4, Kovacs/Scientist_Assistant 2, orderly/Sanitarium 1, patient/Madman 3, suit 0 = stock),
  within 15 m (SWAT outfit: only within 3 m = "too close to a squad"; patient: skipped while the c47menu scene
  int RR_Blend says he blends in among patients and is not running). Sends RRIdWant to its TeamCtrl.
- TeamCtrl grants one check at a time per squad (and one across the level, scene float RR_SwatIdUntil): not while
  alert, not in cooldown (pass 90 s, lost sight 15 s); Kovacs is skipped half the time (20 s retry). The point man
  holds (RRHold) while the member runs Shared.RRIdCheck.
- RRIdCheck: walk to 2.4 m (8 s max; lost sight -> result 4), aim at him, random ShowID line 1S-4S + HUD
  "SWAT ID check - stand still." (C5_1/Info/RRIdAsk, added by patch_locale), Frisk_Search anim; 3 s: moving > 1.2 m
  or running -> 2; gun on him -> 1 (MP5 allowed in SWAT outfit); Kovacs after his body was seen (RRBodySeen on any
  dead "Scientist" body -> scene int RR_KovacsFound) -> 3. Fail -> NewTarget + CenCtrl TargetRecognized + SpotTarget,
  optional Yell "Take him down!". Pass -> "ID checked - move along."
- Suit: unchanged stock (shoot on sight). swat_walkie restores the cut radio lines (rr_cut_chats.patch_swat) and
  swat_yell the "GIVE YOURSELF UP" line in the point man's last-known-spot search.
- Compile: tools/scratch/swat_compile.py "ids" variant: member 0 / team 0 errors (12-23 03:51).
- Test: tools/tests/test_c5_swat_ids.py (cases orderly/gun/walk/kovacs/kovacs_found/patient, --stock = FAIL).
  kovacs_found uses a test-copy shortcut (TeamCtrl constructor sets RR_KovacsFound).

### Part B status 12-23 14:05 (stopped for the PC reboot) - RESUME HERE
- Branch c5-swat rebased onto main (3b5b829d = part B on baff3435); notes conflict resolved by keeping both.
  Patches apply on top of the lock-up fix; build_mod OK; swat_compile "ids" member/team 0 errors; lint clean.
- test_c5_swat_ids: fixed the "TeamCtrl ctor" anchor (stock has trailing tabs after setStartState(Control);).
- Game run 13:40: orderly, gun, walk FAIL - "a SWAT man stops 47 for an ID check" False (no check starts at all),
  no script errors, alive. The test log had no RRSWAT id* prints at all (11 lines): first check whether the
  RRSWAT idwant/idgo prints fire (is the test's log filter showing them? are the squads live / seeing the dressed 47?).
  kovacs / kovacs_found / patient not run (chain stopped: reboot, one-test-at-a-time rule).
- Spot-clear fix: merged into main (in 40e2d8a0).

### Spot clears the queued order (12-23, branch c5-swat-spotclear, rr_swat.SPOTCLEAR)
- Review risk: 47 seen (SpotTarget iIsTarget) during the 0.4-1.4 s before TeamCtrl's loop sends a queued search (1)
  or sweep (2) order -> a stale RRSearch / ResumeMission right after the sighting. SpotTarget now drops orders 1 and 2
  (3/4 = cover orders stay: they are what a sighting wants).
- test_c5_swat_lockup --spotted: the point man's code stops after his own HeardTarget send (state switched inside it),
  so the test's sighting is sent by TeamCtrl's loop to itself just before its order check ("RRT spotted order 1").
  12-23 13:10: --spotted PASS (no "coord order 1/2" after), --spotted --nofix FAIL (stale "coord order 1" sent).
  --heard still PASS on the rebuilt install; compile 0 errors.

### Part B proven 12-23 evening (after the reboot; main 40e2d8a0 merged in)
- compile_check C5_1: OK (15 scripts; the SWAT scripts load at the raid, so it may not cover them). Changed anyway:
  RRSay's Dialog.SetActorA(TrackLinkObj.Ref()) -> a local first (Q62: no native call inside another's arguments).
- The real reason no check ever started: the test. No SWAT man came to 47's floor in 200 s, so nobody saw him.
  test_c5_swat_ids now walks 47 toward the nearest SWAT man on his floor, or puts him 5 m from the nearest one
  anywhere; "RRT vis" prints show each sighting. gun: "giveall" items are not seen by Item.GetRef, so the test's
  TeamCtrl gives 47 a Beretta (Item.CreateItem + SetOwner, as test_patdown).
- Results (logs ../c5-ids4-orderly.log, ../c5-ids5-*.log, ../c5-ids6-gun.log): orderly PASS (iddone 0), gun PASS
  (iddone 1, "Take him down!", 47 the target), walk PASS (2), kovacs PASS (0), kovacs_found PASS (3), patient PASS
  (kind 3 check). Mutate: orderly --stock FAIL (no check). 6/6 + red.
- Not covered: Kovacs's body actually seen (RRBodySeen; test uses the RR_KovacsFound shortcut), the SWAT-outfit kind 4,
  a patient among patients being left alone (RR_Blend), the per-squad / level cooldowns.
