# C5_1 (The Setup): mission flow, the engine state per step, a cheat-free headless walk (2026-12-03)

Sources:
- The web walkthrough summary in `tasks/notes/walkthroughs.md` (section C5_1).
- The C5_1 level scripts, read from the clean level zip in the gitignored `tools/re/headless_runs/scripts/C5_1/`,
  described here in prose.
- The level objects and rooms from `tools/re/levelnav.py` and the level zip (character, item and trigger names).
- `tasks/notes/re-objectives.md` (the C5_1 objective row) and `tasks/notes/rating.md`.

**Nothing here was run in the game yet.** The walk data is `tools/re/walks/C5_1.ini`. See "Open" at the end.

## 1. The real flow, corrected against the scripts
The web order is mostly right. Corrections and details from the scripts:

1. **47 starts with nothing.** The C5_1 loadout allows no weapons (close-combat mask 0). The walk needs no items.
2. **The orderly at the desk is `SP_Portier`** (script Portier). He wakes up only while 47 stands in the counter
   box (`TriggerCounter`: events HitmanAtCounter / HitmanLeftCounter). Then:
   - he walks to the counter and plays the Welcome dialog by himself;
   - state GotoSteelDoor: he opens the steel door and puts Kovacs's office on the map (ShowOnMap);
   - state GotoLobby: he waits until 47 enters the steel cage (`TriggerSteelDoor`), opens the inner door and walks
     to his ShowWay spot. He waits until 47 is in zone 2 or 3 (`TriggerZone2`, `TriggerZone3-1` / `-2`);
   - state WantToCloseInnerDoor: with 47 in zone 3 he closes the inner door and starts the Guard_Call_Professor cut
     sequence (he phones the professor). He hides himself for 36 s, then goes back to his chair (Sit states).
   - With 47 only in zone 1 or 2 he just shows a line and stays. So 47 must walk on into zone 3.
3. **Dr. Kovacs is the character `Scientist_Assistant`** (script ProfAssistant, in Office203 on the 2nd floor;
   his dialog answers "yes" to being Dr. Kovacs). He sits until 47 is visible within 6 m, stands up, and starts his
   dialog himself when 47 is within 3 m. No action key is needed.
   - After the dialog (state RunCutSequence) he waits 5 s and sends ActivateSwats. The SwatActivator plays the
     police cut sequence, then sends SwatGoCode to him and to the SWAT control. He runs to his safe spot (Idle).
   - His OnDead also sends ActivateSwats. Killing him right after the dialog still brings the SWAT team.
   - Walking into `TriggerSwat` (by the office door) also starts the SWAT cut sequence.
4. **The "Kovacs" objective never completes.** No script or engine code sets it (re-objectives.md). The walk checks
   that he is dead instead.
5. **The syringe** is the item `InjectionPoison` (item group PoisonInjection) in the first-aid cabinet of the
   2nd-floor north toilet (`Cabinet_FirstAid`, `NGDoar_FirstAid`). Another PoisonInjection lies in the lab above the
   porch (`Lab_Above_Porch`); the walk uses the toilet one, as the guides do.
