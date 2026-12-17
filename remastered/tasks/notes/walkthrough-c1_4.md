# C1_4 (The Lee Hong Assassination): mission flow, the engine state per step, a cheat-free headless driver (2026-12-03)

Sources:
- The web walkthroughs, summarised in `tasks/notes/walkthroughs.md` (all 13 missions).
- The C1_4 level scripts, read from the clean install's level zip in a scratch folder outside the repo, and described
  here in prose.
- The C1_4 LevelControl message handler in HitmanDlc (0x0fcfa190, Ghidra export).
- tasks/notes/re-objectives.md.

**Nothing here was run in the game yet.** Game slots were busy (ship.lock), so the driver and the test are written but
not calibrated. See "Open" at the end.

## 1. The real flow, corrected against the scripts
The owner's order is right, with three corrections from the walkthroughs and scripts:

1. **A disguise comes before the brothel.** The guides take the sunglasses bodyguard's suit in the restaurant toilets
   first: wire him, then take his clothes.
   - The bartender's brothel flyer is optional.
   - Talking to the bartender twice also sets HitmanKnowsOfCIA, which only changes Lei Ling's last lines.
2. **The waiter isn't followed to a backroom.** The men's room box calls a waiter in: the waiter script's toilet
   check-inside handler forces DoToilet so 47 doesn't have to wait. 47 strangles him there.
3. **Serving the soup kills the bodyguard Tzun (the food taster), not Lee Hong.**
   - Tzun's DinnerCheck runs when 47 in a waiter outfit, carrying the SoupBowl, walks into his box at the table. It
     plays the PoisonZun cut sequence, then:
     - Lee Hong gets SpawnHQ and flees to his HQ.
     - Every guard on the target list gets C1_4_Alarm.
     - 47 is handed the Hardballer.
   - Lee Hong must still be killed afterwards: in his HQ, on the 2nd floor, in a small office. Then escape to the boat:
     the exit box plays the boat cut sequence once all four Status* ints are 1.

The safe is **random per run**:
- The jade figure's script draws System.Random over 4 positions and writes scene int `SafePosition`: 1 brothel,
  2 VIP, 3 guard quarters, 4 storage.
- Lockstep games draw random numbers from game time, so a lockstep run is repeatable.
- Each safe door (SafeDoor01_00 / _04 / _01 / _03) checks that number when 47 opens it.
- Opening a safe without the SafeCombination item, or the wrong safe, sends C1_4_Alarm to the safe's guards.

