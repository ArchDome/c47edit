# a3-save-state: missions a load could no longer finish

Branch a3-save-state off main 8b68703e. Code: plugins/c47menu/src/save_state.rs + ss_pure.rs; wiring: one call in saves.rs
(sv_place_living, right after ms_restore) and sv_saved_int (the loading save's scene int), one `mod` line and one init
call in lib.rs, one frame call in overlay.rs. Hooks: LevelControl2_1 / LevelControl1_4 Init (vtable slots), the SetRefPosition
native's thunk (patched only when a C1_4 load needs it). Tests: tools/tests/test_save_state_units.py (static), test_saves_c4_3_plane.py,
test_saves_c4_1_chief.py, test_saves_rolls.py (games, NOT RUN). Nothing seen in a game yet; not compiled until the PC
is free (see the end). Builds on the survey in a3-bomb-save's notes §3.

## 1. The two blockers (sent to the coordinator; the owner was warned)

### C4_3, the escape plane - high confidence
- C4_3MissionControl.sdl runs on 47's own Ground (object 1715, ZT1OBJ "Ground" under Characters/Jungle, also the drug
  lord's LevelControl ref). Its constructor hides the FlyPlane action of PiperCherokee_01 (object 7784, ZGEOM_Action);
  OnTargetAccomplished counts DrugLordKilled (DrugLord.sdl:122, his OnDead) and ItemActivateConfirmed (the lab remote,
  which it then destroys) and shows the action at 2.
- LevelControl4_3 (vt 0x0feb2b74, handler 0x0fd01c80): LabDestroyed -> +0x1e0, DrugLordKilled -> +0x1e1; at the end
  0x0fd01d10 success needs both. Both are in saves.rs LC_FIELDS, so they come back.
- The saves keep scripts of skeleton characters only (saves.rs:592-596), so the count comes back 0, and neither event
  comes again. BAD: any save after the first of the two targets, up to boarding. FINE: saves before both.
- Not checked: a save after planting the lab bomb, before the remote (the remote is probably back in the inventory).

### C4_1, the chief - high confidence
- The chief's IsDialogPossible (C4_1_IndianChief.sdl:45) needs the scene BOOL CutSequenceHasPlayed. Every IndianGuard
  constructor clears it (C4_1_IndianGuard.sdl:26); only the bodyguard sets it, at the end of the idol cutscene, when he
  takes the idol (C4_1_IndianBodyguard.sdl:53-61). The only success: the chief's second talk after BrotherIsFree
  (C4_1_IndianBrother.sdl:119; chief DialogEnd: SetMissionStatus 1 + MSG_TerminateLevel).
- The saves keep scene ints and floats, not bools (EngineData type table: "b" 0x0ff97b20, "l" 0x0ff97b48, "f"
  0x0ff97b5c; scene_walk takes l and f; the bool setter is store vfunc 0x5c(name, v), HitmanDlc 0x0fd0720a).
- BAD: any save after the idol is handed over, to the end. FINE: saves before (carrying the idol is fine).
- Also: LevelControl4_1's tick (0x0fd00c50) starts the idol cutscene when the scene int ShowCutSequence != 0 and its own
  +0x1e8 == 0, setting +0x1e8 and the scene int lHasidol = 1. ShowCutSequence and lHasidol are saved ints, +0x1e8 is not:
  after such a load the idol cutscene most likely plays again (47 without the idol).

## 2. The cures (single ones, plus a general one for bools)

Why not a general restore of non-character scripts: across all levels they are 47's Ground scripts (C0_1 MissionControl,
C1_2 MissionControl, C1_4 C1_4_Hitman, C2_1 HitmanStartDialog, C3_1 IntroSequence, C4_2 C4_2_Hitman, C4_3 MissionControl),
C1_4's safes and jade, C2_1's GangCar, C1_1 / C1_2 limos, C4_1's intro list, C5_1's SWAT / team / madman / lift /
trigger boxes. Most are intro or cutscene drivers whose states sleep and play sequences; keeping their members and states
needs new file data in saves.rs (others edit it) and replays sequences. Only C4_3's needs its state, and LevelControl4_3
already holds the same facts. So:

- Scene bools (general): save_state.rs mirrors every bool that changed since the level's start into a scene int
  "RRB_<name>" (the saves keep it); after a load (called from sv_place_living, right after the scene values and the
  LevelControl fields, before any script runs again) the bools are set back by the store's own setter. Not mirrored:
  LevelControl's per-body death flags "b<Name>" (one per dead, read by no script; the load's Die does not set them
  either) - otherwise a bloody mission could crowd the 128 scene values a save keeps. At most 32 mirrors. Stock scripts
  read only C4_1's five bools and C3_1's DentistQuietDead. A save without mirrors loads as before.
- C4_1: at the load, +0x1e8 = 1 when the saved ShowCutSequence says the cutscene was asked for (no second cutscene, old
  and new saves alike); for an old save, CutSequenceHasPlayed = 1 when the level had started the cutscene (lHasidol 1).
  So old saves made after the idol stay finishable too.