6. **The key behind the desk** is the item `MasterKey` (group KeySanitarium), next to `GlowLampKey` in Office203.
   No C5_1 script asks for it. Its use (a locked door, maybe on the agent's way to the elevator) is a guess.
7. **The SWAT team** (`Police SWAT Team` .. `#11`, scripts SwatMember / TeamCtrl / CenCtrl) hunts the dress "Hero".
   Another dress is only recognised if a SWAT man saw 47 change clothes. Armed people in a non-SWAT dress are
   attacked. So Kovacs's clothes help, if nobody watches the change.
8. **The agent is `CIA_Agent_Madman`** (script CIAAgent). He walks to the TV room and sits doped
   (SitStonedOnChair). Talking (StartDialog) plays RequestAntidote and returns to SitStonedOnChair.
   - While 47 holds the antidote (item group AntiDope) within 2.5 m, the context menu gets GiveAntidote.
   - Giving it destroys the item, plays the CIA_Agent_Antidote cut sequence and the GetAntidote dialog.
   - Then he walks to `Marker_ElevatorLocation` (ground floor). If 47 is out of sight for 6 s and over 4 m away,
     he stops and waits (WaitForHitmanClose). A locked door on his path makes him wait for 47 to open it.
   - At the elevator he waits for 47 within 3 m, plays ShowEntrance, calls and enters the elevator, rides it up,
     disables the elevator control and stays (WaitForever).
9. **The exit:** with the elevator up, the shaft bottom is open. `TriggerNextLevel` (in C5-2_SecretStairway, below
   the shaft) starts the Hitman_Exit cut sequence. Its last frame sends SetMissionStatus 3 and TerminateLevel.
   This happens whether Kovacs is dead or not.
- The patients' errands (book, rubber duck, teddy bear: script Madman) only put the agent, antidote or a weapon on
  the map. The walk skips them.
- No C5_1 script uses scene ints except reading HitmanGround. So there is nothing to `bind`: the level has no
  random element that matters for the route.

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes |
|---|---|---|
| start | all | Arrival cut sequence. SP_Portier sits (Sit.*), Kovacs sits in his office (start / WaitForHitmanEnter), the agent walks to the TV room and sits (SitStonedOnChair). 47: own suit, no items |
| counter | SP_Portier | bAtCounter true, Welcome dialog, **steel door opened** by him, office ShowOnMap. State GotoLobby |
| lobby | SP_Portier | bHitmanInSteelCage true, **inner door opened then closed**, iZone1/2/3 counters, cut sequence Guard_Call_Professor; he is hidden 36 s, then **Sit** again |
| syringe | 47 | First-aid cabinet door opened; PoisonInjection in the inventory |
| kovacs | Scientist_Assistant, SWAT | His dialog, then dead (being.sdl Dead state, body count). ActivateSwats: SwatActivator bGotGoCode, the police cut sequence, SwatGoCode to the SWAT control: **the SWAT team is active** (TeamCtrl / SwatMember states, CenCtrl). Syringe doses left (engine side) |
| clothes | 47 | Outfit = Kovacs's (dress `Scientist_Assistant`, a guess); his body without clothes. TeamCtrl's disguise name (if a SWAT man saw him) |
| key | 47 | KeySanitarium in the inventory, MasterKey no longer on the floor |
| antidote | 47 | AntiDope in the inventory |
| cia | CIA_Agent_Madman | AntiDope destroyed; GiveAntidote action removed; cut sequence; iGotAntiDote 1; states RecieveAntidote / ShowWayToElevator |
| elevator | CIA_Agent_Madman, elevator | **Elevator moved up**, elevator control disabled (DISABLE_ELEV_CONTROL), he stays in WaitForever |
| exit | LevelChanger | Hitman_Exit cut sequence, SetMissionStatus 3, TerminateLevel. Nothing to save after it |

The driver can check: characters dead or alive, script state names, the inventory, 47's dress.
**Not checkable by the driver yet** (a save must still restore them):
- Door states: the steel and inner doors at the porch, the first-aid cabinet door, the elevator doors.
- The elevator's floor and its disabled control (elevator stops after the agent rides up).
- SP_Portier's members bAtCounter, bHitmanInSteelCage, iZone1..3 (zone counters must not drift after a load).
- The SwatActivator's bGotGoCode and its state (SwatCutDone): a load must not replay the police cut sequence.
- The whole SWAT team state (TeamCtrl sTargetDressName / sTargetDisGuiseDressName, member positions and states).
- The CIA agent's iGotAntiDote, iRefGiveAntidote and hmLastVisTime.
- Map markers set by ShowOnMap (office, and the patients' ones if done).
- The syringe's remaining doses.
- Item hidden / owner flags (the destroyed antidote must stay gone; the picked-up items must not respawn).

## 3. Navigation notes (levelnav, offline `python tools/re/walk.py C5_1 --plan`)
- 122 rooms. The main connected graph has 51 rooms. **The staircases are not linked:** `C5-1__Staicase101_00`,
  `_01`, `_03`, `_05`, `__Staicase102`, `_01` have no paired gates. The TV room (`C5-1_TVRoom`) and
  `C5-2_SecretStairway` are unlinked too. The elevator shaft rooms are skipped on purpose (AVOID).
- So **the planner crosses floors through `C5-1_RoofTop`.** Its box (y 0 to 1240) spans both floors, so it pairs
  doors on the ground floor with doors on the 2nd. The syringe leg reads MainDor > RoofTop > Loft01 > Lobby >
  OperatingTheatre: most likely not a real walkable path. The walker will probably need the real stairs.
- `MasterKey`'s spot falls in the small `C5-1_Cell_4_5` box (unlinked). The walk aims at `GlowLampKey` (same spot,
  Office203) instead.
- 2nd-floor TV room spots (`Marker_CIA_TvRoom`, the agent's chair) are classed in `C5-1_ShowerRoom102` (ground
  floor, within the 60 cm y tolerance). `approach CIA_Agent_Madman` from Corridor200 will route via the ground
  floor: wrong.
- **NO PATH legs in the plan:**
  - exit: `face ElevatorDoorPanel01` (Corridor200 -> ElevatorShaft_02). Only a plan line: `face` does not route, and
    47 should already stand at the elevator after following the agent.
  - exit: `go TriggerNextLevel` (ElevatorShaft_02 -> C5-2_SecretStairway). This one will fail in the game:
    the shaft is avoided and the secret stairway has only the shaft gate.

## 4. The driver
- Data: `tools/re/walks/C5_1.ini`, run by `python tools/re/walk.py C5_1` (generic walklib driver).
- Steps: start, counter, lobby, syringe, kovacs, clothes, key, antidote, cia, elevator, exit.
- The syringe kill uses `shoot Scientist_Assistant PoisonInjection 80`: select the syringe, walk within 80 cm, face
  him, fire until he is dead. The `strangle` op is tied to the fibre wire, so it cannot be used here.
- The agent: `talk` first (RequestAntidote), then one `action` for GiveAntidote. If the action key's top entry is
  GiveAntidote, the talk itself gives it; the walk then just waits.
- No `bind`: no random scene int.

## 5. Open (guesses to calibrate on the first run)
1. **Floor changes:** the RoofTop hops (section 3). Likely needs stair pairing in levelnav (vertical gate offset)
   or hand waypoints.
2. **The exit leg:** no route into the shaft / secret stairway. Needs levelnav to allow the shaft bottom after the
   elevator leaves, or a straight walk op.
3. **The TV room:** the agent's spot is classed on the ground floor; `talk` / `approach` will route wrongly.
4. **Item names:** the walk assumes the inventory lists group names: PoisonInjection, KeySanitarium, AntiDope (the
   agent's script asks for "Antidope"). Kovacs's dress name `Scientist_Assistant` is a guess (clothes object
   `Clothes_Scientist_Assistant`).
5. **The syringe as `shoot`:** fire-button hold 0.4 s at 80 cm, from the front. The real syringe may need 47
   behind him or a longer hold. After the dialog he has 5 s before the SWAT cut sequence starts; `run 20` waits it
   out (cut length unknown).
6. **Kovacs's auto dialog:** `approach ... 250` should trigger it (needs 47 visible within 3 m). If he is not in
   a Dialog state within 30 s the step fails.
7. **The porch timing:** `run 6` after the steel cage for the inner door to open; zone 2 then zone 3. If 47 enters
   zone 3 before the door opens he is blocked.
8. **The first-aid cabinet:** pick_up presses action up to 4 times; the first may only open the cabinet door.
9. **The antidote spot:** `AntiDote` on the lockers (-1509, 620, 1080). The guides say "the desk in the cage";
   there are three more AntiDope pickups in the ward (`Pickup AntiDote#1`, `Pickup AntiDope`, `#0`). The cage may be
   locked (the master key's use is unknown).
10. **The give action:** whether the action key picks GiveAntidote or Talk. `wait !has AntiDope 15` fails if
    neither works.
11. **Following the agent:** follow gives up after 180 s; a locked door on his path needs 47 to open it (no op).
12. **The SWAT:** 47 carries the syringe in hand; the SWAT attack armed people in a non-SWAT dress. Holstering
    may be needed. Changing clothes in view of a SWAT man blows the disguise.
13. **The elevator panel:** `ElevatorDoorPanel01` (ground floor, y 100): whether one action opens the shaft doors.
14. **Portier checks:** `state SP_Portier Sit` until kovacs assumes the SWAT do not move him; GotoLobby is a guess
    at the stored state name (nested states may be stored as "Sit.GotoChairAndSit").