Nothing in the flow is clock-based. Lee Hong and Tzun go to dinner when the herbalist puts the poison on the table:
after the jade is handed over, his PlacePoisonOnTable sends GoToDinner to both, and ServeSoupPosition to the chef.

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes |
|---|---|---|
| flyer | AsianBartender | Talk 1 or 2 (which first is a per-run choice) gives the BrothelInvitation item. He detaches it from his hand onto the bar, and 47 picks it up (script event SCR_PICKUPITEM). The other talk sets scene int **HitmanKnowsOfCIA = 1**. After both, his dialog is disabled |
| suit | AsianBodyguard_Young_sf_strg_ToiletLobby | His death runs being.sdl's Dead state: scene bool `b<name>` and body count (re-objectives §5). 47's outfit becomes his (hero vfunc 0x508; global/scene string strHitmanDress). The body stays where it fell |
| madame | BrothelMadame | Her int iHitmanDialog goes 0 to 3 (Welcome1..3; dialog disabled at 3). Each talk's end sends **GoToRoom** to Lei Ling (iPositionState 0, state EscortHitmanToRoom); the Madame walks to her room |
| lei_room | Concubine (Lei Ling) | EscortHitmanToRoom* to **WaitingInRoom**: iPositionState 2 (her member block +0x2ec, measured by test_saves_c1_4). The talk there (DialogInRoom, iDialogState 2) sends HitmanTalkedToLing to the Madame and **unlocks the outside door** (ForceLock 0 on refDoorOutside). At the dialog end: iPositionState 1, **bOverrideNeutralStuff = true** (from now on she ignores shots and bodies), EscortHitmanToLadder |
| ladder | Concubine | EscortHitmanToLadder* to WaitingAtLadder (iPositionState 3). 47 entering the ladder box (CheckInsideEnter) plays CutSeq_Ladder, which ends with **iPositionState 4**. 47 and Lei end up over the wall |
| safe_code | Concubine + LevelControl | DialogOtherSideRoof: the SafeCombination item goes to 47 (it existed from the start, owned by her). Also sets scene int KnowsSafeCombination = 1 and iDialogState 3. At the dialog end she sends ObjectiveCompleted **FindSafeCombination**, scene int **StatusSafeCombination = 1**, and plays the goodbye cut sequence; she leaves (LeisExit). **Engine side, the level's C++ message handler:** 47 picking up SafeCombination ALSO sets FindSafeCombination done and StatusSafeCombination 1, and toggles the lock flags of the 4 safes. Dropping it undoes both (FindSafeCombination 0, StatusSafeCombination 0). So whether 47 holds the item IS the objective state |
| cia | CIAAgent | Talk (Dialog state): scene int **StatusSafeLocation = 1**, and the jade gets ShowOnMap. His line names the safe from SafePosition. Then a cut sequence frees him; state Leaving: he runs to PosPreExitCia2, is moved to the exit point, **hidden, and his script terminates**. If he dies: mission failed and MissionTimeout 120 |
| safe_open | the right safe door | OpenDoor2 to TryOpeningDoor to OpenDoorSuccess: the jade gets **ShowJadeFigure** (unhidden), ObjectiveCompleted **FindSafeLocation**, the door gets **ForceOpen71** (stays open), StatusSafeLocation = 1 (again). On a wrong safe or no combination: C1_4_Alarm to the guards |
| jade | FigureJade (item) | Picked up: in 47's inventory. The hero script sends IngameBriefing 1 once (its bool bBriefingFigureJade) |
| poison | HerbalShopowner | Talk while 47 holds the jade (Dialog_JadeFigure): ObjectiveCompleted **DeliverJadeFigure**, scene int **StatusJade = 1**, his dialog disabled. Then PlacePoisonOnTable: iPoison 1, then 2. The hidden BottleFoodpoison he owned from the start is unhidden, put at PosFoodPoison and its owner cleared. **The jade is transferred from 47 to him.** He sends **GoToDinner** to Lee Hong and Tzun, and **ServeSoupPosition** to the chef, who passes GoToDinner to the restaurant list and walks to Stove01. 47 picks up the poison: IngameBriefing 2. **Engine side:** holding BottleFoodpoison sets LevelControl +0x1d9, and with the other flag (+0x76) set it **enables the AllLevels/Actions/PoisonFood action** on the bowl. Dropping the poison disables it |
| waiter | AsianWaiter_Yellow / _Green | DoToilet, then strangled: dead (b<name>, body count). 47's outfit is AsianWaiter_Yellow or AsianWaiter_Green |
| soup | AsianChef + bowl | In waiter clothes, with the poison, inside rAreaKitchen and seen by the chef: CheckHitman, then ServeSoup (the Soup talk; bTalkedServedSoup). The PoisonFood action on the bowl sends Event_PutPoisonInFood to the chef: bPoisonDone and the cut sequence. The bowl stdobj is **hidden**, and the SoupBowl item (refSuperBowl, hidden at level start) becomes 47's, **in his right hand** |
| serve | ZunTheBodyguard, TriadLeader | Tzun at the table (bAtDinnerTable), 47 enters his box: DinnerCheck to PlayCutSeq_PoisonZun. **SoupBowl detached, hidden and ownerless.** Lee Hong gets SpawnHQ (back to the HQ: state Idle, HQ walk). C1_4_Alarm goes to the target list. The Hardballer is unhidden and goes to **47's hand**. Tzun is **Killed**. If 47 is not in waiter clothes or has no soup, Tzun attacks instead |
| (later) | TriadLeader | His OnDead: ObjectiveCompleted **EliminateLeeHong**, scene int **StatusHong = 1**. The chef also sets StatusHong on his ActorDead. The herbalist disables his dialog and, if 47 still holds the jade, takes it then |
| (exit) | hero script | CheckInsideEnter on the exit: if all four Status ints are 1, SetMissionStatus 1, the boat cut sequence, then ExitBoxActivated |

So a save of C1_4 must bring back, beyond positions and the living / dead:
- **Scene ints:** StatusJade, StatusSafeCombination, StatusSafeLocation, StatusHong, SafePosition, HitmanKnowsOfCIA,
  KnowsSafeCombination, and the restaurant ones (HitmanNotAllowedHere / HitmanInRestaurant / Hitman_Warnings /
  WarningPending; float LastWarning).
- **The objective table:** 4 entries.
- **Items:**
  - Their owners and hidden flags: invitation, SafeCombination, FigureJade, BottleFoodpoison, SoupBowl, Hardballer.
  - **Whose hand** holds them: the soup, the Hardballer.
- **Hidden objects:** the jade figure until the safe opens; the kitchen bowl after the poisoning; the CIA agent after he
  leaves.
