# C4_1 (Find the U'wa Tribe): mission flow, the engine state per step, walk data (2026-12-03)

Sources:
- The web walkthrough summary in `tasks/notes/walkthroughs.md` (C4_1 section).
- The C4_1 level scripts, extracted from the clean level zip into `tools/re/headless_runs/scripts/C4_1/` (gitignored)
  and described here in prose.
- The level data through `tools/re/levelnav.py --find` and a scratch reader of the script attachments
  (which character object runs which script).
- `tasks/notes/re-objectives.md` (C4_1 row).

**Nothing here was run in the game yet.** The walk data is `tools/re/walks/C4_1.ini`.

## 1. The real flow, corrected against the scripts
The web route is right in outline. The scripts add these facts:

1. **The crash-site soldiers are the "Delegation".** One officer (Delegation_Officer, plane-officer script) and five
   soldiers (Delegation_Soldier_01..05; _04 is the wing soldier). They start at their camp south of the wreck and walk
   to it at level start. Nothing waits for 47, so they always arrive first.
   - At the wreck the officer reaches his last waypoint, shows the "crash site secured" message, and all six take guard
     points (OfficerGuardPoint, SoldierGuardPoint_1..5). The wing soldier's point is on the upturned wing, 6 m up.
2. **Every Colombian attacks anyone carrying the idol** (FigureHoly). Their attack check accepts a target that carries
   it, whatever the suit. So all six must die before the idol is taken, and the walk to the village must stay out of
   sight of the guard pairs.
3. **The disguise rule.** A soldier or officer suit is accepted only while 47 holds a rifle (AK, M60, R93) or nothing.
   Holding a pistol, the knife or the wire breaks it. The river helicopter uses the same rule.
4. **The village.** A tribesman who sees 47 with the idol sets scene int **ShowCutSequence = 1**. The CS_ShowIdol cut
   sequence follows (box CutSeqBox_ShowIdol near the chief). At its end:
   - every chief bodyguard sets scene bool **CutSequenceHasPlayed = 1**;
   - the bodyguard flagged to receive it takes FigureHoly from 47 (left hand);
   - Tribe_Chief gets WalkToHitman, walks up and starts his dialog by himself within 3 m.
   - At the dialog end: objective **"Idol Secured"** done, IndianBrother shown on the map.
5. **The brother only moves after a shot.** IndianBrother stands Captured on the steel bridge until he hears a shot or
   is hit. Then he cowers 5 s after the last shot, asks all actors in range whether they are Colombian, and cowers
   again if any answers. When nobody answers he runs to ChiefMeetPoint, sets scene bool **Escaped = 1** and tells
   the chief BrotherIsFree. So the guards beside him must be shot (a quiet wire route never frees him).
6. **The exit is a talk.** With the brother free, the chief's second dialog ends with SetMissionStatus 1 and
   TerminateLevel. There is no exit box.
7. Failure: Tribe_Chief or IndianBrother dying (SetMissionStatus 0 plus "Missionfailed").

The captive's guards are group SoldiersAndOfficer2_21: ColumbianOfficer_02 (bridge-guard script) and two stationary
soldiers named ColumbianSoldier_01 and ColumbianSoldier_02. A second stationary group (SoldiersAndOfficer1_22:
ColumbianOfficer_01 and two more ColumbianSoldier_01 / _02) stands between the tower and the bridge.
TowerSoldierFront holds the tower next to the bridge, where the R93 and its ammo lie.

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes |
|---|---|---|
| start | level | Scene ints/bools set by constructors: ShowCutSequence 0, HasTalkedToHitman 0, CutSequenceHasPlayed 0, CutSequenceIsPossible 1, HitmanHasIdol 0, ApproachingHitman 0, HelicopterController (a ref). The chief shows "locate crash site" after 25 s. The Delegation is walking |
| officer | Delegation_Officer | Dead (scene bool b<name>, body count). 47's outfit becomes his (officer, khaki). His body lies at the wreck. His follower chain gets DeathInRanks |
| wing | Delegation_Soldier_04 | Dead on or under the wing |
| sentries | Delegation_Soldier_01/02/03/05 | Dead. Four more bodies around the wreck |
| idol | FigureHoly (item "Idol") | Picked up, in 47's hand. The chief's item check sends TrueNow: scene bool **HitmanHasIdol = 1** and the "bring idol to village" message. Dropping it sends FalseNow (HitmanHasIdol 0) |
| village | tribe + Tribe_Chief | ShowCutSequence 1, the cut sequence, **CutSequenceHasPlayed 1**. FigureHoly **owned by a chief bodyguard, in his left hand**, no longer 47's. Bodyguards go to their guard points (or pray). Paired tribesmen: HasTalkedToHitman. Chief: dialogHasPlayed true, isMapUpdated true, state WatchHitman. Objective **Idol Secured** done. IndianBrother **ShowOnMap** |
| tower | TowerSoldierFront, R93 | Dead on the platform. RifleR93Tactical in 47's inventory and hand |
| snipe | bridge guards, IndianBrother | ColumbianOfficer_02 (+ the two soldiers) dead. Brother: lastShotTime, isCowering, then LookAround, then Running; hasShownMessage true ("prisoner is free") |
| back | IndianBrother, Tribe_Chief | Brother at ChiefMeetPoint: scene bool **Escaped = 1**, state Escaped. Chief: isBrotherFree true, dialogHasPlayed false again (his second dialog is ready) |
| (exit) | Tribe_Chief | Second dialog: SetMissionStatus 1, TerminateLevel |