- C4_3: every 15th frame, with LevelControl4_3's lab and drug lord flags both set, the plane's action is shown (twice at
  most, 3 s after), as the mission script does at 2. Old saves too (the flags are in every v6 save).
- Messages from 47's geom (vfunc 0x270 / 0x26c, pop counts checked statically: test_signatures lines); events by name
  through vfunc 0x23c (matches the classes' short names: Inventory, SlidingDoor, ItemState, MsgForward, Action ...).

## 3. Random rolls (research by a helper agent, read-only; the hooks' targets checked by me in the disassembly)

Both rolls are scene ints written at the level's start through the store's vfunc 0x68. A save never held them: a save
keeps what differs from the level's start values, and the roll IS a start value. So every load rolled again.

- C2_1 "Warehouse" 1..3: LevelControl2_1's Init (vtable 0x0feb2584 +8 = 0x0fcfaa30, thiscall (a, b), ret 8) does
  rand % 3 + 1 (0x0fcfaace) and the store write (0x0fcfaafb). The gang's constructors (Guard / Barrel: WarehouseNr int,
  WarehouseName string; Guard01 sends the gang car its route once; Guard03-06 their posts), Ivan's start state (his path,
  the suitcase's spot, once) and the dog read it. After a load with another roll: ints come back (saved members), strings
  do not (fresh roll), so guards split between two warehouses, the car drives to the new one, and the suitcase may be
  the hidden original at the new spot while witems drops a copy at the old one (Ivan's ref is the original: medium-low).
- C1_4 "SafePosition" 1..4: C1_4_JadeFigure.sdl's start state (first script tick) does SwitchDist(Random()*4), then
  SetRefPosition (the jade into that safe) BEFORE SetSceneInt, then hides the jade. The safes read SafePosition only when
  used (IsThisTheCorrectSafe, TryOpeningDoor, the combination's YES/NO); the CIA agent's dialog reads it when he talks
  (and shows the jade on the map).

The fix (save_state.rs; old saves load as today):
- Mirror ints "RR_StRoll_Warehouse" / "RR_StRoll_SafePosition" follow the roll. First named RRR_*: written in the
  level's first frame, so the saves' start-value baseline (2 s in, or at a load in sv_place_living) held them and no save
  ever kept them (12-25 run: the hook's counter 0). saves.rs scene_capture keeps every RR_St* always (its first pass):
  hence the prefix, no change to saves.rs.
- 12-25 runs with headless lock=True rolled the same in every load and process, fix on or off - the harness's
  SEED_PATCH (random from game time). The stock game reseeds the engine's LCG (ZSysInterface vtable 0xf4, state at
  +0x3a37) every frame from rdtsc (System.dll 0x0ffb17a0 -> vtable 0xf0 with vtable 0x128 = 0x0ffb1740). So the fault
  was "not shown", not "not real"; test_saves_rolls now writes the original seed bytes back (see tasks/notes/README.md).
- Edge, written down only (coordinator 12-25): a scene BOOL a script changes within the first 2 s of a fresh level gets its
  RRB_ mirror into the saves' baseline the same way and is not kept until it changes again.
- C2_1: Init is hooked (slot checked first); while a load runs and the save holds the mirror, the saved warehouse is
  written right after the level's own roll - before any character is made (the constructors read it at once, so the
  shipped game must run Init first).
- C1_4: the jade places itself before it writes the int, so writing the int alone would make another safe "right" while
  the jade lies elsewhere. LevelControl1_4's Init is hooked; while a load runs and the save holds the mirror, it arms ONE
  redirect: GeomObj.SetRefPosition's native (thunk 0x0fcd7be0: mov eax,[ecx]; jmp [eax+0x54], the script's object in
  ecx) goes through a stub that keeps every register and the stack, asks ss_setref, and only when the object is the
  jade (a ZITEM named FigureJade) rewrites the one argument to the saved safe's spot object (C1_4_JadeFigure's imports:
  PosBrothel 1307, PosVIPArea 1304, PosGuardQuarters 1305, PosStorageRoom 1306 - read from the level data). The
  script then writes its own roll into SafePosition; the next frame sets the saved one over it (safe_fix).
  Coordinator's question (12-26): exactly one answer to the jade, nothing to anyone else, off if the jade never rolls:
  - nothing else: Random is not touched at all (a first version forced Random in a window: every script rolling then
    would have got the answer - dropped). The thunk is shared by other classes' vtables (other slots, other argument
    counts), hence the stub keeps the stack; for any object but the jade it changes nothing.
  - once: the first jade call disarms (ss_pure jade_call).
  - off: every LevelControl1_4 Init (a restart) clears it first; the load ending or being broken off (SV_LOADING 0)
    and 600 frames switch it off; in another level there is no FigureJade item and no LevelControl1_4.
  - If the spot object is not found, the call goes through unchanged (the fresh roll stays, as today).