- **Door locks:** the brothel's outside door after the room talk; the safes (ForceLock / ForceOpen71).
- **The LevelControl flags** +0x1d9 / +0x76: the PoisonFood action enabled. These are C++ members, not in any script.
- **Script ints / bools:**
  - Lei Ling: iPositionState, iDialogState, bOverrideNeutralStuff.
  - The Madame: iHitmanDialog.
  - The herbalist: bJadeDone, iPoison.
  - The chef: bTalkedServedSoup, bPoisonDone.
  - Tzun: bAtHQ, bAtDinnerTable, bCutSeqDone_PoisonZun.
  - The hero script: the two IngameBriefing bools.
- **States:** Lei (WaitingAtLadder etc.), Lee Hong / Tzun (SittingIdle vs HQ), the CIA agent (terminated).

The saves session's v2 restores members and exact states (`[Saves] Members / ExactStates / IntMembers`). The
LevelControl flags and the item hand / owner / hidden state are the parts most likely missing: the walkthrough test
checks them through their effects.

## 3. Navigation with real input: room / doorway graph (re/levelnav.py)
- The level data has 168 ZROOM objects and 437 ZGATE portals.
- Each room lists its own gates, and gate names repeat between rooms. Two gates of different rooms within 60 cm are
  the two sides of one doorway; an unpaired gate takes the nearest other-room gate within 150 cm (the herbal shop's
  is 116 cm off).
