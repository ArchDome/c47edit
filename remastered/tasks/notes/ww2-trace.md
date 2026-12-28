# ww2 trace: melee in C1_4 / C1_2 / C2_1 with nothing bought (paper, tree 14eb452c)

Read-only. No game run. Tree a2-join-trial-10c 14eb452c, read in a detached worktree (removed after).
Tags: [read] = scripts / level data / our code. [computed] = computed sight from the level files (no game). [guess].
Clean install read through C47_FRESH (no junction needed).
Pictures and tool outputs (they stay out of git) are in `C:/Users/c47runner/AppData/Local/Temp/claude/3ab32294ce5fb96e/d15c48ae-559d-4d3c-8e28-1361378f1824/scratchpad/ww2_pics/`.

## 0. Starting from A3's table (A3-review-osp-10c.md): where I agree, where I differ
- **Agree:** in 14eb452c the switch is OFF: `mod/features.ini:516` `world_weapons = no`, and `tools/build_mod.py:607` adds
  the items only when it is yes. The Coordinator's brief says "switch on". **To get the knives, the build must set
  `world_weapons = yes`.** Everything below assumes it is on.
- **C1_4, I differ.** A3: "first weapon only in guarded rooms", not proven. A3 left out two switches that are ON in 10c:
  `lei_gate = yes` (features.ini:153: the backyard gate opens from the street, the guard in the yard stops twice) and
  `kitchen_doors_open = yes` (:149). With them, the kitchen knife can be reached in the suit with no kill (section 2).
- **C1_2, I agree** with "not proven, leans not". The chauffeur part works. The negotiator part only has a shot window
  of a few seconds. No honest second way with what lies there (section 3).
- **C2_1, I agree and go further:** with the knife there, the transmitter is the only purchase on paper (section 4).
- Small fix to A3 / world-weapons.md: the c1_4_back picture says "patrol passes none". The yard guard walks four points
  (refPos1..4, script C1_4_RedDragonMemberRoof.sdl), not a ZLIST route, so world_weapons_pics.py does not draw him.
  He comes within 5.5 m of the knife (his point 2, `Pos2` at (4624, 2, 5024)). The sneak check in section 2 includes him.

## 1. Tools used
- `tools/re/world_weapons_pics.py` (C47_FRESH, a numpy stand-in for scipy.ndimage): the same verdicts as
  world-weapons.md, e.g. `c1_4_back C1_4: not in any start cone; nearest hostile 14 m; patrol passes none; floor clear`.
- `tools/re/levelnav.py` (rooms, doorways, door objects), `levelmap.characters / routes`, `basement_sight.Sight`
  (3D rays against the BlockSight faces).