- Not fixed: saves made before this branch (no mirror; no other part of a save tells the roll - C2_1's WarehouseNr sits
  in member blocks at script-specific offsets, C1_4's nowhere). They load as today.

C1_4's boat exit and the "right safe" (answer to the coordinator): the exit (C1_4_Hitman.PlayCutSeq_Boat) needs the four
scene ints StatusJade, StatusSafeCombination, StatusSafeLocation, StatusHong; the saves keep them (1 differs from the
start's 0). A wrong safe never clears one. StatusSafeLocation is set by the CIA dialog OR by the right safe opening. So a
re-rolled safe did not spoil the exit by itself; it spoiled the way there: 47 was told the old safe, the agent does not
talk again, a wrong safe raises the alarm, and the jade (StatusJade needs it) lay in the new one, found by trial. With
the roll kept this is gone for new saves. Jade already taken / in 47's pocket at the save: not affected (witems / ck_items).

## 4. Lifts (note only)

ElevatorHouse (C0_1, C1_1, C1_4, C3_1, C5_1, C5_2; vt 0x0feb0598, update 0x0fccb1a0): +0x4c state, +0x54 target height;
the car's height is not saved, so it is back at its start floor after a load. Anyone saved inside the car on another
floor is placed in an empty shaft. The "no save while moving" guard (saves.rs el_moving) is on only with [Elevator]
BodyRide=1 (default off). C5_1's ElevatorControl.sdl (not saved) runs again after a load and may send the lift back.

## 5. Tests

- test_save_state_units.py (static): ss_pure.rs.
- test_saves_c4_3_plane.py: drug lord dead -> F5 -> F9 -> the lab remote -> the plane shown -> 47 flies out.
  12-25 (with save-while-waiting's saves.rs applied, as C4_3 refused every save before it): PASS 9/9 - the action
  shown, 47 alive at the plane, Terminatelevel, then C4_3_Laptop -> C3_1_Pre -> C3_1. --stock: FAIL at "plane shown"
  (0) and "flew out": 47 died at the plane ("Hitman died", then Terminatelevel). An earlier --stock run had counted that
  death as a fly-out; the test now needs 47 alive ("invisible 1", health, "Hitman died") and prints the log lines.
- test_saves_rolls.py: C2_1 and C1_4 with the player's random seed (the harness's SEED_PATCH bytes written back): the
  roll, F5, six F9s. 12-25: PASS, kept 6/6 each. --stock: C2_1 1 -> 3,1,2,1; C1_4 4 -> 4,1,1,2 (FAIL).
- test_saves_c4_1_chief.py: idol cutscene (request 23 when no guard asks for it headless) -> old save (mirror off) ->
  F9 -> no second cutscene, bool back from lHasidol -> new save -> F9 -> bool from its mirror -> 47 by the chief: he
  talks after the loads (objective Idol Secured accomplished; checked that he had not before the save). 12-26: PASS.
  --stock (save_state off): FAIL at no second cutscene, bool back, bool from mirror, and the chief does not talk.
  **The mission's end after his talk was NOT reached in our test.** It needs the brother at ChiefMeetPoint; with the
  Colombians killed and the brother set Running he was still Running after 240 s (LookAround instead: he cowers
  again, as some Colombian on the map answers his question). The end is printed, not checked. Open, one --stock run
  later (bridge plans): do brother and chief reach ChiefMeetPoint without any load?
- The crash on the way (12-25): writing a bool through the store's set-by-name (vtable 0x5c) took the type from the
  name's prefix and crashed at enginedata+0x28bb8. save_state.rs set_bool now writes the bool's one byte directly.

## 6. Status and open points

- Compiled; unit tests and the three game tests above pass (12-25 / 12-26).
- 12-25 evening, save-while-waiting merged in (4522c6d0), one build: test_saves_c4_1_chief PASS (the chief's second
  clean run), test_saves_c4_3_plane PASS, test_saves_rolls PASS (6/6 on C2_1 and C1_4), test_saves_while_waiting PASS,
  test_saves_all_levels --levels C1_2,C3_1,C4_1 PASS (the general bool keeper on: every check green on all three).
- To see in a game: sus_hero_ptr inside sv_place_living (C4_1 looks LevelControl4_1 up through 47's events); the
  bodyguards' state re-entry after a C4_1 load (they may walk to eat once: cosmetic); a save made during a cutscene;
  that LevelControl2_1 / 1_4's Init runs before the first character constructor / the jade's first tick (inferred from
  the shipped game working); that SetRefPosition's `ecx` is the ZITEM itself (the item's vtable +0x54 is the item
  SetRefPosition 0x0fd66130, ret 4); that SV_LOADING is 1 while the restart builds the level (it is set before ck_start).
- The hooks have no ini switch of their own: they only act while a load of a save holding the mirror runs.
- When this branch meets save-scene-cap (204b8017, after the playtest; a save then holds up to 512 scene values):
  saves.rs sv_saved_int must read the count with `let n = sv_scene_n();` instead of the `spare[4]` line, else it
  misses entries past the 128th. A merge will not flag it (different lines).
