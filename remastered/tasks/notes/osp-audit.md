# The miser audit: can every goal be done with nothing bought? (job 209, 2026-12-27)

Paper only: no game was run, no plugin code changed. Owner's rule 3 (C47-comms/osp.md): every mission can be beaten
with nothing bought in the laptop shop. Rule 5: existing placements stay; we only add.

Tags: **[script]** = read in the level files, the level scripts or our tools. **[guess]** = not read, reasoned.

## 1. The goals that fail the miser (the Owner's table)

### A. Impossible with nothing bought

| Mission | Goal | What is missing | Proposed fix (add only) |
|---|---|---|---|
| C1_1 | RedDragon (kill the Red Dragon negotiator) | No weapon at all. Nothing lies about [script]. Every guard has an Uzi, but 47 has no way to kill the first one bare-handed [guess: the game has no unarmed attack, and our build adds none, see 2.3]. | Place a **Beretta 92** (group `GunBeretta92` is in C1_1 [script]) and an **Oyabun knife** (`CloseCombatKnifeOyabun`, in C1_1 [script]) in the west alley by the west service lift (room C1-1_WestRoad, lift LiftA at -3760, 0, 2159 [script]). The guides' pistol routes then work: from the south road, or from behind the dumpster as he leaves the car. Option if the pistol shot (about 26 m) proves too hard in play: the **R93 in its rifle case** (`SuitcaseSniper` and `RifleR93Tactical` are in C1_1 [script]) on the west roof, at the top of that lift. |
| C2_1 | Suitcase (the transmitter in the money case) | The **GPS-Transmitter** is sold only in the shop (4000) [script]. No copy lies in the level and no script creates one [script]. GangCar.sdl and the level's case message look for it on 47 [script]. | Place **one GPS-Transmitter** in the world, at 47's start (21099, 0, 2995 [script]), as the client's drop. Option B (a goal change instead of a placement): give the shop row price 0, like the GPS receiver beside it (0 today [script]). |
| C2_1 | GangCar (the transmitter on the gang car) | The same transmitter [script]. | The same fix. (The case message also completes GangCar [script, walkthrough-c2_1.md].) |
| C2_1 | Ivan (the deal) | Ivan comes only when all six Dutch gang members are dead [script]. Nothing lies about but the money case and binoculars [script]: **no weapon**, so the first kill can't happen [guess, as C1_1]. And the deal counts as won only if the case holds the transmitter [script]. | The transmitter above, plus a **Pentagon knife** (`CloseCombatKnifePentagon`, in C2_1 [script]) at the rail storage area, by the containers (C2-1_StorageArea_01, Container_01 at 10907, 73, -6148 [script]): it must lie OUTSIDE the strip joint, because the joint's door needs the gang suit [script]. Then the gang's Uzis drop from the dead [script]. Optional for rule 4: a **sawn-off shotgun** (group in C2_1 [script]) behind the strip-joint bar. |

### B. Unsure (a fix is proposed anyway)

