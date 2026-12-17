# C1_3 (The Massacre at Cheung Chau Fish Restaurant): flow, engine state per step, walk data (2026-12-03)

Sources: the web summaries in `tasks/notes/walkthroughs.md`, the C1_3 level scripts (read from the clean level zip
in a gitignored scratch folder, described here in prose), `tasks/notes/re-objectives.md`, `re/levelnav.py`.
Walk data: `tools/re/walks/C1_3.ini`. **Nothing here was run in the game yet.**

## 1. The real flow, checked against the scripts
- Characters (object names):
  - `PoliceChief` (target);
  - `RedDragonMember` (the Red Dragon negotiator, target);
  - `BlueLotusMember`;
  - `AsianBartender`, `AsianChef`;
  - `FrontDoorGuard` / `FrontDoorGuard2` (the frisk), `BackDoorGuard`;
  - `StreetGuard1` / `2`, `PatrolGuard1` / `2`.
- Objectives (level C++): **RedDragonMemberKilled**, **RedDragonMemberHidden** (a script message),
  **PoliceChiefKilled**, **AmuletLeftInRestaurant** (a position check, can flip back). ExitBox (at the escape car,
  far west) gives status 3 only when the first three are done and the amulet lies in the restaurant
  (AmuletInRestaurantBox). A neutral dying while 47 is not in the Red Dragon suit fails the mission.
- Everything runs from level start:
  - The chief walks in (PoliceStart2 > PoliceChef-P03), calls both negotiators (C1_3_GoToRestaurant), checks the
    toilet and sits at **PoliceChef-P04**.
  - He waits there for both negotiators for at most **280 s**, then holds the meeting for 180 s. After that he
    leaves (GoToExit: hidden, mission failed).
  - If 47 is inside the meeting room or kitchen boxes in Red Dragon / Blue Lotus clothes and carrying a weapon, the
    chief switches to HuntHitman and attacks.
- The Red Dragon negotiator starts hidden at RedDragon-P01 (far north). On the chief's call he shows and walks
  RedDragon-P02 (the street corner north of the restaurant), then RedDragon-P04 (the table).
  - His constructor writes scene int **rRedDragonAmulet** (the ref of the AmuletRedDragon item he carries).
  - If he sees 47 armed, or is attacked, he hurries back to P01. If he leaves the scene box (RedInSceneBox) that
    way: mission failed.
  - The front door guard strip-searches him (C1_3_GetStripped) on the way in.
- The bartender creates **KeyToilet** in his pocket. His first talk (ServiceHitmanWithKey) puts it on the bar
  (ToiletKeyBarPos), unowned, and tells the chief MSG_1_3_GIVENKEYTOHITMAN. Then his dialog is disabled.
- The front door guard talks to a suited 47 and strip-searches him: guns are taken, the wire stays (guides).
- The toilet window (Climb_In_Toilet / Climb_Out_Toilet cut sequences) is the guides' way out. The bartender pulls
  a shotgun if 47 leaves through the toilet door.

## 2. Each step: what changes (= what a save / load must restore)
| step | engine / script state |
|---|---|
| start | All four objectives open. The chief walking in (iMissionNr 1); the Red negotiator hidden in WaitForSignal; KeyToilet in the bartender's pocket (bHasKey) |
| key | The bartender's iDialogNr 1, bHasKey false, dialog off. KeyToilet unowned on the bar, then **in 47's inventory**. The chief's bHitmanKnowsAboutKey |
| red | `RedDragonMember` dead: RedDragonMemberKilled done, scene bool bRedDragonMember. The chief seated (SitAndWaitForNegotiators): his 280 s clock runs |
| suit | 47's outfit RedDragonMember (the chief and guards read it with GetSuit) |
| amulet | AmuletRedDragon moves from the body to 47's inventory |
| hide | The body dragged onto Sewer_top_01 and down into BoxSewer3: RedDragonMemberHidden done (a message the level gets from the sewer box; not in the level scripts). Scene bool, body position |
| enter | The front door guard's dialog and strip search: 47's guns removed (if any). 47 inside the meeting room box (the chief's iHitmanIsInRestaurant counter, from CheckInsideEnter) |
| chief | `PoliceChief` dead: PoliceChiefKilled done |
| amulet_drop | AmuletRedDragon dropped inside AmuletInRestaurantBox: no longer in 47's inventory, lying in the kitchen. AmuletLeftInRestaurant done (the level re-checks the position, so it can flip back if the amulet moves) |
| window | 47 out through the toilet window (Climb_Out_Toilet) into the back alley by Ground_Window_01. The exit box (escape car, far west) is not a step: it ends the level |

Not checkable by the driver yet:
- the chief's iHitmanIsInRestaurant / iIsInRestaurant counters and his seat clock;
- the bartender's bHasKey;
- the front door guard's strip counters;
- items taken in the frisk (only "has" works);
- the Red body's position in the sewer and the amulet's position (only the objective flags).

## 3. Navigation
- `--plan`:
  - the bar (C1-3_Kitchen) > Ground_55 through C1-3_Restaurant > RoadSection_05b > RoadSection_05a;
  - back to FrontDoorGuardPos (C1-3_Section_02a_01);
  - into HitmanInsideMeetingRoom through **C1-3_Toilet**: probably the toilet window paired as a doorway. Check;
    the front door should be the real way;
  - AmuletInRestaurantBox (Kitchen), HitmanInsideBathroom (its point lies in the Kitchen room box), Window (Toilet).
  - No NO PATH legs. `--plan` does not list drag targets: the drag to Sewer_top_01 is a straight line of about 2 m.

## 4. Driver
`python re/walk.py C1_3 ...`. Steps: start, key, red, suit, amulet, hide, enter, chief, amulet_drop, window.

## 5. Open (guesses to check on the first run)
1. **The hide.** Does a body dragged onto the open grate Sewer_top_01 fall into the sewer and set
   RedDragonMemberHidden? The guides drop the body in and climb down after it. The trigger is not in the level
   scripts (it is the level's C++ or a box). If it needs 47 to let go exactly over the hole, tune the drag tolerance.
2. **Wire as a weapon.** If the engine counts the selected fibre wire as "armed", the Red negotiator flees when he
   sees it (fail) and the chief attacks a Red-suited 47 in the meeting room. The strangle op should select the wire
   only at the last moment.
3. **His route.** The ambush on Ground_55, 2 m from Sewer_top_01, assumes he comes down the north street past the
   sewer from RedDragon-P01 to P02 (the guides: he turns the corner toward the grate). Witnesses: street guards,
   police, pedestrians. The clothes and amulet are taken in the street before the drag.
4. pick_up AmuletRedDragon at the body: does the action key pick it up, or does it go with the clothes?
5. The frisk: the walk waits for the front door guard's Dialog state to end. Whether a suited 47 walking in triggers
   it at all.
6. The time limit: the chief leaves 280 s after sitting down. The red to chief steps must fit in that.
7. The meeting-room route through the toilet (section 3).
8. The drop: AmuletInRestaurantBox's real extent (its point is at y 400). Drop it on the floor inside the box,
   where nobody picks it up.
9. The window: the toilet door opens with KeyToilet in the inventory. The action key at Window plays the climb-out
   cut sequence. If the bartender sees 47 leave through the door, he draws his shotgun.