Not checkable by the driver yet:
- **Scene bools** (CutSequenceHasPlayed, HitmanHasIdol, Escaped, CutSequenceIsPossible, HasTalkedToHitman): the
  driver's `scene` reads scene ints only (store vfunc 0x9c). Whether a bool reads through the int getter is unknown.
- **Item owner and hand** of FigureHoly after the cut sequence (the bodyguard's left hand).
- **ShowOnMap** of the brother, the chief's dialogHasPlayed / isBrotherFree / isMapUpdated members, the brother's
  isCowering / hasShownMessage.
- The helicopter's state and its victim / waypoint commands.

## 3. Navigation notes
- The level has **no usable rooms**: 2 ZROOMs (the two chopper rooms) and 1 gate. `--plan` prints
  "NO PATH (None -> None)" for every leg; that is expected (route() then walks straight).
- All waypoints are named level objects chosen to keep 35+ m from the guard pairs (Soldiers_NN group positions):
  - start to wreck: C4-1_GroundHill6_01#1, Point08 (a patrol waypoint), C4-1_RainForest_01#29;
  - wreck to village: C4-1_RainForest_08a#6, NoColi-GrndCov_04, Leaves_9_03, Pos_Village_Entrance (the soldiers'
    village spot), C4-1_VillageGround_01#3, ChiefCottageAreaEntrance, CutSeqBox_ShowIdol;
  - The village fence (C4-1_VillageEdge01 pieces) has a gap on its west side near z 28400; Pos_Village_Entrance is
    just outside it.
  - village to tower: back to the wreck (PickIdolPos), Ground14x8_02, C4-1_GuardTower_01#0 (the tower model
    origin). The river runs south-west of this line; the straight legs stay on the wreck side.
- Scale: the walk is long. Start to wreck is about 320 m, wreck to village about 400 m, village to tower about 550 m,
  and the same back. Expect many minutes of game time per step.
- Positions: start near Hitman_Arrive_Chopper (-14405, 15284) after the rope cut sequence (assumed). Wreck about
  (14100, 3200). Chief (50907, 22300). Tower platform (6338, 600, -11700). Captive (8749, 218, -13817).

## 4. The driver
- Generic: `python tools/re/walk.py C4_1` reads `tools/re/walks/C4_1.ini`.
- Steps: start, officer, wing, sentries, idol, village, tower, snipe, back.
- The objective is checked as `obj Idol_Secured` (walklib writes spaces as "_").
- `holster` follows every strangle: the wire in hand would break the officer disguise.
- The snipe uses `nearest` for the shared soldier names: from the tower the stationary group SoldiersAndOfficer1_22
  is nearest, so it is shot first (ColumbianOfficer_01 and its two soldiers); then the same names resolve to the
  captive's two soldiers, and ColumbianOfficer_02 is shot by name. The bound instances are not used in checks (an
  address may change after a load); the checks use the two officers and the brother's state.
- `needs = PianoWire`. The R93 is picked up in the tower, so the start loadout needs no rifle.
- After each `take_clothes` the ini adds `look -120`, because take_clothes tilts the view 120 px down and never tilts
  it back.

## 5. Open (calibration list, every guess)
1. **Shared soldier names.** `nearest` is measured from 47 in the tower. It should pick SoldiersAndOfficer1_22's
   soldiers first (about 14 m) and then the captive's (about 30 m); every other soldier of those names is 100+ m
   away. If the first group is not in sight from the platform, the order breaks.
2. **The brother's query range** is 500 (metres, if the script units are metres, which would be the whole map). If
   every living Colombian in that range answers, he never runs. Real play says he runs once the bridge guards die,
   so the range or the answering set must be smaller. Check in game.
3. **Strangling the Delegation without an alarm.** The driver cannot choose to come from behind, and the walk does
   not drag the bodies away (a `drag` op exists now). Six kills next to each other will likely be seen.
4. **The wing soldier** stands 6 m up on the wing. Whether the walker can reach him (wing ramp) is unknown.
5. **The tower climb**: how 47 gets up (ladder by walking into it?) is unknown. pick_up uses
   PathFinder_Pos_57-InTower, 1.2 m from the rifle, because the rifle's object name has spaces.
6. Inventory names: RifleR93Tactical and FigureHoly are the names the scripts use; the inventory list may differ.
7. `dress Jungle` at start assumes 47's own suit reads "Jungle" (the C4_3 scripts compare against that); the driver
   maps only Hero/Hitman to "Hero".
8. Wait states: `Guard` for the Delegation at the wreck, `Dialog` for the chief (DialogRun / DialogEnd), `Running`
   and `Escaped` for the brother. Timeouts are guesses.
9. The sniping pitch (`look 30` down from the platform) and range (4000 cm) are guesses.
10. The start position after the rope cut sequence is assumed near Hitman_Arrive_Chopper.
11. The walk to the village with the idol in hand must not be seen by any guard pair or by the river helicopter.
