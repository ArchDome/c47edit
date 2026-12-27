# Guards through walls (playtest 042) and guns on the water (Q48), night of 2026-12-24

Files changed: `plugins/c47menu/src/npc_collide.rs`, `plugins/c47menu/src/hunt.rs` (causes of 1), `tools/rr_water_walls.py` (2), one ini
comment in `tools/build_mod.py`; tests `test_hunt_walls.py` (new), `test_water_guns.py` (sewer spots, run by `test_water_guns_banks.py`).

## 1. Guards running through walls
**Where the owner saw it** (042 voice notes 12:22:37 "these dudes are just straight up running through walls", 12:36:15 "guard pathing";
session log): C1_4, 47 in the passage between lobby and restaurant (-365, 114, 2790), game time 105-145 s, after strangling
AsianBodyguardOld_LobbyStrg7. The hunters: AsianBodyguardLobby1, AsianBodyguardFLobbyPatrol, AsianBodyguardF_sf_strg_Lobby2,
AsianBodyguard_YoungLobby4. The log has the hunt AI's moves right before the remark ("Unresolvable path for AsianBodyguardLobby1",
RRHUNT snap path 1, flank 1 path 1). No F12 snapshot of it, and the log has no guard positions, so the exact wall is not known.
The 042 ini had [Npc] Collide=1 and [Hunt] ChaseDirect=1.

**Two causes, both the mod's** (test_hunt_walls: 47 shows up at 4 spots of that floor and hides; every guard step is swept against the
solid scenery; doors excluded; about 100 s of game time):

| build | fighting / hunting steps through a wall | their jumps > 1.2 m in 0.1 s |
|---|---|---|
| original game (clean GOG level, no hunt AI, no collision) | 0 | 1 |
| 042's code | 13 | 66 |
| 042's code, [Npc] Collide=0 | 44 | 5 |
| fixed | 0 | 3 |

1. **hunt AI's straight runs** (rr_hunt_ai.py RRHuntGo "direct mode": pathfinder off, one run straight at the point). Made for the C4
   jungle, where most spots have no path. It was on in every level: after a flank or a snap point, and after any path error (random
   search points land behind walls), guards ran straight at the spot. The engine has no NPC world collision: 44 steps.
2. **npc_collide.rs** (on since 039) stops most of those, but the engine's path driver does not know a guard is held (its 25 cm box
   catches at corners and door frames the baked paths pass closer). His path point runs on; when it was > 150 cm ahead
   the module took the jump for a teleport and let him appear there - behind the wall. All but one of the 13 are such jumps (140-452 cm).
   The same gap made held guards twitch sideways by up to 2 m (RedDragonMemberRoofTop3).

**Fix**
- hunt.rs: `ChaseDirect=1` now means the C4_x levels only (scene int RR_HuntDirect = 2 elsewhere; the script already obeys it).
  2 = everywhere (the old behaviour), 0 = nowhere. The level comes from the scene name, or [Hunt] Level in a test.
- npc_collide.rs (all in game ms / cm per second):
  - a jump within 4 s of a hold (up to 10 m, up to 2.5 m of height) is a move, not a teleport: he goes on from where he is and catches up
    at 7.5 m/s or faster, only along a free line; also after the engine has ended his walk (it ends by its own clock, held or not).
  - stuck in front of something: he steps to one side until he is round it, the shorter side first (`way_round` looks 3.2 m each way).
    Before, he stepped aside and slid back in turn. After 1.5 s, or > 150 cm behind with no wall between, the thin box (12 cm wide,
    60-120 cm above the feet) is enough: he brushes past a corner or through a narrow gap. Never through a wall.
  - held 0.65 s on one spot with no wall to his goal: he may stand there (the chef at his counter trembled for 15 s without this).
  - a guard who stands closer to a wall than the wide box is tracked with the thin box (before: not tracked, free to walk through it).
- test_npc_collision's run leg now waits 3 s after the engine's end of the leg (the guard is still catching up then).

## 2. Q48: the gun floats on the water
**The queue entry is stale: this was fixed and merged on 12-23 02:48** (cb9fbe00, branch q48-water-gun; notes water-guns-q48.md) and is in
playtest 042 (built 12:03 that day). The owner's remark is from 041; in 042 they played C1_4 and C1_2 only. Cause: the water sheets blocked
sight (BlockSight 1), and a dropped item's physics collides with that. There is no C2_3 in the game; the C2 levels are C2_1 and C2_2.

**Survey of the built levels** (`tools/scratch/water_hold_survey.py`): no open harbour, sea, river or garden water holds an item any more.
Left were the **sewers**: C1_2 / C1_3 / C1_4 street sewer (Water_Sewer_001, 20 cm over its bed) and Lee Hong's basement sewer
(SewerWater_01-03, 50 cm over its bed). They now get the same fix. Not changed: C1_3's sewer copies #0 / #1 (no bed under #0: a gun
would be lost), barrels, fountains, the C3_1 pool (solid floors, not open water).

## Results
**Water (C1_4, rebuilt levels):** `test_water_guns_banks.py C1_4`: 8 checks, 0 failed (garden stream and the three sewer spots: guns end on the bed).
The same with the sheets' BlockSight put back (UNFIX): 7 of 8 fail, every gun hangs 5-50 cm above the bed, sewers included. C1_2 / C1_3 sewers got
the same data change but were not dropped on in game; C4_1's banks were not re-run on this build.

**Guards** (`python tools/tests/test_hunt_walls.py --track --dump=F.json`, one run per build; re-judge dumps with scratch/hunt_walls_judge.py):
fixed build PASS, 8 guards hunted, 0 steps through solids of any character. 042's code: 13 fighting steps, 2 others (re-judged from its dump).
Characters trembling on the spot (scratch/hunt_walls_stuck.py): original 18 s, 042's code 54 s, fixed 12 s.
`test_npc_collision.py --fixed` and `--fixed --tele`: PASS (walkers >= 23 cm off the poles, the runner reaches the end).
In that test the old plugin's runner covered his last 2 m in one 194 cm jump past WoodPole_04; now he runs it.

Not measured: other levels than C1_4 with guards hunting; frame rates other than the test's (the times are in game ms, so it should hold).
The owner's exact spot was only rebuilt from the log. A person following the old `ChaseDirect=1` ini gets the new meaning (C4 only).

**Regressions on the final plugin:** test_signatures waited for a slot and was not finished (only its c47menu checks before that are ok). test_hunt_ai, test_jungle_root_guard, test_jungle_radio (its ini now names the level, else straight runs would be
off there): PASS. `mutate.py hunt_walls --no-baseline`: red with the fix off. test_jungle_chase was stopped after 2 of 8 directions for lack of game slots (in
both, the two guards came within 0-1.7 m of 47, with 1 and 5 no-path legs): run it in full. **Next:** test_jungle_chase, test_water_guns_banks C4_1, test_weapons_sink,
test_water_walls, a sewer drop in C1_2 / C1_3; look at hunting guards in a build with eyes on the way they step round corners.
