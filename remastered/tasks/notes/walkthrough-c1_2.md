# C1_2 (Ambush at the Wang Fou Restaurant): flow, engine state per step, walk data (2026-12-03)

Sources: the web summaries in `tasks/notes/walkthroughs.md`, the C1_2 level scripts (read from the clean level zip
in a gitignored scratch folder, described here in prose), `tasks/notes/re-objectives.md`, `re/levelnav.py`.
Walk data: `tools/re/walks/C1_2.ini`. **Nothing here was run in the game yet.**

## 1. The real flow, checked against the scripts
- Characters (object names):
  - `LimoDriver` (the chauffeur);
  - `BlueLotusNegotiator` (target);
  - `BlueLotusMember#bg0` / `#bg1` (his bodyguards);
  - `BlueLotusMemberCarGuard`;
  - `BlueLotusMember#SE1`..`#SE4` (street escorts near the escape car);
  - Red Dragon door / inside / exit guards.
- Objectives (level C++): **BlueLotusNegotiator** and **BlueLotusBodyGuards**. The second is a counter from 8,
  one down per death of bg0, bg1, the car guard, the driver and SE1..SE4. ExitBox gives full success (status 3)
  only when all 9 are dead.
- The limo (script C1_2_Limo) drives its first track, plays the arrival cut sequence and parks. The passengers show
  at CutSequence_End. The negotiator walks to his talk spot and shows "target arrived".
- The driver waits 15 s, then loops:
  - he patrols two corner posts;
  - he walks to his anim spot "arrow1" and pees (state **Pissing**, then StopPissing);
  - he walks back.
  - Up to 10 times.
  - When he first leaves the car he enables the car door's place-item.
  - His death tells the car guard (ActorDead "LimoDriver": bDriverDead).
- Planting: 47 uses BombCar on the car door. The mission control script then does five things:
  - gives 47 the **BombCarIgnition** remote and destroys the BombCar item;
  - plays the place-bomb cut sequence;
  - sends PlaceBomb to the car guard: if 47's suit is not "LimoDriver", he attacks after 9 s;
  - sends PlaceBomb to the driver;
  - sends PlaceBomb to the negotiator, who cuts the meeting short.
- The negotiator then waits 20 s, walks to the car (sends Msg_WalkToCar to the bodyguards, the driver and the car
  guard) and sits in it. The passengers go hidden in state **BackInCar**.
- With the driver dead, the car guard looks around first. **If 47 is within 30 m in the LimoDriver suit, he walks
  up and attacks.** Otherwise he gets into the driver's seat.
- When a passenger is back in the car it sends Vehicle_Continue: the car guard 4 s after he sits, the driver 8 s,
  the bodyguards 100 s. The limo drives its second track. At its end: "target left area" and mission failed.
- Using the remote (ItemActivateConfirmed) does three things:
  - plays the explosion cut sequence;
  - stops the car;
  - sends DieIfInCar to the five who can sit in it.
  - The four street escorts must die in the blast: the guides fire the remote as the limo passes them.
- An unexploded car reaching the end of track 2 fails the mission. A mission failure also blocks the remote.

## 2. Each step: what changes (= what a save / load must restore)
| step | engine / script state |
|---|---|
| start | Both objectives open; counter 8. The limo on track 1; the passengers hidden (sLeaveCar). The car door's place-item disabled. 47 has the wire and the BombCar |
| driver | The limo parked (Parked); the door's place-item enabled. `LimoDriver` dead: the counter goes to 7, scene bool bLimoDriver, the car guard's bDriverDead. His pee sound stopped |
| suit | 47's outfit LimoDriver (the car guard's suit check reads it) |
| plant | BombCar destroyed; BombCarIgnition created and owned by 47. The negotiator's bPlaceBomb, his 20 s timer. The car guard and driver PlaceBomb handlers (no attack when the suit is right) |
| away | 47 more than 30 m from the limo when the car guard's WalkToCar runs. The negotiator, bodyguards and car guard walk to the car, sit in it and are hidden (BackInCar) |
| boom | The limo exploded (the limo script's bCarExploded; the mission control's bBombActivated). Everyone in the car is Dead. SE1..SE4 dead in the blast. Both objectives done |

Not checkable by the driver yet:
- the car door's place-item enable flag;
- the limo's track and position (Parked / Drive2) and bCarExploded;
- the passengers' hidden flags;
- the mission control's bBombActivated;
- the Vehicle_Continue timers;
- the objective counter value (only its done flag).

## 3. Navigation
- `--plan`:
  - plant: LimoDriverAttackPos in C1-4_Entrance;
  - away: Road_256 through C1-4_RoadOutside02a / 02c. The last room is listed as C1-3_Section_Sewer_01, a big
    scenery room that overlaps the street: check that the walker doesn't try to go down into the sewer.
  - No NO PATH legs.
- The driver and his pee spot are reached with `approach`, not a level position: the anim spot "arrow1" is not a
  named object.

## 4. Driver
`python re/walk.py C1_2 ...`. Steps: start, driver, suit, plant, away, boom.

## 5. Open (guesses to check on the first run)
1. **The plant spot.** LimoDriverAttackPos, facing InsideBox (which looks like the parked car's box). The real
   place-item zone is the car door object (not named in the level data). It may need a closer spot.
2. **The detonation timing.** The walk waits for the car guard's BackInCar, then 8 s. Whether the blast reaches
   SE1..SE4 depends on where the limo is. If they survive, add a step that shoots them, or tune the wait.
3. **Using the remote.** `use BombCarIgnition` (select, then the action key). It may need the fire button instead.
4. The strangle in the back alley: witnesses (a passing civilian, per the guides), and the body is left where it
   falls. The guides drop it in the sewer (KillDriverBox); the driver can't drag yet.
5. The escorts' reaction to 47 in the driver's suit near Road_256 (C1_2_CheckSuit counts the driver's suit with the
   Beretta as a "priority" dress). Also whether `dress` reads exactly "LimoDriver".
6. The level start loadout must include BombCar and the wire (`needs`); check with `--probe`.
