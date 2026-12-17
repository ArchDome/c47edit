# C4_3 (Say Hello to My Little Friend): mission flow, the engine state per step, walk data (2026-12-03)

Sources:
- The web walkthrough summary in `tasks/notes/walkthroughs.md` (C4_3 section).
- The C4_3 level scripts, extracted into `tools/re/headless_runs/scripts/C4_3/` (gitignored), described in prose.
- The level data through `tools/re/levelnav.py --find`, its room graph, and a scratch reader of script attachments.
- `tasks/notes/re-objectives.md` (C4_3 row).

**Nothing here was run in the game yet.** The walk data is `tools/re/walks/C4_3.ini`.

## 1. The real flow, corrected against the scripts
1. **Two objectives:** DrugLord and SecretLab, completed by the level's C++ handler on the messages DrugLordKilled
   (sent by Ochoa's script when he dies) and LabDestroyed (sent by the mission control script).
2. **Ochoa (object Drug_Lord, script DrugLord)** sits in his chair upstairs (he is beamed to his Chair ref at start).
   His HP is 100.
   - Entering his box (near the office) plays his cocaine cut sequence.
   - **Where 47 stands decides what a hit does.** If 47 is south of z -20400 (in or behind the house) a hit only makes
     Ochoa mock him (a dialog, then cover and return fire). After 9 such hits he dies anyway. If 47 is north of
     z -20400 (the road and jungle north of the house), a hit does real damage, and Ochoa runs for his M60 and fires
     from the window covers.
   - So the web route (snipe him from the north with the R93) matches the script.
3. **Suits:** every C4_3 guard attacks 47's own suit ("Jungle"). In any Colombian suit he is accepted unless he holds
   the silenced Beretta, the minigun, the R93, a knife or the wire. Lab guards attack on entering their box unless
   47's suit contains **ColumbianOfficer_01**.
4. **The bomb (mission control script).**
   - The C4 lies on Ochoa's desk (Desk01; item "Bomb" of the BombRemote group).
   - Placing it on the lab explosives (BombPos, in the underground lab) sends MSG_PLACEITEM: the mission control
     creates the remote ("BombRemote Remote") and gives it to 47.
   - Using the remote sends ItemActivateConfirmed: the remote is destroyed, the explosion cut sequence plays, and
     LabDestroyed goes to 47 (objective SecretLab).
   - Each of the two targets counts; at 2 the escape **plane** (hidden at level start) is shown in the hangar.
     Walking into the plane box (InsidePlaneAreaBox / Pos_HitmanExit) ends the level (ExitBox override in C++).
5. The plane guards attack anyone entering their box, whatever the suit.

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes |
|---|---|---|
| start | level | Mission control: targetcount 0, the plane hidden (ActionHide). Ochoa protects his office door (ProtectStart). Scene int HitmanGround read |
| snipe | Drug_Lord | Dead; OnDead: "drug lord killed" info, DrugLordKilled (objective **DrugLord** done, mission-control targetcount 1), office door unprotected (ProtectEnd). Guards may be alerted by the shot |
| soldier | ColumbianSoldier_01#outsidekitchen | Dead. 47's suit becomes his (a ColumbianSoldier_01 suit). Body by the kitchen's east door; the door he protected is unprotected |
| officer | ColumbianOfficer_01#toilet | Dead in guard room 201 (first floor). 47's suit becomes ColumbianOfficer_01 |
| bomb | the C4 | The Bomb item owned by 47, removed from the desk |
| plant | mission control | The bomb placed at BombPos (no longer 47's). The remote created and owned by 47 |
| detonate | mission control | targetcount 2: the **plane shown**. The remote destroyed. Explosion cut sequence, lab objects gone. Objective **SecretLab** done. Patrols get HearExplosion |
| (exit) | C++ ExitBox | Boarding the plane: mission end |

Not checkable by the driver yet:
- The plane's hidden flag (ActionHide / ActionShow) and the mission control's targetcount.
- Ochoa's door protection (ProtectStart / ProtectEnd) and the doors each dead guard protected.
- The placed bomb's owner and position, the lab's destroyed state after the explosion.
- Item names with spaces ("BombRemote Bomb", "BombRemote Remote"): `has` takes one word (see section 5).

## 3. Navigation notes
- The level has 25 rooms. The mansion (Lobby, Kitchen, Corridors 100/101, Rooms 100-102, guard rooms 201-204, the
  office, Room 300) and the lab (C4-3_CampLab_01) have real doorways. Outside there are two huge boxes:
  C4_3_Background (the whole map) and Hitman_Fly_Plane (everything north of z -20300). The smallest box wins, so
  the road north of the house is in Hitman_Fly_Plane, **which has no doorways**.
  - Legs from there to the house cannot be routed; `approach` then walks straight (the strangle of the kitchen guard).
  - `--plan` prints "NO PATH (Hitman_Fly_Plane -> C4-3_MansionDrugLordOffice)" for the bomb, because the plan does
    not see the strangle targets in between. In play 47 starts that leg in guard room 201: toilet > Lobby > office.
- Routes from the plan: office > MansionOutside_8 > Background > CampLab_01 for the bomb; lab > Background for the
  way out (Road02_4_00, west of the house, 72 m from the lab).
- The start is assumed at Tunnel_End (52495, 257, -14048), where C4_2's tunnel ends, north of the compound.

## 4. The driver
- `python tools/re/walk.py C4_3` reads `tools/re/walks/C4_3.ini`.
- Steps: start, snipe, soldier, officer, bomb, plant, detonate. Boarding the plane ends the level, so the walk stops
  before it.
- `needs = PianoWire RifleR93Tactical`.
- Objectives are checked as `obj DrugLord` and `obj SecretLab` (no spaces in these ids).
- After each take_clothes the ini adds `look -120` (take_clothes tilts the view down and leaves it there).

## 5. Open (calibration list, every guess)
1. **The bomb and remote inventory names.** The scripts name the remote "BombRemote Remote"; the level has item groups
   BombRemote and BombRemoteControl. The walk guesses BombRemote (bomb) and BombRemoteControl (remote). A name with
   a space cannot be used by has / select / use at all; walklib would need to join the rest of the line.
2. **How the bomb is placed and the remote used:** `use` (select + action key) at BombPos, and select + action for
   the remote. Either may need the fire button instead.
3. **The snipe:** spot Road02_2end3_00 (about 25-30 m from Ochoa, north of z -20400), `look -20` up, range 3500.
   Line of sight into the office and a killing hit are unknown. A non-lethal hit sends him to the M60.
4. **Empty hand.** `holster` (Q) follows the snipe and each strangle, since the R93 and the wire break the disguise.
   Whether Q puts away a rifle as well as the wire is unknown.
5. The straight leg from the road to the kitchen guard (no room path) may run into the house walls.
6. The office > MansionOutside_8 doorway is on the first floor (gate height 539): it may be a window or balcony,
   not a walkable exit. If so the route must go Lobby > Room100 > MansionOutside_2.
7. Suit names: `dress ColumbianSoldier_01` / `dress ColumbianOfficer_01` assume the suit string is the clothes name.
   The lab check only needs it to contain ColumbianOfficer_01. `dress Jungle` at start assumes 47's suit name.
8. Guards will likely be alert after the snipe shot; the strangles may not go unseen.
9. The lab stairs guards (ColumbianSoldier_02#stairs1..3) and the lab door pair must accept the officer suit with the
   bomb in hand.
