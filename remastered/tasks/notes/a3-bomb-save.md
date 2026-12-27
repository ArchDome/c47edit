# a3-bomb-save: C2_2's bomb after F5 / F9

Branch a3-bomb-save off main 8b68703e. Code: plugins/c47menu/src/bomb_save.rs + bs_pure.rs (one `mod` line in lib.rs,
one call in overlay.rs ov_swap). saves.rs / checkpoint.rs untouched. Tests: tools/tests/test_bomb_save_units.py (static,
PASS), tools/tests/test_saves_c2_2_bomb.py (game, PASS 26/26 on 12-25; --stock FAIL as expected).

## 1. The fault (read, not yet seen in a game)

Stock C2_2, the pieces (HitmanDlc addresses, decompile + disassembly):
- BombControl2_2 is an event class on the object TimerBox (C2-2__3rdDeckSecretCargo; Boris' CSNukeExplode ref). Class
  callback 0x0fcfd860, instance 0x39 bytes, vtable 0x0feb2800. Fields: +0x30 float time left, +0x34 armed, +0x35 people
  told to leave, +0x37 disarmed, +0x38 explosion cutscene started; +0x20 the Counter (countdown display).
- Init 0x0fcfdba0 zeroes +0x30..+0x38. Boris' constructor sends SetTimer 240 (handler 0x0fcfec90: +0x30 = msg+0x28,
  ActionHide, +0x34 = 0).
- Arming: ArmBomb (0x0fcfe950, Boris' sArmNuke cutscene) and ArmBomb2 (0x0fcfe830, Boris' OnDead when bNukeArmed is
  false): +0x34 = 1, ActionShow on the TimerBox (the Disarm action), EnableNukeObjective to 47 (the "Nuke disarmed"
  objective shown, LevelControl +0x214), ArmBomb2 also the ArmedNuke warning.
- Tick 0x0fcfe250: nothing while +0x34 == 0; else the clock, the warnings (index DAT_0ff03c18, a DLL global only ever
  counted up to 5, never reset), MakePeopleLeave at 60 s, the explosion at 3.5 s, the counter.
- LevelControl2_2 (0x0fcfb880): BorisKilled -> +0x215, NukeDisarmed -> +0x216, ShipSecured -> +0x217; success +
  TerminateLevel only with all three (+0x218 once). NukeBlown -> fail.
- No other stock C2_2 script arms the bomb (Boris.sdl only: constructor SetTimer, sArmNuke ArmBomb, OnDead ArmBomb2).

What a load does today (saves.rs v6): a fresh level (C2_2 always restarts; the soft load is C0_1 only), dead NPCs killed
again with the Die native (checkpoint.rs lay_dead: OnDead does not run), script members / states of the living back,
scene values back, objectives and LevelControl2_2 +0x214..+0x218 back (LC_FIELDS). The bomb control is not saved.

So "Boris dead, bomb ticking, F5, F9": the bomb is fresh (unarmed, 240 s, Disarm action hidden, no countdown), Boris
stays dead without OnDead, +0x215 = 1, +0x216 = 0. The action never shows again, so the bomb can never be disarmed, and
+0x216 never comes: the mission can only be aborted / restarted. Nothing else re-arms it: no scene int is read by the
bomb (GoalBombDisarmed is written by it, not read), guards only receive LeaveShip, Boris' body is dead.
A second case blocks too: Boris alive after sArmNuke (bNukeArmed = true restored as a script member, running to his
car), F5, F9: the bomb is unarmed, and when 47 kills him later OnDead skips ArmBomb2.
Confidence: high from the code (every arming path read, and the load path); the game test below has not run yet.

## 2. The fix

- Mirror (every 10th frame, mission running, C2_2 only): RR_BombState (int: 1 ticking, 2 disarmed, 3 exploding) and
  RR_BombLeft (float, s) in the scene store. saves.rs keeps every scene value that differs from the level start, so no
  file change. Never written for a bomb nobody armed (no entry = what an old save holds), never lowered (the fresh
  unarmed bomb after a load cannot overwrite the saved clock), no NaN.
