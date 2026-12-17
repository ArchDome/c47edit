# C2_1 (Gunrunner's Paradise): mission flow, the engine state per step, walk data (2026-12-03)

Sources:
- The web walkthrough summary in `tasks/notes/walkthroughs.md` (C2_1 section).
- The C2_1 level scripts (Ivan, GangCar, Stripper, Bartender, the DutchGangMemberGuard family, Doberman,
  HitmanStartDialog), read from the clean level zip in the gitignored `tools/re/headless_runs/scripts/C2_1/`.
- `tasks/notes/re-objectives.md` (C2_1 row) and `tools/rr_ivan.py` (the mod's Ivan changes).
- Object names and spots: `python tools/re/levelnav.py <C2_1.zip> --find ...`.

**Nothing here was run in the game yet.** Walk data: `tools/re/walks/C2_1.ini` (driver `tools/re/walk_c2_1.py`).

## 1. The real flow, corrected against the scripts
The guide's order holds in outline, with these corrections:

1. **Who is who.** The level calls the six counted gang members `DutchGangmember01`..`06` (small "m"):
   - 01 guards the strip-joint door and the red gang car (script DutchGangMemberGuard01, door ref DoorStripJoint).
   - 02 stands inside the strip joint (DutchGangMemberGuard02).
   - 03..06 wait in the warehouse (DutchGangMemberGuard03..06), with the dogs `Doberman0`..`5`.
   - The street gangs are separate characters: `Gangmember01..06` at the two burning oil barrels (script
     DutchGangMember_Barrel) and a patrol (group Patrolling, which reuses the names Gangmember01/03/05).
   - The dancer is `Stripper`, the bartender `SleazyBartender`, the buyer `Ivan`.
2. **The warehouse is random.** Scene int `Warehouse` (1, 2 or 3) is set by the level's C++ code. Every script
   reads it at start: the gang car's track (GangPath_A/B/C), Ivan's car path, the guard and dog poses
   (EnemyPoses\WareHouseN\...), and where the money case lies (Ivan's Init moves the level item `Suitcase` to
   WareHouseN\PosSuitcase). The track levers the guide mentions do not appear in any script: the car path is
   fixed by `Warehouse` at load. The walk skips the levers.
3. **The gang suit opens the strip joint.** DutchGangmember01 protects DoorStripJoint. If 47 is seen opening it in
   anything but DutchGangMember_01 / _02, he gets up to three warnings, then an attack.
4. **The bartender is optional.** His talk only disables his own dialog. The dancer is the one that matters.
   Her dialog is enabled only while 47 is inside both the StripJoint and DressingRoom boxes.
5. **The dancer's show starts the car.** After her talk (Stripper DialogEnd 1) she walks out and talks to
   DutchGangmember01 (dialog 2). He gets MSG_StripperStart2, unprotects the door and watches her pole dance behind
   the joint (state WatchStripper). At her MSG_StripperEnd, or after 30 s, he switches to DriveToWarehouse:
   he calls DutchGangmember02, both get into the gang car (hidden while riding), and it drives to the warehouse.
   There they walk to Pos1 / Pos2 (states Guard_Warehouse and Guard).
6. **Planting the transmitter on the car is optional for the result.** GangCar's "attach" action completes
   objective GangCar. But the C++ handler of message AttachTrackingDeviceSuitcase completes **both** Suitcase and
   GangCar. The car plant only tells a human player which warehouse it is, and the transmitter would then have to
   be taken back off the car at the warehouse (an action on a moving car the driver cannot target by name). The walk
   reads `Warehouse` instead and keeps the transmitter.
7. **All six Dutch gang members must die.** Ivan counts ActorDead events of names containing "DutchGangmember"
   from 6. At 0 he starts WaitForWarehouse: the HUD says he arrives in three minutes, and he drives in after
   10 + 10 + 110 + 30 = 160 s. Killing 01 / 02 before they are in the warehouse sets mission status 0 (their
   InWarehouse flag is false). That is why the show comes first.
8. **The deal.** Ivan leaves his limo (Car_05_LimoWhite, unhidden when he starts driving) and walks to his deal
   spot (CompleteDeal). If he sees 47 he walks up to him (CompleteDealWithHitman), talks, then plays the money
   transfer cut sequence and completes objective **Ivan**. At the cut's end he takes 47's SuitcaseMoney (or the
   level's case if 47 has none). If the case holds the transmitter, his LeaveDeal sets mission status 1, otherwise 0.
   Then he sends MSG_TerminateLevel about 10 s later. If 47 is not seen within 60 s, Ivan leaves without the case:
   the mission fails.
9. **Failures:** Ivan attacked or dead (fail, MissionTimeout 10); the dancer dead before her show is done (fail,
   MissionTimeout 120).
10. **The mod changes Ivan** (`ivan_lines`, `ivan_body_reaction`, both on): once he has reached the deal spot, he
    reacts to Dutch gang bodies he sees (Spot_Body, then LeaveDeal = failed mission). If 47 carries no
    SuitcaseMoney after the talk, Ivan waits 30 s for it, then takes the level's case. So 47 should carry the case,
    and the bodies should be out of Ivan's sight.

Start loadout: the level gives the GPS-Transmitter (GangCar.sdl looks for it on 47). The receiver (GPS-Reciever)
is the map aid. The walk also needs the fibre wire and a silenced pistol (shop mask: Hardballer, Beretta SD).

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes | driver checks |
|---|---|---|---|
| start | level | scene int Warehouse (1-3), Ivan hidden (Init), his limo hidden, the case moved to the warehouse, gang car track set | dress Hero; has GPS-Transmitter; scene Warehouse >= 1; no objective done |
| suit | a patrol Gangmember | dead (scene bool b<name>, body count); 47's outfit = DutchGangMember_01 or _02; the body stays | !dress Hero |
| stripper | Stripper, DutchGangmember01, SleazyBartender | Stripper bHitmanDialog false, dialog disabled, DialogNumber 2; bartender dialog disabled (Msg_StripperDoneHitman); 01: bGuardingStripjoint false, door unprotected, state WatchStripper | state DutchGangmember01 WatchStripper (until car) |
| car | DutchGangmember01 / 02, gang car | Stripper bDone true. 01 / 02 hidden and riding, then shown at the warehouse: InWarehouse true, GuardPoint = Pos1 / Pos2, states Guard_Warehouse / Guard. Gang car moved along its track | state DutchGangmember01 Guard_Warehouse (until clear); 01 and 02 alive |
| clear | gang 01-06, dogs, Ivan | 12 deaths (b<name> bools, body count); Ivan GangMemberCount 0, state WaitForWarehouse (its sleep timers are mid-way) | dead x12; state Ivan contains "Warehouse" (until deal) |
| case | SuitcaseMoney, GPS-Transmitter | the case in 47's inventory; the transmitter inside it (Item.Contents); objectives Suitcase + GangCar; the PlaceTrackingDeviceSuitcase cut sequence | has SuitcaseMoney (until deal); obj Suitcase; obj GangCar |
| deal | Ivan | limo unhidden and driven; Ivan's dialog; objective Ivan; the case transferred to Ivan and in his right hand; LeaveDeal (hidden, rides); mission status 1; level ends | obj Ivan; !has SuitcaseMoney |

Not checkable by the driver yet:
- **Ivan's countdown position** (WaitForWarehouse sleeps): a load must resume the 160 s, not restart or skip it.
- **The transmitter inside the case** (Item.Contents). Whether the inventory list still shows GPS-Transmitter after it
  goes in is unknown, so no check on it after `case`.
- **Hidden flags:** Ivan, his limo, 01 / 02 while riding, the gang car's track position.
- **The strip-joint door protection** (ProtectDoor / UnprotectDoor on DoorStripJoint).
- **Script members:** 01 bGuardingStripjoint, iWarnings; Stripper bDone, DialogNumber, bHitmanInDressingRoom;
  Ivan GangMemberCount, TrackingDevice, bLookingAtBody (and the mod's bRRAtDeal / bRRDealDone); dogs bAttackOnSight.
- **The mission status** value (0 after an early gang death, 1 at the end).

## 3. Navigation notes
- C2_1 is mostly outdoors. The level data has gates only inside buildings: the strip joint is a 5-room group
  (StripJoint, DressingRoom, StageExit, Toilet, GangHQ). Every outdoor area is its own room with no doorway.
  `walk.py C2_1 --plan` therefore prints NO PATH for the outdoor legs. The walker now walks those in a straight
  line, so the ini puts PathFinder_Pos_* points (the level's own pathfinder markers) between them.
- Route: start (21099, 2995) > PathFinder_Pos_#16 (patrol area) > #11 > #12 (the street at x 12000) > Door_01
  (strip-joint front door) > Pos_Floor > StripperCoffeeBreakPos (dressing room) > back out > #1 > #27 > the
  warehouse wait spot (bound from `Warehouse`: #2 for warehouse 1, #37 for 2, #0 for 3) > PosSuitcase > Pos1.
- **Data oddity:** the three EnemyPoses\WareHouse1/2/3 groups read back with identical world positions, all at the
  east warehouse (Warehouse3InsideBox, about 21700, -11790). The InsideBoxes do differ (warehouse 1 at about
  120, -10440; warehouse 2 at 8500, -20810). Either the poses really are copies (then every enemy and the case stand
  at warehouse 3 whatever `Warehouse` says), or the reader misses a group offset. PosSuitcase and Pos1 are first-of-
  name, so they are warehouse 3's spots.

## 4. The driver
`tools/re/walks/C2_1.ini`, run by `python tools/re/walk.py C2_1` (or `walk_c2_1.py`).
Steps: **start, suit, stripper, car, clear, case, deal**.
- suit: walk to the patrol, wire the nearest of Gangmember01/03/05, take his clothes (T).
- stripper: in through Door_01 (action key: the door guard opens it for the gang suit), dressing room, talk to the
  Stripper, wait until DutchGangmember01 watches her show.
- car: wait for DriveToWarehouse, bind the wait spot from `Warehouse`, walk there, wait until 01 stands guard there.
- clear: twelve rounds of "nearest living dog or Dutch gang member, shoot it" with the silenced Beretta.
- case: pick up SuitcaseMoney at PosSuitcase, use the GPS-Transmitter, wait for objective Suitcase.
- deal: case in hand, stand at Pos1 (next to Ivan's spot), wait for objective Ivan, then for the case to go.

## 5. Open (guesses to calibrate in the first run)
1. **The suitcase action.** How 47 puts the transmitter in the case is not in any script (C++ message
   AttachTrackingDeviceSuitcase). The walk guesses: select GPS-Transmitter while carrying the case, action key.
   It may instead be an action on the case on the floor (then: use GPS-Transmitter PosSuitcase before picking up).
2. **Ivan and the bodies (mod).** With ivan_body_reaction on, Ivan leaves (failed mission) if he sees a Dutch gang
   body after reaching his spot. The walk has no way to move bodies. If it fails here, kill 03-06 away from Ivan's
   line of sight, or run this walk with the switch off.
3. **Warehouse spots.** The identical EnemyPoses positions (section 3), the three wait spots, and whether 47 at
   PathFinder_Pos_#0 is outside the dogs' trigger box (Doberman2 stands about 15 m away).
4. **Duplicate names.** The patrol and the barrel groups share Gangmember01/03/05. The driver's character table
   keeps one per name, so `nearest` may pick a barrel man in a group of three (witnesses). Patrol start spot
   (16100, -2100) is from the level data.
5. **Start loadout:** needs lists PianoWire and GunBeretta92_Silenced. The default briefing equipment may
   hold only the Hardballer: then buy the Beretta in the laptop or change the weapon in `clear`.
6. **Door_01:** that it is DoorStripJoint, and that the action key there sends ProtectDoorOpen to the guard.
7. **Timings:** talk 90 s; WatchStripper within 120 s; the drive to the warehouse within 400 s; Ivan's 160 s plus
   his drive within the 420 s wait.
8. **Shoot-out:** twelve targets in a box where 03-06 call NewTarget on 47 at once. Damage on Easy may still kill 47.
9. **The end:** the level ends about 10 s after the case changes hands, so an F5 after `deal` may land in the exit.
10. NO PATH legs (all outdoor, walked straight): patrol > Door_01, joint door > inside, inside > outside,
    #1 > #27 (HarbourSection_02), #27 > the warehouse.
