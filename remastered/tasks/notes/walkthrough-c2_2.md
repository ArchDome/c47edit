# C2_2 (Plutonium Runs Loose): mission flow, the engine state per step, walk data (2026-12-03)

Sources:
- The web walkthrough summary in `tasks/notes/walkthroughs.md` (C2_2 section).
- The C2_2 level scripts (Boris, Ivan, BodyGuard, Captain, MachineCrew, Enemy, HarbourPatrol, HarbourDog, sniper),
  read from the clean level zip in the gitignored `tools/re/headless_runs/scripts/C2_2/`.
- `tasks/notes/re-objectives.md` (C2_2 row) and the level-control name strings in HitmanDlc.
- Object names and spots: `python tools/re/levelnav.py <C2_2.zip> --find ...`.

**Nothing here was run in the game yet.** Walk data: `tools/re/walks/C2_2.ini` (driver `tools/re/walk_c2_2.py`).

## 1. The real flow, corrected against the scripts
1. **Who is who.** Jegorov is the character `Boris` (script Boris). His bodyguards are `BodyGuard1` / `BodyGuard2`
   (posts BorisGuard01 / BorisGuard02). `Ivan` is here too, as a guard near Boris. The ship's crew are
   `ShipCrewRegular02..05`, `ShipCrewRegularB02..05`, `...AsGuard`. Engineers: `ShipMachineCrewMember01..04`.
   The captain: `Captain` (post CaptainPos). Harbour mercenaries: `HarbourSoldier01..14`, `HarbourGuard01..`,
   dogs `Doberman*`, snipers.
2. **Characters stand where their GuardPoint refs say.** Every enemy is at (0, 0, 0) in the level data and is moved
   to its GuardPoint (or the first of its GuardPointList, then patrols) by Enemy.sdl at start. Only some posts are
   named objects (HarbourSoldierNNPos, BorisPos, BorisGuard01/02, CaptainPos). So the walk approaches characters.
3. **Disguises (Enemy.sdl).** Off the ship, a guard attacks 47 in his own suit. On the ship (HeroEntersShip), anyone
   attacks 47 if he holds a weapon or wears anything but ShipCrewRegular / ShipCrewRegularB. Carrying the WA2000 or
   the minigun is attacked anywhere. Gate guards (warning box A): a disguised 47 is waved through only within 5 m of
   one of the gate's "piggyback" soldiers; otherwise DenyAccess, and box B then means an attack. This is the guide's
   "tail the mercs through the gates".
4. **Boris arms the nuke when he sees 47 at all**, disguise or not: ArmBomb on the CSNukeExplode control, then he
   tells Ivan and the bodyguards to leave and runs to his car (C2_2_Boris_Exit). In the car: if scene int
   CarBombArmed is set he dies, else BorisEscaped (mission objective lost). Alerts from other guards (AlertBoris)
   and 47 entering the engine room (EnterEngineRoom, after 8 s) do the same.
5. **His death arms it anyway.** Boris's OnDead sends ArmBomb2 to the nuke control (unless already armed),
   BorisAlerted to everyone, and BorisKilled to 47's level control (objective "Boris killed"). The nuke timer was
   set to 240 s in his constructor. So after the kill 47 has the countdown to disarm it.
6. **Disarm and engine are C++ actions.** The level uses AllLevels/Actions/DisarmNuke and StartEngine (context-menu
   actions). The disarm cut sequence's 47 spot is Pos_Hitman next to Omni_TimerBox in 3rdDeckSecretCargo.
   The engineers attack on sight when 47 enters the engine room. After the engine starts, a machine crewman may run
   to EngineControl to stop it (scene int TurnOffEngine = 1); he must die. The level control then completes
   "Ship secured" (GoalShipSecured) and runs the CSHitmanExit cut sequence. A HUD warning C2_2/Warnings/CleanShip
   exists, so the ship may have to be cleared of some crew first (unknown which).
7. **Objectives** (level control, names as stored): "Boris killed", "Nuke disarmed", "Ship secured". Failures:
   "Nuke blew up", "Boris escaped".

Start loadout: the walk needs the fibre wire and a silenced pistol (the guide lists a silenced Beretta).

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes | driver checks |
|---|---|---|---|
| start | level | enemies at their GuardPoints, patrols started; nuke timer 240 s set (not running) | dress Hero; Boris and Captain alive; CarBombArmed 0; TurnOffEngine 0 |
| merc | HarbourSoldier10 | dead (b<name>, body count); 47 in his clothes | dead HarbourSoldier10; !dress Hero |
| sailor | a ship crewman | dead; 47 in ShipCrewRegular / B | !dress Hero |
| guards | BodyGuard1 / 2 | dead | dead BodyGuard1, BodyGuard2 |
| boris | Boris, the nuke | dead; BorisAlerted to everyone (bBorisAlerted); nuke armed, countdown running; objective "Boris killed" | dead Boris (objective: see below) |
| nuke | engineers, nuke | 3 engineers dead; Ivan bEscape (EnterEngineRoom, he runs to EscapePos); disarm cut; countdown stopped; objective "Nuke disarmed" | none expressible yet |
| bridge | Captain, engine | dead; engine started; TurnOffEngine may go to 1; objective "Ship secured"; exit cut | dead Captain |