- After a load (2 s hold, 5 s for a save without the values; at most 3 tries 5 s apart, per bomb control): stored 1 -> SetTimer(ceil(left)), then the tick's
  warning index set for that clock (the warnings already past are skipped), then ArmBomb2: armed, action shown, the
  objective, the countdown - all by the engine's own handlers. Stored 3 -> SetTimer 3 + ArmBomb2 (it blows again).
- Old save (no RR_BombState): LevelControl2_2 says Boris killed (+0x215) and not disarmed (+0x216), the bomb neither armed
  nor disarmed -> ArmBomb2 on its own fresh clock (Boris' 240 s), as his OnDead would. Boris alive / no LevelControl /
  disarmed: as today. In a normal session this never fires: OnDead arms before BorisKilled reaches the LevelControl, and
  then the mirror has written state 1.
- Found the engine's way: 47's event "LevelControl2_2" and TimerBox's event "BombControl2_2" through geom vfunc
  0x23c(name) (HitmanDlc 0x0fd63ea0 is the engine's wrapper); vtables checked; one object-table scan per 47 in C2_2.
  Messages as the handlers send them: vfunc 0x270(to object, id, data) to the TimerBox, 0x26c(ref, id, data) to 47; the
  data is the message's +0x28 (SetTimer's fild [msg+0x28]). Pop counts checked statically (test_signatures lines).

### With c2-2-suit (sleeping_bomb.rs, dfc68c8d)
- Their part re-sends ActionShow / EnableNukeObjective after a load, also with the clock running; it never restarts the
  clock (ARM only while RR_QwQuiet == 1, the sleeping bomb). The clock is restored here only.
- The old-save rule is off whenever RR_QwSleep != 0 (their feature on: a dead Boris may mean a sleeping bomb, and their
  part shows the action after a load) and when RR_QwQuiet == 1. Without their branch both read 0: the rule works alone.
- A clock that ran at the save (RR_QwQuiet 2 or 3) is restored here with or without their branch. Their repeated
  ActionShow and our one ActionShow (inside ArmBomb2) show the same action; nothing hides it again.
- No shared file in common except the wiring: lib.rs (another line), overlay.rs (another line, 3 lines above theirs).

## 3. Other level timers and controls a save may lose

Read only (decompile + stock scripts), nothing run; a survey helper's list, its main claims re-checked here (marked *).
Gaps under all of them: the saves keep members / states of skeleton characters only, not 47's own scripts and not
ZGROUP / ZSTDOBJ / ZT1OBJ scripts (saves.rs:592-596 *); scene BOOLS are not walked, only ints and floats
(saves.rs scene_walk *); a scene int rolled at random at the level start equals the baseline taken 2 s into play
(saves.rs:1702 *), so it is not saved and the fresh level rolls again; LevelControl's mission status (+0x144) and timeout
(+0x1ce / +0x140) are not saved.

Blocks the mission:
1. C4_3 escape plane (C4_3MissionControl.sdl on 47's Ground, not saved) *: targetcount starts at 0, the constructor
   hides PiperCherokee_01's FlyPlane action (line 29), shows it at 2 (33-36). The two events are DrugLordKilled (his
   OnDead) and the lab remote's ItemActivateConfirmed: neither comes again after a load. A save after one or both targets
   = no way out by plane. LC4_3 +0x1e0 / +0x1e1 do not cover it. High confidence.
2. C4_1 chief (scene BOOL CutSequenceHasPlayed) *: set by C4_1_IndianBodyguard.sdl:54 after the idol cutscene, cleared
   by C4_1_IndianGuard.sdl:26 in its constructor; IndianChief.sdl:45 needs it before his dialog, the only path to
   SetMissionStatus 1 + MSG_TerminateLevel (line 94). A save after the idol cutscene: the chief may never talk.
   Medium-high (the bodyguard sets it only in his Eating state, with the idol already handed over).

Breaks a goal or adds a fight:
3. C2_1 scene int Warehouse (random 1-3, LevelControl2_1 constructor 0x0fcfaa30): rolled again on a load. Ivan's int
   members come back with the old roll, his string members and the guards' / suitcase placement follow the new one: about
   2 in 3 loads split the deal across two warehouses. Medium.
4. C1_4 scene int SafePosition (random 1-4, C1_4_JadeFigure.sdl:30-59): the jade and its safe move after a load; the CIA
   agent already named the old room; opening the old safe sends C1_4_Alarm (C1_4_Safe.sdl:102-116). Not a hard block.
5. Elevators (ElevatorHouse in C0_1, C1_1, C1_4, C3_1, C5_1, C5_2: +0x4c state, +0x54 target height): the car is back
   at its start floor; anyone saved in the car on another floor is placed in an empty shaft. The "no save while moving"
   guard (saves.rs el_moving) is only on with [Elevator] BodyRide=1. Medium-low.

Lenient / cosmetic:
6. C2_2 CarBombControl2_2 (+0x2c placed, +0x2d detonate asked): not saved, but the scene int CarBombArmed is, so Boris
   still reaches OnDead (ArmBomb2 + BorisKilled; then this fix keeps the bomb). Lost: the car explosion, the place-bomb
   prompt comes back. Cosmetic.
7. C1_2 car bomb: LevelControl1_2 is covered by LC_FIELDS; the mission control's bBombActivated / the limo's
   bCarExploded restart (limo drives Track1 again). A later remote still detonates; "target left the area -> failed" is
   lost (lenient). Medium.
8. Lost fail status / timeout (C1_4 HerbShopOwner / CIAAgent, C2_1 Stripper / Ivan, C4_1 Brother / Chief) and C1_1
   LevelControl +0x1dd (negotiator dead, not in LC_FIELDS): a failed or timed mission comes back alive. Lenient.
9. Harmless or cosmetic: C2_2 EngineControl2_2 (state in scene ints, restored), C5_1 SWAT go signal (teams wait for 47
   to re-enter the box), LC5_1 +0x1d8 music, C1_1 helicopter / limo, C1_3 +0x204, C2_1 gates (come back open), trains,
   DasBomb, intro one-liners, LC3_1 / LC4_2 / LC5_2, plants. Not checked: C5_2 BarCodeScanner, C3_1 MetalDetector.

Ranking: C4_3 plane > C4_1 chief > C2_1 warehouse > C1_4 safe > elevator floor > the rest. No fixes made.

## 4. Tests

- tools/tests/test_bomb_save_units.py (static): 13 unit tests of bs_pure.rs. 12 PASS at 626025c4; the OLD_HOLD change
  (5 s for a save without the values): 13/13 PASS on 12-25.
- tools/tests/test_saves_c2_2_bomb.py (one game): old save (mirror off: c47menu_bomb_save 10) -> armed again on
  its own clock; new save -> the saved time, the clock runs; DisarmBomb + ShipSecured (sent by the plugin on the game
  thread, c47menu_bomb_save 21 / 22) -> the mission ends in success. mutate MUTE_ALL. Boris is killed with the Die
  native; if his OnDead does not arm the bomb, the plugin sends what OnDead sends (c47menu_bomb_save 20).
  Since review 12-25: 2b, F9 twice in a row (armed again with the saved time, a new copy seen); 4, the bomb goes off
  (c47menu_bomb_save 23, warning index 5), F11 F11, and in the fresh copy the index starts at 0 and the first warning
  comes at 180 s (index 1); step 3 then runs in that copy. The saved time is bounded by the mirror read before and
  after F5 (f5 waits 1.5 s); the restart is seen by airport.rs am_level_seq (c47menu_bomb_save 5): F11 in C2_2 logs
  only "Push Scene C2_2_Laptop", no "Prescene push" line.
  12-25 results: PASS 26/26 (restored 226 s, saved 224..226; index 5 -> 0 -> 1). --stock: FAIL at every re-arm check,
  and the restarted copy keeps index 5 the whole time (no warning at 180 s) - the review's fault, seen in the stock game.
- Not covered by a test: that the Disarm action is really on screen (only its message is sent); a screenshot at the
  bomb would show it.