| Mission | Goal | Why unsure | Proposed fix (add only) |
|---|---|---|---|
| C1_2 | BlueLotusNegotiator | The intended route needs the **car bomb**, sold only in the shop (3000) [script]: the mission script takes `BombCar` from 47's inventory to plant it [script]. Without it only a gunfight is left, with one loose R93 far to the west [script], which is LOUD in our build (`sniper_swap` [script]). Whether the limo then leaves (and fails the mission) is not known [guess]. | Place **one BombCar** (group `BombCar` is in C1_2 [script]) next to the existing loose R93 "Sniper" in the far-west alley (C1-4_RoadOutside05a, -5875, 48, -3953 [script]): one drop from the client. |
| C1_2 | BlueLotusBodyGuards (all 8) | Same: the guides kill the four street escorts with the car blast. A gunfight "rarely gets everyone" (guides). The chauffeur must die quietly before the plant (the car guard checks for the chauffeur's suit [script]), and nothing quiet lies about [script]. | The BombCar above, plus an **Oyabun knife** (`CloseCombatKnifeOyabun`, in C1_2 [script]) by the garbage cans behind the restaurant (GarbageCan_03 / _04, about -600, 0, -555 [script]) for the chauffeur. |

### C. Possible, but only a loud route or a guess holds it (no fix needed for rule 3; offered for rule 4)

| Mission | Point | Optional fix |
|---|---|---|
| C1_4 | The first weapon lies only in guarded rooms: AKs in the guard lobby and the basement, R93s in a guard storage room and the basement [script]. So every miser route is loud until 47 holds a gun [guess]. | A **kitchen knife** (`CloseCombatKnifeKitchen`, in C1_4 [script]) in C1-4_Kitchen near the back exit (the back doors are never locked in our build: `kitchen_doors_open`). |
| C3_1 | The free weapons are the kitchen's knives and cleaver [script]. Whether a knife sets off the hotel's metal detectors is not known: the detector is engine code, the scripts only get its alert [script]. | None needed if knives pass. If they don't: the Fritz sauna kill needs no weapon [script], and the Luger lies on Frantz's desk [script]. |
| C1_3 | The kitchen knife lies in the bar's room [script]. The front-door frisk removes "weapons" (engine message) [script]; whether a knife counts is not known. The guides' answer works anyway: hide the weapon in the toilet before the frisk. | None. |

**Count: 33 goals checked. 27 possible, 4 impossible, 2 unsure.**

## 2. What a miser has, in every mission

### 2.1 What 47 starts with for free
- **Nothing**, in every mission. Every row of every shop has a price, the wire (110) and the Hardballer (550) too
  [script: HitmanDlc's shop table plus the laptops' prices, read with economy_model.stock()]. The laptop remembers the
  last loadout, so a miser must untick everything [script: a2-red-economy2/NOTES.md, walks/loadout.ini].
- The one free shop row: C2_1's **GPS-Reciever** (price 0) [script]. It is a map aid only.
- The levels give no start items. No script hands 47 a weapon at the start [script: every `Item.CreateItem` /
  `SetOwner` in the 12 levels' scripts was read]. Script items come later: C1_3 toilet key; C1_4 flyer, safe code,
  poison, soup, and the Hardballer after Tzun dies; C3_1 keys; C4_3 the bomb remote (after planting) [script].
- Carry-over: the jungle is one job. C4_2 and C4_3 have no shop and carry C4_1's kit [script: economy_model JOB_OF,
  rr_old_gear]. That found weapons also carry over is the guides' word [guess]. C5_2 has no laptop either; what 47
  brings from C5_1 is a guess [guess].
- Our build's extras give nothing free: old gear, the coin (25), the syringe, the 2x pistols and the new
  Silverballers are all shop rows [script: rr_old_gear, rr_coin_item, rr_syringe, rr_second_pistols,
  rr_new_pistols]. The economy (economy.txt) only prices shop rows and kills; nothing is handed out [script].
  `laptop_jobs.py` is test plumbing (it runs tests on the other machine), not a game feature [script].

### 2.2 What dead men drop
- Every armed man has one weapon in the level data (`Weapon` on his character object) [script]. All of these can
  be picked up (`HeroCanPickup` 1) [script]: Beretta 92, Hardballer, Desert Eagle, Uzi, MP5, MP5 SD, AK47, AK103,
  M16, M60, sawn-off, Persuader, and the C1_4 chef's meat cleaver.
- Not pickable in our build: the natives' **blowguns** (C4_1, C4_2), the asylum **stun guns** (C5_1, C5_2) and Lee
  Hong's **sword** (C1_4): `HeroCanPickup` 0 [script]. Our build makes them pickable only with `armory = yes`
  (rr_armory_groups SECRET), and the armory is off [script: features.ini]. The hand-made C4 levels set the blowgun
  pickable, but the build grafts only meshes and moved objects from them, not this property [script:
  c47_handmade_split].
- A dead man's gun is only reachable after a first kill. Bare hands can't kill [guess: no unarmed attack in the
  game; our build's pistol whip needs a pistol and is off; no other unarmed takedown exists, script: features.ini].
  So **a mission without a loose weapon (or a no-weapon kill) is closed to the miser**.

### 2.3 What lies about
- Read from every loose item (`ZITEM` outside the clip tree) of the 12 levels, with world positions and the room
  box each falls in [script]. The stock table in osp.md is right. Details per mission below.
- **Our build adds no loose item anywhere** [script]: no build step creates a `ZITEM` (rItemGroup appears only in the
  level editor). Build steps add item GROUPS (for the shop) and change who carries what (C1_4 Tzun: the Desert Eagle,
  `tzun_deagle` [script]).
- The built TEST install (C:/GameDev/C47/build) is from 2026-11-30, older than this join. Its 12 levels have the same
  loose items and carriers as the clean install, except Tzun's Desert Eagle [script: compared item by item].

### 2.4 Is C2_2's "ExtraItems" group reachable?
**Yes [script for positions, guess for the walk].** It is not parked out of sight:
- Seven of its eight items (Hardballer, Beretta 92, Beretta 92 SD, Franchi, MP5 SD, WA2000, CarBomb, plus sniper
  ammo) lie inside the room box **C2-2_TruckInside_01** (23968..24920, 932..1173, -5556..-5223): the arms truck's
  trailer on Pier_03 [script]. Their heights (993-1046) are on crates above the trailer floor (932) [script].
- The trailer's rear doors (Left_Dor / Right_Dor) stand at its gate, with steps ("Kitchen Stairs", 854) up from the
  pier floor (800) [script]. Its gate Gate_01 and the outside's Gate_31 are 1.5 m apart (our route tool pairs
  doorways only within 1.5 m, so it lists none; the geometry is a doorway) [script].
- The level marks it on the in-game map (`WeaponTruckMap`, a map object) and has a warning box `ApproachTruck` (7 x 3
  x 6 m) around it [script]. A respawn point (RespawnPos_02) stands inside it [script]. The guides' alternative "get C4
  from a trailer" is this truck [guess].
- The eighth item, the **minigun**, lies on the ship, room C2-2__2ndDeckCargo_B [script].
- The items carry the same header flags as every other pickup; no script hides them [script].

### 2.5 What only the shop sells, that a goal needs
| Mission | Item | Needed for |
|---|---|---|
| C1_2 | BombCar (3000) | both kill goals on the intended route [script] |
| C2_1 | GPS-Transmitter (4000) | Suitcase, GangCar and the deal's success [script] |
| all | fibre wire (110) | no goal strictly; it is the quiet first kill everywhere [guess] |

Not shop-only: C2_2's car bomb (in the truck), C4_3's C4 (on Ochoa's desk), C5_1's syringe (two in the level) [script].

## 3. Per mission

### C1_1 Kowloon Triads in Gang War
- Goals [script, re-objectives.md]: RedDragon (kill `RedDragon_ChiefNegotiator`); BlueLotus (starts done, undone if
  `BlueLotusNegotiator` dies); exit (ExitBox on the south road).
- Free: nothing. Loose: **nothing** [script]. Dead men: 14 Uzis, the heli gunner's M60, the negotiators' Berettas
  [script]. Shop-only need: a weapon of any kind.
- RedDragon: **impossible** (table A). He talks 120 s, then leaves; attacked or alarmed, he flees: fail [script].
- BlueLotus: possible (do nothing) [script]. Exit: possible [guess].

### C1_2 Ambush at the Wang Fou Restaurant
- Goals [script]: BlueLotusNegotiator; BlueLotusBodyGuards (a count of 8: bg0, bg1, the car guard, the chauffeur,
  SE1..SE4); exit (full success only with all 9 dead).
- Free: nothing. Loose: one **R93** ("Sniper") in the far-west alley, C1-4_RoadOutside05a [script]. Dead men: Uzis,
  two Persuader shotguns (exit guards), the chauffeur's and the negotiator's Berettas [script].
- Shop-only: the **BombCar** [script]. The plant gives 47 the remote by script [script].
- Both kill goals: **unsure** (table B). Exit: possible.

### C1_3 The Massacre at Cheung Chau Fish Restaurant
- Goals [script]: RedDragonMemberKilled, RedDragonMemberHidden (the sewer), PoliceChiefKilled,
  AmuletLeftInRestaurant, exit (the escape car).
- Free: nothing. Loose: **kitchen knife** at 1059, 198, 211, in the room box C1-3_Kitchen, the same box as the bar
  where 47 asks for the toilet key [script]. The amulet is carried by the Red Dragon man [script]. Dead men: Berettas,
  the bartender's sawn-off [script].
- Route [guess]: key from the bartender, knife from the kitchen, stab the Red Dragon man by the sewer grate (knives
  kill in 2-3 stabs in our build, `one_hit_knives` [script]), drop him in, take suit and amulet, hide the knife in the
  toilet, pass the frisk, take it back, kill the chief, drop the amulet, out of the window.
- All five: **possible** [guess, see table C].

### C1_4 The Lee Hong Assassination
- Goals [script]: FindSafeCombination, FindSafeLocation, DeliverJadeFigure, EliminateLeeHong; exit by boat (all
  four Status ints).
- Free: nothing. Loose: 3 AK47 (C1-4_GuardLobby; two in C1-4_Basement_Corridor07), 2 R93 (C1-4_GuardStorage05,
  C1-4_Basement_Corridor04), 2 Kevlar [script]. The Hardballer is handed over after Tzun dies [script]. Dead men:
  Uzis, Berettas, AKs, the chef's meat cleaver, Tzun's Desert Eagle (our build) [script]; Lee Hong's sword is not
  pickable [script].
- No goal needs an item from the shop: the safe code, the jade and the poison come from people [script]. The
  brothel opens with the bartender's flyer, no suit needed [script: the flyer guard checks BrothelInvitation].
- All five: **possible** [guess], but loud until the first gun (table C). Lee Hong can be shot; the soup route needs
  a waiter's suit and so a kill [script].

### C2_1 Gunrunner's Paradise
- Goals [script]: GangCar, Suitcase, Ivan; the deal ends the level (won only with the transmitter in the case).
- Free: the GPS receiver (price 0) only. Loose: the money case, binoculars on a crane [script]. **No weapon.**
  Dead men: Uzis (street gang, Dutch gang), Ivan's Beretta (Ivan must live) [script].
- Shop-only: the **GPS-Transmitter** [script].
- All three: **impossible** (table A).

### C2_2 Plutonium Runs Loose
- Goals [script]: Boris killed, Nuke disarmed, Ship secured (the engine start ends the level).
- Free: nothing. Loose: the truck's seven items and the ship's minigun (2.4) [script]. Dead men: Berettas, MP5s,
  M16s [script].
- Disarming and starting the engine are context actions, no item [script, walkthrough-c2_2.md]. Boris's car-bomb
  death works with the truck's free CarBomb [script: Boris reads scene int CarBombArmed].
- All three: **possible** [guess on the route to the truck: about 330 m from the start through the mercs' gates].

### C3_1 Traditions of the Trade
- Goals [script]: FrantzFuchs, Bomb (decided at the exit), exit.
- Free: nothing. Loose: 3 kitchen knives and a meat cleaver (the kitchen's group, west wing), the Luger and Frantz's
  papers by room 202, the briefcase (room B200#02), the X-ray bomb (X-ray room 300), keys, towels, the flower box
  (a shotgun, shown by the florist) [script]. Dead men: Berettas, Desert Eagles [script].
- Fritz dies in the sauna by the handle, no weapon [script]. Frantz: a kitchen knife, then the guards' guns [guess].
  The bomb: briefcase plus X-ray bomb, both lie about [script].
- All three: **possible** [guess, table C].

### C4_1 Find the U'wa Tribe
- Goal [script]: Idol Secured (the chief's script ends the level once the idol is given and his brother is free).
- Free: nothing (this is where the jungle kit is bought). Loose: crate 03 two Berettas, crate 07 an M16, crate 09
  two M60s, the bridge tower an R93; the idol at the wreck [script]. Dead men: about 58 AK47s, AK103s, M60s [script].
- The brother is freed only when the guards beside him are shot [script, walkthrough-c4_1.md]: the tower R93 or a
  found rifle does it.
- **Possible** [guess on reaching crate 03: about 150 m from the assumed start].

### C4_2 The Jungle God
- Goal [script]: Escape Through Hidden Passage.
- Free: what 47 carries from C4_1 [guess]. Loose: an M16 [script], three pig items [script]. Dead men: 9 AK47s
  [script]; blowguns not pickable [script].
- The jaguar needs food: a body or a pig [script]. The loose M16 is enough to make one.
- **Possible** [guess].

### C4_3 Say Hello to My Little Friend
- Goals [script]: DrugLord, SecretLab (LabDestroyed), exit (the plane shows when both are done).
- Free: what 47 carries [guess]. Loose: start crate 13 (four Pentagon knives, Kevlar), crate 12 (two AK103s,
  Kevlar), tents (M16s, minigun, silenced Beretta, Kevlar), tower R93, hangar M60s, a silenced Beretta in the
  mansion, and **the C4 bomb plus an M60 in Ochoa's office** [script]. The plant gives the remote by script [script].
- All three: **possible** [script for the items].

### C5_1 The Setup
- Goals [script]: Kovacs (the engine never marks it done: no script completes it, re-objectives.md); reach the lab.
- Free: nothing; the shop sells no weapons (Kevlar, compass, binoculars; our build adds the syringe row) [script].
  Loose: **two syringes** (office 201 and the 2nd floor north toilet), Franchi x2, Uzi x2, WA2000, two Persuaders,
  M16, Hardballer, the master key, three antidotes, the patients' toys [script]. Stun guns not pickable [script].
- Both: **possible** [script for the items].

### C5_2 Meet Your Brother
- Goal [script]: kill Ort-Meyer (his death sends mission success).
- Free: what 47 carries from C5_1 [guess]. Loose: a Persuader (Lab-104), an MP5 and Kevlar (clone lab), the minigun
  (Lab-103), and the training area's guns and knives in its own sub-level [script]. Dead men: Hardballers, MP5s,
  MP5 SDs [script].
- **Possible** [script for the items].

## 4. How this was read
- Loose items: every `ZITEM` outside the clip tree (template group, world position from the level's matrices, the
  smallest ZROOM box around it), in the clean install, the TEST build and the hand-made levels.
- Carriers: the `Weapon` ref of every character object; `HeroCanPickup` and `Price` of every item group.
- Scripts: the levels' .sdl files, read in memory from the clean zips (nothing extracted into the repo).
- Shop: economy_model.stock() (HitmanDlc's shop table plus every laptop's prices and masks).
- The scratch scripts stay outside the repo (they print game data).

## 5. Proven / not proven
- Proven (read in the files): the loose items, carriers, pickup flags and shop rows above; that our build adds no
  loose item; that C2_1's transmitter and C1_2's car bomb exist only in the shop; that C1_1 and C2_1 have no loose
  weapon; that C2_2's truck items lie inside the truck's room box, by its rear doors.
- Not proven (no game run): that 47 really walks into the C2_2 truck; the "possible" routes, each played with nothing
  bought; that bare hands cannot kill (stock knowledge, not read in the engine); whether knives pass C3_1's metal
  detectors and C1_3's frisk; what C4_2 / C4_3 / C5_2 carry over; the exact spots of the proposed placements (they
  need one look in the level editor and one walk each).
