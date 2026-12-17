# C1_1 (Kowloon Triads in Gang War): flow, engine state per step, walk data (2026-12-03)

Sources: the web summaries in `tasks/notes/walkthroughs.md`, the C1_1 level scripts (read from the clean level zip
in a gitignored scratch folder, described here in prose), `tasks/notes/re-objectives.md`, `re/levelnav.py`.
Walk data: `tools/re/walks/C1_1.ini`. **Nothing here was run in the game yet.**

## 1. The real flow, checked against the scripts
- Characters (object names): `RedDragon_ChiefNegotiator` (the target, script C1_1_RedDragonNegotiator),
  `BlueLotusNegotiator`, `BlueLotusMember01`..`15` (gate, park, stairs and patrol guards) and
  `BlueLotusMember14_Heli` (the helicopter gunner).
- The objectives are made by the level's C++ control (re-objectives): **RedDragon** (open) and **BlueLotus**
  (starts done). The engine's ActorDead handler marks RedDragon done when `RedDragon_ChiefNegotiator` dies, and
  marks BlueLotus undone if `BlueLotusNegotiator` dies. The Red negotiator's constructor also asks the hero to
  create the RedDragon objective.
- Both negotiators arrive with cut sequences. Each waits for its CutSequence_End.
  - The Red one then sets the shared value RedHasArrived = 1, walks to his talk spot (PosNegotiatorRed, by the
    Buddha) and tells the Blue one ConversationBegin.
  - They bow and then switch between Talking and Listening for **120 s** of game time.
  - Then he leaves in Limo02 (state Leave), hides, and sends SetMissionStatus 0: **mission failed**.
- If he is attacked or sees an alarm (HelpMe / Flee), he runs back to the limo (state Flee). This also ends with
  SetMissionStatus 0. So the shot must kill him; a miss that hits near him fails the mission.
- The Blue negotiator's alarm sends Alarm to the helicopter controller (scene int **HelicopterController**). The
  gunner script waits hidden (state WaitForAlarm), then shows the helicopter and hunts 47.
- Park guards: after RedHasArrived, a 47 inside the park (shared value iHitmanInsidePark, set by the
  BoxGate*Entered boxes) is attacked on sight. Gate guards walk up to 47 when he enters a BoxGate* box, and attack
  after their warnings.
- The exit is the level's `ExitBox` on the south road. The C++ ExitBox handler gives the mission result.
- Quiet route used here: the guides' "pistol from outside the south entrance". We stand on the south road at
  `GateSouth`, outside every gate box, and shoot when he is at his talk spot. The guides' main route (the R93
  from the west roof, up the service lift) needs the lift and the rifle case, which the driver can't do yet.

## 2. Each step: what changes (= what a save / load must restore)
| step | engine / script state |
|---|---|
| start | Objectives: RedDragon open, BlueLotus done. Both negotiators in Begin (hidden until their cut sequences). Helicopter hidden (gunner in WaitForAlarm). 47 holds the default loadout |
| overlook | The Red negotiator in Talking or Listening; fTalkStartTime set (**the 120 s clock**: a load must not restart or skip it). Shared values RedHasArrived = 1, LastWarnTime, iHitmanInsidePark = 0. 47 at GateSouth |
| shot | `RedDragon_ChiefNegotiator` dead: objective RedDragon done, scene bool bRedDragon_ChiefNegotiator, body count. The Blue negotiator gets Flee (OnDead) and leaves. Alarm and HelpMe to the guards; the helicopter shows (VehicleHide 0) and searches |

Not checkable by the driver yet: the shared values (TrackLinkObj shared base "BLMGuard"), fTalkStartTime, the
helicopter's hidden flag, waypoints and victim, the Blue negotiator hidden in his limo.

## 3. Navigation
- `--plan`: start > GateSouth stays in C1-1_SouthRoad. The face target is the negotiator's spawn spot in the level
  data; in game the live position is used. No NO PATH legs.
- The room boxes are huge and overlap (a "LiftA" room spans most of the park). Within the south road the walk is
  straight.

## 4. Driver
`python re/walk.py C1_1 [--until STEP] [--keep-saves] [--from STEP] [--plan] [--probe]`. Steps: start, overlook, shot.

## 5. Open (guesses to check on the first run)
1. **The loadout.** `needs = GunHardBaller` is a guess. Run `walk.py C1_1 --probe` and fix `needs` and the
   shoot weapon.
2. **Pistol at 26 m.** GateSouth is about 26 m from PosNegotiatorRed. A miss that hits near him makes him flee
   (fail). If the hit rate is poor, try a spot closer to the gate box (it is at z=100; the target is at z=1731) or
   the R93 (needs a rifle-case op).
3. `state ... ing` matches both Talking and Listening; check the state names the driver reads.
4. The arrival timing: the wait allows 400 s for him to reach his talk spot.
5. After the shot the helicopter hunts 47. The checks don't cover 47 surviving; the exit (ExitBox) is left out.
