# C3_1 (Traditions of the Trade): mission flow, the engine state per step, the walk data (2026-12-03)

Sources:
- The web walkthrough summary in `tasks/notes/walkthroughs.md` (section C3_1).
- The C3_1 level scripts (Scripts/C3_BudapestHotel in the clean level zip, read in the gitignored
  `tools/re/headless_runs/scripts/C3_1/`), described here in prose.
- `tasks/notes/re-objectives.md` section 5 (the C3_1 LevelControl class: objectives and how they complete).
- Object names and positions from `tools/re/levelnav.py --find` and the level's placed items (ZITEM -> item group).

**Nothing here was run in the game.** The walk data is `tools/re/walks/C3_1.ini`, run by `tools/re/walk_c3_1.py`
(or `walk.py C3_1`). See section 5 before the first run.

## 1. The real flow, corrected against the scripts
Who is who (object names, which the driver uses):
- **`Frantz Fuchs`** (with a space) is the target. Script Terrorist. He stands in the shower of room 202 the whole
  level. He is deaf: sounds do nothing. When he SEES 47 he sends HelpTerrorist to both terrorist guards (they hunt
  47) and begs. His death completes objective **FrantzFuchs** (the C++ ActorDead handler reads scene bool
  `bFrantz Fuchs`).
- **`Dentist`** is his brother Fritz (script FritzFuchs). He loops: men's dressing room booth (changes to a towel),
  sauna, pool (3 minutes floating), back to the booth (coat), restaurant table, casino, then the sauna again. Scene int
  **FritzFuchsPosition**: 1 sauna/pool, 3 dressing room/restaurant, 2 casino (it is set at the start of each leg).
  Turning the sauna handle while he sits in the sauna, or wiring him in the pool, kills him quietly (scene bool
  DentistQuietDead = 1; a loud death makes the dentist's receptionist call the police extras). He is not needed for
  either objective.
- **`Terrorist_Guard_01`** stands outside 202's door (spot TerroristGuard) and protects the door. He lets 47 in only
  in the bellboy suit (talk; then guard 02 sits down and throws 47 out after 20 s, or at once if 47 walks to the
  bathroom side). The door unprotects while 47 is inside the room box TerroristRoom.
- **`Terrorist_Guard_02`** walks between a spot inside 202 and the balcony (TerroristGuard02Pos02), where he looks
  around and smokes. If 47 enters the room box (not as the cleaner) he turns aggressive and attacks on sight. **When
  `Frantz Fuchs` dies he hunts 47.**
- `Terrorist_Guard_06` guards the dentist's floor (3rd floor west) with a hidden blocker box; `Terrorist_Guard_07`
  in the dentist's office attacks 47 on sight, in any clothes. Police guards stand in the dentist's reception.
- Bellboys (`Bellboy`, `Bellboy#0`, `Bellboy#1`) vacuum the east-wing rooms one by one. At each door the bellboy
  script puts the **KeyHotelMaster** item into the door, vacuums, then takes it back and locks the door. If the key is
  gone he walks to the front counter and gets a new one (state LostKey). He skips 201/202 until guard 01 is dead.
- The receptionist (`HotelReceptionist`) shows the guest book (room 202). With Frantz's room key (KeyHotelFuchs) he
  fetches Frantz's mail (Envelope01); the florist (`Flowershop_Dealer`) then shows the shotgun flower box. Optional.

Corrections to the web walkthrough:
1. **Wire guard 02 before Frantz.** The guide says Fuchs first, then the guard. The guard's script hunts 47 the moment
   Frantz dies, so the quiet order is the guard first (on the balcony, back turned), then Frantz.
2. **Fritz's sauna kill is optional.** No objective and no door needs it. The walk skips it (and the bathing suit).
   It stays the documented alternative.
3. **The bomb objective is judged at the exit.** "Bomb" is set by the C++ exit-box handler from its Kitchen /
   Entrance / BombXRay checks: 47 must leave with the bomb (BombXRay) in Frantz's briefcase. Nothing completes it
   earlier.

Placed items (object name -> inventory item): SuitcaseBomb -> **SuitCaseBombXray** (Frantz's briefcase, in 202);
BombXRay -> **BombXray** (the X-ray room, 3rd floor west); KeyFrantzFuchs -> KeyHotelFuchs, FrantzFuchsLuger ->
GunLugerP08, SignDoNotDisturb, BusinessCardDentist and two envelopes on 202's desk.

Exits: ExitBox_01 (kitchen emergency exit, the guide's), ExitBox_02 / ExitBox_03 (the front; the car spot
Pos_Hm_Place_Carbomb is next to 03). Metal detectors make the hotel guards attack a 47 carrying guns.

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes |
|---|---|---|
| start | level | Objectives FrantzFuchs and Bomb, both not done. Fritz starts GotoSauna: FritzFuchsPosition = 1, the sauna handle action disabled, DentistQuietDead = 0. Portier: letters hidden, dialog 1. Florist: flower box and shotgun shells hidden. Male bath attendant's blocker Box2 hidden |
| master_key | a bellboy | **KeyHotelMaster in 47's inventory**, its owner changed from the door. The bellboy later finds it gone: LostKey, walks to the counter, a NEW KeyHotelMaster item is created for him. His RoomNumber / state move on |
| guard2 | Terrorist_Guard_02 | Dead (being.sdl Dead state: scene bool `bTerrorist_Guard_02`, body counter). His OnDead unprotects 202's door. Body on 202's balcony |
| frantz | Frantz Fuchs | Dead: scene bool `bFrantz Fuchs`, **objective FrantzFuchs done**, body count. Guard 01 is not told (no handler) and must still be in state Guard |
| case | briefcase | **SuitCaseBombXray in 47's inventory** (ZITEM SuitcaseBomb picked up, gone from the floor) |
| bomb | X-ray room | 47 holds the case and takes the bomb: the BombXray item goes **into the case** (owner / attachment change; how the engine stores it is not known). Guards 06 / 07 must not be alarmed |
| exit | LevelControl | ExitBox_01: **objective Bomb done**, mission status set, the kitchen exit cut sequence, level ends |

So a save of C3_1 must bring back, beyond positions and the living / dead:
- **Objectives:** FrantzFuchs, Bomb (Bomb only flips at the exit).
- **Scene ints:** FritzFuchsPosition. **Scene bools** (not checkable by the driver yet; `scene` reads ints through
  the store's int getter, bools may live apart): DentistQuietDead, `bTerrorist_Guard_02`, `bFrantz Fuchs`.
- **Items:** KeyHotelMaster (47's, and the bellboy's replacement key), SuitCaseBombXray, the bomb inside the case
  (not checkable by the driver yet: no condition reads an item's container).
- **Door locks / protection** (not checkable by the driver yet): ProtectDoor on 202's door (guards 01 / 02), guard
  06's blocker box (hidden / unhidden), the bath attendants' Box1 / Box2, the rooms the bellboys locked.
- **Script members** (not checkable by the driver yet): guard 01 bHasTalkedToHitman / bTalkToHitman; guard 02
  bCleanerEnters / bAgressive (bAgressive = true once 47 has entered the room box); Fritz iDialog / bInPool; portier
  DialogNr / iFrantzLetters; florist DialogNumber / bHasShutgun; bellboy RoomNumber, bHasVacuumCleaner,
  bEnterRoom202.
- **States:** guard 01 Guard (not Alert.HuntTarget), the bellboy's cleaning state.

## 3. Navigation notes (re/levelnav.py)
- Floors: ground y about 0, 2nd floor about 550, 3rd floor about 1050 (centimetres).
- Room 202 is `C3-1_Room_Type_B200#02` (corridor door at Corridor_203a, bathroom door, balcony door to the facade).
  Room 201 is `C3-1_Room_Type_B200#12`, just west of it.
- **Room 201 has no gates of its own in the level data**, so the room graph has no way in or out. Its corridor door is
  Corridor_203a's Gate_06 and its balcony gate is the facade's Gate_30, but they pair with nothing. The offline plan
  shows NO PATH for the legs Gate_06 -> NGDoor_Balcony -> TerroristGuard02Pos02 and back. Inside 201 47 must walk
  straight from the door to the balcony door (about 8 m). A walklib fallback ("no room path: walk straight") or a
  forced pairing would fix it.
- The balconies of 201 and 202 are both in the facade box, so the hop between them is a straight walk.
- The men's sauna rooms (Mens_Sauna, Mens_Sauna_Shower) connect only to each other in the graph. The Fritz
  alternative would need explicit points through the pool.
- The plan to the bomb goes up to the 3rd floor and in through Roof_Pool > Dentist_Office_300 > Dentist_Corridor_300
  (past guard 07, who attacks on sight). The guide's way is over the A/C units and in through an open X-ray-room
  window: that is not a portal, so the graph doesn't know it.
- The kitchen exit route passes the chef, who walks up to 47, warns him, and runs for help if 47 stays 10 s.

## 4. The driver
- `tools/re/walks/C3_1.ini`, steps: **start, master_key, guard2, frantz, case, bomb, exit**. Played by
  `python tools/re/walk_c3_1.py` (options of walk.py: `--until`, `--from`, `--keep-saves`, `--plan`, `--probe`).
- Start loadout: `needs = PianoWire` (the briefing laptop's profile equipment). No guns needed, and
  carrying guns past the metal detectors is a risk. Check what 47 really starts with using `--probe`.
- Random elements: none bound. Fritz's loop timing and the bellboys' rooms depend on time; the walk takes the nearest
  bellboy (`nearest BB ...`).
- The checks only use conditions true on a correct play; "until" ends the ones that stop holding.

## 5. Open (guesses to calibrate, riskiest first)
1. **The target's name has a space.** `Frantz Fuchs` cannot be written in an op or a condition (walklib splits on
   spaces). The ini uses `Frantz_Fuchs`, which is NOT a character (it is the LOD model group). walklib needs a small
   change: try the name with "_" replaced by spaces when no character has the exact name. Until then the frantz
   step and its checks fail.
2. **The master key.** The guess: approach the nearest bellboy, wait for a cleaning state, let 8 s run (his door
   animation puts the key in the door at about frame 100), then press action around 47. The door spot isn't known, so
   47 may be inside the room near the bellboy rather than at the door. Better: compute the door spot from the room
   (the script's "outside door" offset per room type) or follow him until he stops at a door. Also unknown: which of
   `Bellboy`, `Bellboy#0`, `Bellboy#1` run the BellBoy script, and whether 201's door needs the key at all.
3. **Wiring guard 02 on the balcony.** It needs him on the balcony with his back to 47. The walk doesn't wait for
   that (no condition reads a character's spot). Entering the room box first makes him attack on sight.
4. **Frantz in the shower.** Whether 47 can get behind him without being seen. If he sees 47, both guards are told
   (guard 02 is dead by then; guard 01 hunts).
5. **The bomb.** Whether `use SuitCaseBombXray BombXRay` (case in hand, action at the bomb) puts the bomb in the case.
   Whether the bomb then shows in the inventory as BombXray (the walk checks only the case). And the route: the graph
   goes past guard 07, while the guide goes through the window from the A/C units. That needs explicit points once
   the walkable ledge is known.
6. The room 201 legs (section 3), and leaving 202 over the balconies instead of past guard 01 at the door.
7. Inventory names: the checks use item group names (KeyHotelMaster, SuitCaseBombXray), assuming the inventory reader
   reports those, as in C1_4.
8. `state Terrorist_Guard_01 Guard` after the kill: assumes his idle state name is exactly Guard (it can show
   DialogRun briefly if 47 is seen near him).
9. The exit: `wait obj Bomb 30` after ExitBox_01. Is the objective table still readable after the level ends?
   (re-objectives says it is filled until the next level start.)