- **C1_4: 116 rooms in one connected graph** (the rest are single scenery rooms).
- Routes from the offline `--plan` (`python re/walk_c1_4.py --plan`) match the walkthroughs:
  - bar → toilet lobby through Bar2 / Corridor01;
  - up to the brothel through HallRoom / CenterRoom;
  - the CIA agent down BasementStairs02 to Basement_Torture01 (the guides' "narrow stairs, left, left");
  - the storage safe through LargeStorageRoom;
  - the VIP / guard-quarters safes through the Lobby, VIP corridor and fountain.
- **To check in game:** two plans cross RoofTop between floors (brothel safe → herbal shop through MadameHQ > RoofTop >
  Restaurant1). That may be a false doorway pairing across floors.
- Room boxes are the bounding boxes of everything under the room, so they overlap. A point is in the smallest box that
  holds it.
- Within a room 47 walks straight. The walker backs off and side-steps when stuck.
- The engine's own pathfinder data (ZPathFinder2 `PathInfo`):
  - It is 1 MB: a room table of 112 rooms by object id, then per-room data with 25 cm resolution.
  - Not decoded. Decoding it would give exact walkable cells, the right fix if furniture keeps blocking the walker.
  - The engine's RequestPath (0x0fdd3260) is asynchronous (queued, answered by message), so it cannot simply be called
    from Python.

## 4. The driver and the test
- **`tools/re/walk_c1_4.py`**, steps: start, flyer, suit, madame, lei_room, ladder, safe_code, cia, safe_open, jade,
  poison, waiter, soup, serve.
  - Options: `--until STEP`, `--keep-saves` (F5 after each step, copied to `re/headless_runs/walk_c1_4/<step>.sav`),
    `--from STEP` (that file back as the quicksave, F9, go on), `--shots`, `--plan`.
  - **Input only:**
    - W / back and run;
    - mouse turn;
    - E (action: talk, pick up, open the safe, the poison action);
    - PageDown + click (the item menu: the fibre wire);
    - left button (the strangle);
    - T (take clothes: c47menu TakeClothesKey);
    - F5 / F9.
  - **Reads only:**
    - 47's position and facing;
    - characters by object name, their positions, script state names (vm+0xb9), dead flag (+0x76e) and Lei's
      iPositionState;
    - scene ints (store vfunc 0x9c);
    - the objective table (0x0fd23720);
    - the inventory (MSG_GETINVENTORYLIST);
    - the outfit (vfunc 0x508).
    - No state is written, no cheats.
  - `checks(w, step)` = section 2 as assertions, used by the test.
  - **Needs:**
    - The c47menu plugin: the main checkout's build by default, or `--asi`. Its saves are needed for F5 / F9 /
      `--from`, and T for taking clothes.
    - The real menu route (level list row 4), Easy.
    - **47's starting loadout must include the fibre wire.** The briefing laptop's equipment is the profile's.
- **`tools/tests/test_saves_walkthrough_c1_4.py`:** for each step N, play N, F5, play N+1, F9, then N's checks must hold
  again. Then N+1 is replayed from the loaded state, so every save comes from a state reached by playing. It also takes
  `--until` / `--from`. RUN_ALONE.

## 5. Open (first calibration run, in this order)
1. Steering constants: TURN_PX_PER_DEG, FACE_TOL, the stuck rule. Measure on the first leg, bar → toilet lobby.
2. `talk()`: does E open every one of these dialogs (bartender, Madame, Lei, CIA agent, herbalist)? Or is the
   context menu needed? Dialog lines advance on their own timers, so the driver only waits.
3. Strangle timing (fire held 0.6 s) and the approach distance. Taking clothes needs the context menu to have entries:
   test_take_clothes tilts the view; the driver looks down 120 px.
4. The ladder box (walk into Lei's spot), the safe facing (toward the jade spot inside), **the bowl's spot** (not in
   the level data by name; the driver tries the three stoves), and the serve box at Tzun's table.
5. Guards: in the suit, the brothel and restaurant guards should let 47 pass. Trespass warnings or attacks would break
   the walk. Watch the HUD keys (g.capture_text).
6. Whether the RoofTop hops in the plan are real doorways.
7. Then `walk_c1_4.py --keep-saves` end to end, then the test.

## Calibration runs (2026-12-03, saves build cd498a6 c47menu.asi snapshot)
What the first in-game runs found and what changed (walklib / levelnav / walks/walk.ini):
- Mouse look in lockstep: several posted moves in one frame are not all read in that frame and leak into the next
  walk. `Walk.look()` now posts one move (look_step_px) per frame. Measured turn rate: 30 px per degree
  (was guessed 8). Walk direction = yaw + 180 (`walk_heading_offset`, a constant now: re-measuring it after a load
  bumped into a door and inverted steering).
- Room boxes overlap a lot outdoors (C1_4 RoadOutside09 covers half of RoadOutside07a). The walker remembers the room
  it entered through the last doorway, keeps it while inside its box, and otherwise prefers that room's neighbours.
- Doorways are crossed square to the wall (points 90 cm before / after along the normal); a doorway already passed
  is skipped when re-routing.
- Stuck = no progress towards the point (not "no movement": 47 slid along a woman in the bar archway). Recovery:
  face the nearest door object and press use, then back off, wait, side-step.
- `approach` walks on along the route for reroute_secs between re-routes; approach_secs 300 (the street to the bar
  is ~120 m of route).
- Loadout: walks/loadout.ini ticks laptop Equipment rows (C1_4: Fibre wire, y 145). The wire is `PianoWire` in the
  inventory and `CloseCombatPianoWire` in the item menu.
- Strangling: guards attack anyone they see armed (Guard.sdl ValidateAttackForGuard: IsObjectArmed), and the wire
  counts. The wire is drawn only once 47 is behind the victim, and fire is held until he dies. Characters' facing is
  NOT readable yet: no ZT1Obj matrix (+0x8c4) on them, the track-link geometry has only a position at +8, so
  `behind()` tries the far side first, then the sides. Run result: the toilet-lobby bodyguard still sees the wire and
  kills 47 (see the later entry below).
- Results: start OK, flyer OK (253-400 s game time), suit FAILS (above).
- Later the same day: facing now comes from the level data. A standing character faces the yaw of the plain ZSTDOBJ
  spot he stands on (his guard point: C1_4 ToiletLobby, yaw -130 -> facing 50), else his own placed yaw. 47 goes
  round to the back via the near side; a guard remark (RRBark, rr_small_talk: he turns to 47) is waited out first.
  Run: 47 behind him at 104 cm, guard calm (Guard state), but 47 still died while closing in with the wire drawn
  (Witnesses 1, Spotted 1). Now the wire is drawn only once 47 is within strangle_cm, by the quick key 1 (item
  menu as fallback). Not run yet (ship.lock).
- The item-menu "empty after F9" was a test reading bug (saves session): walklib.item_bar reads the bar from the
  Inventory_Select child (+0xc) now; checkpoint runs (--from) work again.
- Handed to account 2 (A2) on 2026-12-03 evening.
- Saves bug found and sent to the saves session: after F9 the item menu holds only InvNothing (inventory intact), so
  nothing can be taken in hand after a load. Repro: re/headless_runs/repro_itemmenu.py (local, untracked).

Tests to run after a fix:
- `python re/walk_c1_4.py --until suit` (no load) until the suit step passes, then on through the steps.
- `python re/headless_runs/repro_itemmenu.py` with the fixed saves build, then `--from flyer --until suit`.
- `C47_WALK_ASI=<saves asi> python tests/walkthrough/test_saves_walkthrough_c1_4.py` once all steps pass.