Not checkable by the driver yet:
- **The three objectives:** their names have spaces and the `obj` condition takes one word. The ini has them
  commented out as `obj Boris_killed` etc. One-line fix in walklib: read "_" as a space in `obj`, as it already does
  for character names. Then uncomment.
- **The nuke countdown** (armed flag, time left) in the CSNukeExplode control, and the CarBombControl2_2 state.
- **Hero on ship flag** (bHitmanOnShip per enemy, from HeroEntersShip / HeroLeavesShip boxes).
- **Script members:** Boris bHitmanSpotted, bNukeArmed; every enemy's bAlertBoris, bBorisAlerted,
  bRememberHitmanWarned, patrol index nCurPointIx; Ivan bEscape; dogs bAttackOnSight.
- **Scene floats:** DialogTimeStamp.

## 3. Navigation notes
- The ship interior is one 60-room group in the level data (1st-3rd decks, main house, bridge), plus two small
  separate groups (the 2nd-deck corridor by BorisGuard02, and the funnel rooms). Each pier and harbour section is
  its own room with no doorway, so outdoor legs are walked in a straight line (NO PATH in `--plan`).
- `--plan` route: Pier_01 (start, below the quay) > HarbourSoldier10PausePos > HarbourGuard04 (Boardwalk, the
  gangway) > MatPos_Gravel01 > MatPos_Gravel03 (top of the portside stairway) > main deck > cabin lobby > stern
  stairs > BorisGuard01 (1stDeckCabin_01) > BorisGuard02 (straight) > BorisPos (straight) > stern corridors >
  cargo A > engine entrance > engine room > secret corridor > secret cargo (Omni_TimerBox) > back up the stern
  stairs > Mainhouse Cabin_01 (CaptainPos) > main deck > bridge.
- Ship decks by height: engine about y 285, 2nd deck 600, 1st deck 1000, boarding at 1500, main deck 1857, bridge
  2145. The quay is y 800; 47 starts at y 446 (by the water).

## 4. The driver
`tools/re/walks/C2_2.ini`, run by `python tools/re/walk.py C2_2` (or `walk_c2_2.py`).
Steps: **start, merc, sailor, guards, boris, nuke, bridge**.
- merc: to HarbourSoldier10's pause spot, wire him, take his clothes.
- sailor: along the piers to the gangway, wire the nearest crewman, take his clothes.
- guards: down the stairway, wire BodyGuard1 and BodyGuard2 at their posts.
- boris: to BorisPos, wire Boris from behind.
- nuke: to the timer box, shoot the three nearest engineers, stand at Pos_Hitman, face the box, action key.
- bridge: shoot the captain, action key on the bridge, let the exit run.

## 5. Open (guesses to calibrate in the first run)
1. **The quay ladder.** No ladder object is named. The first leg walks straight from the start (y 446) towards
   HarbourSoldier10PausePos on the quay (y 800); the climb may need a ladder spot and the action key.
2. **The gates.** The walk just walks to the gangway. Without a piggyback soldier within 5 m, the gate guards deny
   access and then attack. A `follow HarbourSoldierNN ...` leg may be needed; which soldier walks through which
   gate is not known (their GuardPointLists are refs).
3. **Which crewman is "the lone sailor"** by the stairway: the walk takes the nearest of ShipCrewRegular*/B* when 47
   reaches MatPos_Gravel01. Whether that spot is already "on the ship" (then the merc suit is attacked) is unknown.
4. **Weapons on board.** After a wire kill the wire may count as armed (IsObjectArmed). There is no holster op;
   if guards attack, add `select` of a harmless item before walking on.
5. **Bodyguards and Boris from behind.** Their facing and the warning boxes A/B around them are unknown. If Boris
   sees 47 he arms the nuke and runs: the walk then fails at `strangle Boris`.
6. **The 240 s nuke timer** runs from Boris's death through the engine-room fight: the `nuke` step must finish in
   time. Which 3 of the 4 engineers are in the engine room is unknown.
7. **The disarm and start-engine actions:** which object carries DisarmNuke (guess: the missile by Omni_TimerBox,
   47 at Pos_Hitman) and StartEngine (guess: on the bridge at HM-Pos_Bridge).
8. **Ship secured:** whether more crew must die first (the CleanShip warning), and whether the crewman sent to
   EngineControl must be hunted down below.
9. **The end:** the exit cut sequence ends the level, so an F5 after `bridge` may land in it.
10. NO PATH legs (walked straight): Pier_01 > Boardwalk, Boardwalk > portside stairway, 1stDeckCabin_01 >
    2ndDeckCoridor_02 (BorisGuard02), 2ndDeckCoridor_02 > 1stDeckSternStorage_06 (BorisPos).