- `tools/scratch/lei_gate/route.py 0 8 0 8` on the clean C1_4 with `rr_lei_gate.apply` (sneak model: 140 x 90 deg, 30 m,
  3 s margin, the 2 m rule, 47 sneaking at 1.33 m/s, the guard's round with the 8 s stops). Output: `ww2_pics/route.txt`.

## 2. C1_4: can 47 reach the kitchen knife (4080, 3, 4950) in his suit from the start, with no kill?

**Answer: yes, on paper.** It is a timed sneak past one guard. The start window is 14 s long and comes once in each 78 s round.
That is honest. No kill is needed.

The way [read]:
1. Start, then the side street, then right at the junction, then 25 m of street to the backyard gate (lei-gate PLAN.md
   "The way"). The street is public: being seen at the gate does no harm (no forbidden zone there; PLAN.md).
   The roadblock was moved 30 m east (`rr_lei_gate.py` roadblock(), `BACK = 3000`).
2. **The gate:** IronFenceDoor_01 / _02 open with the action key from both sides (`rr_lei_gate.py` gate(), WINGS).
3. **The backyard** (room C1-4_Backyard). The whole yard is a forbidden zone from the gate on (PLAN.md "Who can see him").
   In the suit he is a trespasser at once, so he must not be seen. There is one guard,
   RedDragonMemberRoof (Guard.sdl, gun drawn). His round: Pos1 (4926, 3290), Pos2 (4624, 5024), Pos3 (5202, 4607),
   Pos4 (5805, 1580). He stops 8 s at Pos2 and 8 s at Pos4 (`rr_lei_gate.py:292` STOPS, GUARD_EDITS:293). Round 77.8 s.
4. **The knife:** 1.2 m east of kitchen back door 2. That door is Door_Storage_02 at (3964, 225, 4996), the doorway to C1-4_Kitchen
   at (3960, 225, 4948) [read]. route.py's goal "kitchen door 2" is (4030, 4950), 50 cm from the knife.
5. Kitchen doors: in stock they were locked from the level start. Lei's init calls ProtectDoor(refDoor1..3)
   (sdl_c1_4 C1_4_Lei.sdl:252-254). `rr_kitchen_doors.py` turns that into a no-op. The knife lies OUTSIDE, so 47 does not need
   the doors. The chef's check (C1_4_Chef.sdl:57, IsInsideStdObj rAreaKitchen, then ThrowHitmanOut for "Hero" :342) works
   only inside the kitchen.

Computed (route.py, `ww2_pics/route.txt`):
`kitchen door 2  start windows (s after he leaves point 4): 3-17; quickest 34.6 s to the goal`.
One way: through the gate 3 s after he leaves Pos4, then (5350, 2310) at 13 s, (4630, 3510) at 25 s, along the kitchen wall to the door at about 35 s.
The way back out: start 20-57 s after he leaves Pos4 (`back` row). With the knife in hand, the yard guard himself is the natural
first kill: he is alone and walks away from 47 on the leg Pos3 to Pos4. His gun and Red Dragon suit come with him.
C1_4_RedDragonMemberRoof.sdl IsPriorityDress: RedDragon + Uzi/AK = may carry it openly.

Who else is near [computed, levelmap.characters]: the chef at 13.8 m and his helper at 15.2 m, both inside the kitchen
behind its wall. RedDragonMemberRoofTop3 (PatrolRedDragon) is at 16.7 m, on the roof at y 701. **The roof patrol is NOT in
route.py's model.** If he can look down into the yard by the kitchen wall, the window shrinks. That is the one open sight question.

No move needed. Fallback only if A3 finds that the roof patrol sees the spot: put the knife on the crates by the same door
(Crate_Wood_04 at (3877, 133, 5050), under the kitchen roof's overhang [guess: the overhang hides it from the roof]).
It is still "by the kitchen back door", and the reach is the same.

## 3. C1_2 without the bomb: one honest way with the knife plus the far R93?

**Answer: no honest way.** The chauffeur part works. The negotiator can only be killed in a few-second window.

What works [read, world-weapons-2.md A1-A2, scratch c12 scripts]:
- The knife at (70, 3, -1940) is 7 m from the chauffeur's pee spot `arrow1` (753, 0, -2118). He goes there 15 s after the
  arrival, then up to 10 times (C1_2_LimoDriver.sdl Begin / Guard / GoForAPiss). Knife from behind while he is
  unaware = the engine's instant kill (re-weapons-knife.md:18). Drop him into the sewer box below, then take his suit and his Beretta 92.
  The driver's suit + Beretta is a "priority dress" (C1_2_CheckSuit.sdl).

Why the negotiator is not honest [read]:
- He stands at MeetingPoint (-1524, 101, 1710) for 600 + 20 s (C1_2_BlueLotusNegotiator.sdl Guard: WaitForEvent(PlaceBomb, 600);
  Sleep(20)). No line from outside reaches him (world-weapons-2 A1, computed). Once he sits in the car he is hidden
  (BlueBase OnBackInCar). Then only DieIfInCar (the bomb) can kill him.
- Flushing him (a shot he hears: MSG_Sound type 1, ReportNewTarget, OnAttacked) sends him into EscapeInCar alone. That is a
  run of about 10 m from the door to the limo (-869, 0, 6): a window of 2-3 s for one chest shot.
- At the 620 s departure, his WalkToCar sends Msg_WalkToCar to bg0 and bg1 (EnterDelay 4 / 8 s). Each one who sits sends
  Vehicle_Continue 100 s later (C1_2_BlueBase.sdl OnBackInCar). The limo then drives off and fails the mission, whoever is dead
  (C1_2_Limo.sdl Drive2: MissionFailed). It needs no living driver. So the departure means three kills in about 10 s.
- Fact found here: MeetingPoint lies OUTSIDE InsideRestaurantBox. The box is centre (-738, 159, 1415), half sizes 420 / 200 / 400,
  so x -1158..-318 [read]. What keeps 47 away from the negotiator is the Blue Lotus AreaGuards (bCheckSuit, "Hero").
  BlueLotusMember#bg1 stands 1.1 m from him, RedDragonMember#inside3 1.0 m, the car guard 1.7 m. It is not that box.

Checked and dropped [computed, C1_4 geometry, which `c1_2_whole_map` grafts in]:
- VIP balcony (C1_2 whole map): 12 of 2380 balcony points have a line to his chest. All of them are at the Lobby door gap
  (x -2400..-2150, z 1350..1450). That is not a sniping spot (`ww2_pics/balc.txt`).
- The Lobby's back doors (whole map): from the VIPCorridor01 door 1 point of 63 is clear and unseen, at 8 m
  (-2250, 100, 2050). The Bar1 door: 0. Storage07: 12 clear, all seen by bg0, bg1 and inside3 (`ww2_pics/back.txt`).
  Also, in C1_2 the whole-map mansion has no way in from the street: the stock C1_4 backyard gate is shut, and
  lei_gate is C1_4-only (c1-2-whole-map.md section 5).

What would open a second way (none built, for the Coordinator):
1. **Recommended, a small script change:** at the end of the meeting the negotiator walks to the limo and waits about
   10 s at its door, "for the driver", before EnterCar. bg0 and bg1 do not move until he sits. (Today they get Msg_WalkToCar at once.)
   This gives an R93 window of about 10 s from the far-west alley, and a quiet way: 47 in the driver's suit (already won with the
   knife) waits at the car door and stabs him from behind as he arrives (instant kill on the unaware). Then bg0 and bg1 come out
   hunting. The rest is the loud part of world-weapons-2 A2.3 (7 men, R93 + Uzis), which nothing can fail except 47's death.
2. The whole map + Lei's gate in C1_2 too (a later step, c1-2-whole-map section 5) gives the empty mansion and kitchen. But the
   lines into the Lobby are only slivers (above). It does not give the second way by itself.
3. The kitchen: C1_2 has no kitchen without the whole map. With it, the kitchen is an empty room. No help on its own.

## 4. C2_1: with the knife, is the transmitter the only purchase?

**Answer: yes, on paper.** Each objective, what it needs, and where that comes from [read: walkthrough-c2_1.md, scratch c21sdl scripts]:

| Step / objective | Needs | Comes from (nothing bought) |
|---|---|---|
| First kill | a weapon, a lone target | Pentagon knife at (10716, 3, -6400) (`rr_world_weapons.py:48`): in no start cone, nearest hostile 33 m [computed]. Lone targets: three patrollers on separate routes (Patrolling/Gangmember01 / 03 / 05, PatrolGuard.sdl, EnemyPoses/Patrol1..3). Patrol3 passes 37 m from the knife [computed]. The barrel men stand in pairs or threes (bad first targets). Knife from behind = instant kill. He drops an Uzi (osp-audit row C2_1) |
| Gang suit | a gang body | the same kill. DutchGangmember01 lets only DutchGangMember_01 / _02 open the strip joint (DutchGangMemberGuard01.sdl:335-336) |
| Stripper show | talk inside the joint + dressing room | no item (walkthrough-c2_1 1.4-1.5) |
| Six DutchGangmembers dead (Ivan comes) | guns for 01-06 + 6 dogs at the warehouse | the Uzi(s) from the dead. Kill 01 / 02 only after they are in the warehouse (InWarehouse) |
| Suitcase + GangCar | the transmitter put into the money case | the case lies in the level (Ivan.sdl:107-108 moves `Suitcase` to WarehouseN\PosSuitcase). **The transmitter: shop only, 4000 (the allowed exception)**. Putting it in the case completes both (AttachTrackingDeviceSuitcase) |
| Ivan (the deal) | 47 seen by Ivan, holding the case | Ivan.sdl:223-226 takes 47's SuitcaseMoney, or the level's case. Mission status 1 if Item.Contents holds the transmitter (:240) |

Nothing else needs a shop item. The GPS receiver is only a map aid. The walk's Hardballer / Beretta SD are a choice, not a need.
Open points: ivan_body_reaction = yes, so bodies must be out of Ivan's sight. The warehouse fight is loud: 6 men + 6 dogs with
Uzis. Side note (world-weapons-2 B3): C3_1's `least` 4700 counts a knife that now lies in C2_1.

## 5. What A3 should play (build with world_weapons = yes; the other switches as 10c)
1. **C1_4 knife:** suit, no loadout. Street to the backyard gate. Watch the yard guard leave Pos4 (5805, 1580). Go in 3-17 s later along
   (5350, 2310), then (4630, 3510), then the kitchen wall to (4080, 4950). Pick up the knife. Pass = no warning and no attack. Note whether
   RedDragonMemberRoofTop3 on the roof (2829, 701, 3839) sees 47. Then stab the yard guard from behind and take his suit and gun.
   The game test should print the knife's floor height and that it can be picked up.
2. **C1_2 chauffeur:** knife from (70, 3, -1940). Stab the driver at arrow1 (753, 0, -2118), sewer box, suit + Beretta. Pass = the car guard stays calm.
   Then try the flush shot once (world-weapons-2 A2.2) and time the negotiator's run from the door to the limo (seconds). That number
   decides whether proposal 3.1 is needed. My expectation [guess]: under 4 s.
3. **C2_1 miser run:** buy only the transmitter. Knife at (10716, 3, -6400). Follow Patrol3 (Gangmember05) and stab him from behind:
   Uzi + suit. Then the stripper, the car to the warehouse, the six + dogs, the case + transmitter, Ivan. Pass = mission status 1.

## Proven / not proven
Proven (read / computed): the switch state; the C1_4 way and its computed windows against the yard guard; the C1_2 script
rules and that no honest kill window exists with what lies there; the C2_1 item chain (only the transmitter is bought).
Not proven: anything in play. In particular: the roof patrol over the C1_4 yard; the knife lying flat and pickable at 3 cm;
the flush run time in C1_2; the lone-patroller kill and the warehouse fight in C2_1.
