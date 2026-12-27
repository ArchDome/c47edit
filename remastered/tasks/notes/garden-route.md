# C1_4: over the rocks to Lee Hong's dock (branch garden-route, 2026-12-25)

Owner: rocks "underneath the mansion just all over, so if you approach from the right side you can also make your way over"; no thin
posts, "just work with what's already there"; the left cliff stays open.
Switch `garden_route` (yes), needs `water_walls`. Code: tools/rr_garden_route.py, tools/rr_water_walls.py,
plugins/c47menu/src/drown.rs. Test: tools/tests/test_garden_route.py. Picture: garden-route/5-rocks-as-built.jpg.

## What is there now
- Rocks 1-5 from the drain's beach to the dock. Rocks 6-24 from the right-hand sand (x 115..605, z 9380..10135).
- Every jump is 80-95 cm. Uneven outlines, tops 38-61 cm out of the water, 15 small stones on sides nobody jumps from.
- NoWalk_02 is out again (the way down on the right); NoWalk_01 and 21 (far right) are back as in the stock game.

## Where the level's numbers changed the plan
- The house has 24 legs, not 22: a pair at (+-200, 12000) was missing. Rock 15 now goes round one, rock 24 is new round the other and
  joins 13 and 17.
- The lift by the dock is an invisible solid box (x -1200..-1000, z 12100..12300): 47 cannot land there. He gets up just before it, about
  (-1045, 12050).
- The room box on the right cliff starts at z 8105 now, not 8000: it lay over the top of the sewer stairs (SewerStairs_01#2).
- The basement lift's shaft (x -570..-350, z 12490..12710) has a room of its own from z 12465: no rock goes in there.
- Rocks 21 and 22 moved right, so that there is ground on the far side of their legs.

## Where 47 may not be (the level's own zone at the dock covered only the deck, z 11102..12102)
- How the level does it: boxes (NoGo...) that watch only 47 and report to the guards' invisible leader. He sets the scene int
  HitmanNotAllowedHere and clears it when no box of NoGoList holds 47 any more. The flag is one yes / no for the whole level.
- Now 7 more boxes (rr_garden_route.py NOGO, y -700..-270): the whole deck, the pier, rocks 1-24 and the water under the house. The
  level's own 20 are untouched. Free as before: both strips of sand, the lower slope, the lift's cabin, basement lift, basement.
  NOT free (stock box NoGoTraidHQ1, x -903..3097, y 33.., z 6820..13620): the whole yard behind the restaurant, the bridge, the forecourt.
- Who acts on it: every guard who sees 47 in his own suit or other wrong clothes. Lee Hong's and the tower men attack at once; the
  level's other guards warn first. Red Dragon's or bodyguard's clothes pass, on the rocks as on the deck: the same check.
- Other people never trigger a box: each one watches 47 only.
- Who can see the rocks (line of sight, 30 m): only the dock guard. The second tower man could, but he looks the other way.
- Inside a zone the suspicion meter also counts 47's footsteps and landings (noise.rs), so a guard on the dock may hear him.
- Without mansion_patrols the dock guard stands and stares at rocks 1-24 all the time: the two switches belong together.

## Hidden from the dock guard (share of the ground 47 can stand on; numbers)
Hidden = a leg or the shaft covers his middle and 22 cm to either side, whichever way the guard looks. His stops
(rr_mansion_patrols.py): centre (-1070, 11600) looking under the house, near end (-1122, 10988) and lift end (-1160, 11900) looking
out to sea. From both ends NO rock is in his view (70 degrees to either side); the last two columns count only when he turns round.
| Rock | centre | near end | lift end | best spot from the centre |
|---|---|---|---|---|
| 1 | 0 % | 0 % | 0 % | none |
| 2 | 11 % | 14 % | 10 % | (-750, 10896) |
| 3 | 18 % | 6 % | 16 % | (-680, 11310) |
| 4 | 0 % | 0 % | 0 % | none |
| 5 | 30 % | 21 % | 0 % | (-672, 11894) |
| 6 | 99 % | 0 % | 0 % | (421, 10341) |
| 7 | 100 % | 0 % | 38 % | (301, 10653) |
| 8 | 6 % | 77 % | 6 % | (462, 10970) (all three) |
| 9 | 59 % | 62 % | 10 % | (58, 10957) (all three) |
| 10 | 42 % | 30 % | 59 % | (-340, 10963) (all three) |
| 11 | 0 % | 0 % | 34 % | none |
| 12 | 15 % | 9 % | 43 % | (259, 11613) (all three) |
| 13 | 6 % | 8 % | 74 % | (-64, 11603) |
| 14 | 0 % | 0 % | 0 % | none |
| 15 | 17 % | 62 % | 43 % | (259, 12029) (all three) |
| 16 | 41 % | 28 % | 6 % | (255, 12437) (all three) |
| 17 | 91 % | 75 % | 3 % | (-142, 12442) (all three) |
| 18 | 0 % | 0 % | 0 % | none |
| 19 | 12 % | 10 % | 18 % | (-768, 12260) (all three) |
| 20 | 0 % | 42 % | 48 % | none |
| 21 | 12 % | 10 % | 76 % | (856, 11404) (all three) |
| 22 | 10 % | 55 % | 7 % | (972, 11819) |
| 23 | 34 % | 71 % | 66 % | (469, 12086) (all three) |
| 24 | 12 % | 24 % | 10 % | (-79, 12056) |

- From the centre there is no cover on rocks 4, 11, 14, 18, 20 (no leg on them). Rock 1 has none either, but lies outside his view.
- On his way between the stops he looks along the dock and has part of the rocks in view.
- The way up in front of the lift, about (-1045, 12050), is 1.9 m from the lift-end stop. The drain route now goes on over rock 19 to
  the same place, and the test climbs up between second 9 and 25 of his 80 s round, when he stands at the near end.

## The slope on the right: walkable, nothing needs building
It drops about 2 down for 1 across (60-65 degrees). The owner walked it on 2026-12-25 with playtest 042 (session log 01:46:17-27
down, 01:47:51-54 up again: (663, -149, 8973) - (417, -240, 9388) - foot), health the same before and after. The same walk shows that the
cliff's foot runs under the bridge: from the right one can also wade to the drain's beach.
The way starts left of NoWalk_01 (x 280..2369, z 8434..9120), at (230, 9060), and goes round its corner at (425, 9190). The earlier
start (330, 9060) lay inside that wall.
To check in game: NoWalk_01 ends at y 0 and 21 at y -290, so from the new way down he may get along the slope below them to the far
right. The cliff goes on to x 5109, the room boxes only to x 4400 (stock too): past that the world could vanish.

## Seen in game (before the new rocks)
| What | Evidence |
|---|---|
| The world stays drawn down the far right cliff | Stock: room ROOT from y -220..-440, empty picture. Now never ROOT, picture full down to y -640 (x 1363, 1800) |
| NoWalk_01 / 21 hold him | 6 s towards the sea from four spots |
| Falling in the water drowns him | Off rock 2 and over the basement's roof; in the basement corridor he lives |
| He stands on the beach, rocks 1 and 2 | First version of the ground |

## Drowning over the basement's roofs (drown.rs, dr_sea.rs)
The basement's solid roofs lie 3 m under the sea. Below y -800 in the outside room a fall drowns 47. The first version let him live
off the drain beach's east end (66-83 % of the falls, simulated) and off the cliff's foot (91-100 %):
- The storeroom has no room box of its own; from y -848 down the engine calls it his room although he is above its roof (-1000).
- The plain rule's 0.4 s window can start again in the middle of the fall.
Now the sea is decided while he is above -800, stays decided until he rises, and its fall is measured from there on its own. 7200
simulated falls (start, gravity, frame rate, moment) all drown; lifts, stairs and the basement do not (test_plugin_units, dr_sea).

The sea is forgotten with its 47 (another one, none, or the game clock starting again): a mission that begins in no room ("ROOT")
kept C1_4's answer before, and a 1 m drop below y -800 could drown him there (found in Antigravity's review; test_plugin_units).

## Old saves on a newly forbidden spot: one line in saves.rs (in, not yet seen in the game)
- A box tells the guards' leader only when 47 crosses its edge (engine: HitmanDlc 0xfe0c930); it starts as "outside".
- A load puts 47 on his spot first: the box reports, flag 1. About 0.9 s later scene_restore writes the saved values.
- A save holds only values that differ from the start of its session. Usual old save: flag 0 is not in it, nothing overwrites the 1
  (3 of 4 real C1_4 saves have no flag in them, the fourth has 1).
- But a session that began with a load inside a forbidden box starts with 1, so its saves on a free spot hold an explicit 0. On a spot
  that is forbidden now, that 0 overwrites the 1 and stays until he crosses an edge.
- Fix (scene_restore): a saved 0 of HitmanNotAllowedHere / HitmanInRestaurant is skipped while the fresh level has the flag at 1. A saved
  1 is still written.
- All 13 levels searched (every script and pack): only C1_4 has the two flags. Only its guards' leader (C1_4_PatrolGuardLeader.sdl) sets
  them, on the boxes' reports (NotAllowedHere also to 0 at the start; a load brings a fresh, empty store, so both start at 0). None of the mod's scripts or plugins sets them. So a 1 on the fresh level
  can only come from a box under 47.
- Not skipped always, because the leader can leave a 1 standing: a man who goes straight from one kind of box into the other keeps the
  first flag. The level's own boxes are at least 1 m apart, so it should not happen today.
- test_garden_route save checks both kinds.

## Jump, measured (today's jump, no air_speed)
- Standing, run held, forward pressed after the release: up 1.9 m, about 2 m far. The planned jumps are 160-190 cm from spot to spot.
- Any new key while Left Alt is held cancels the jump (jump.rs): Shift must go down before Alt, forward before Alt or after the release.
- Branch jump-air changes the distances (running 3-3.5 m): run the three routes again after that merge.

## Measured in the game (branch garden-fix, 2026-12-25)
- Pillars hide him: beside a leg the dock guard sees 47 12 times of 12, behind it 0 of 12 (test_garden_sneak pillars). The legs and the
  rocks stop sight (BlockSight 1), unlike the bushes and trunks of C4_1. On a rock he stands on top: the rock itself gives no cover.
- What a guard sees: 70 degrees to either side of where his HEAD points, not his body (HitmanDlc 0fdfcf00, bone "Head"). Off the
  screen his body's facing counts. "Stand_Relaxed" alone turns the head up to 65 degrees more. Our maps and counts that use the
  body's facing are too kind.
- So the dock guard speaks into his radio at the two ends of the dock (UB_Headset, a stock idle of the guards; his head stays with the
  sea after the first 4 seconds) and looks round only in the middle (rr_mansion_patrols.py, RRIdle).
- Nearer than 2 m he notices 47 from behind too, unless 47 sneaks.
- Up and down there is no limit in the stock game (0fdfd3ed compares atan(sin(pitch)), at most 45, with half of 90). So the two door
  men, 7 m above, saw 47 on rocks 2 and 7. They now have SetSight(140, 60), see mansion-patrols.md.
- His body is wider than the point he stands on: at a pillar's edge the dock guard saw his shoulder (rock 10). Middle of the pillar.
- Unseen over the rocks (test_garden_sneak, keys only, sound on, Suspicion=1): from the right 165 s, 61 of them standing still, meter at
  most 65 of 1000; from the drain 115 s from the first jump on, meter at most 307. Never over about 33 s on one rock. With the guard's
  older, 14 s look it was 328 s and 82 s on rock 10.
- Jumps: out of a run 25 of 25, out of a walk with Run pressed in the air 25 of 25, from a stand 71 of 71 (test_garden_route moving,
  hops). A jump with forward but WITHOUT Run flies 92 to 102 cm: every rock is too far, he drowns. Forward held on after the landing: he
  runs over the next edge. In the water he is dead at once (below y -800, about a metre down), no way to climb out.
- The TEST install has Suspicion=0 (the stock alarm at once), the playtests 043 / 044 have Suspicion=1. test_garden_sneak.py sets 1.
- Falls: 11 falls off the beach, the cliff's foot, a rock and over the basement's roof all drown him; in the basement he does not.
- Save and load on rock 2 and on the drain's beach: he stands where he was. Old saves on a newly forbidden spot: forbidden after the load.
- A leg stops a jump: with 56 cm from his line to the leg's middle his shoulder caught it and he fell. 75 cm is enough.
- Rocks 20 and 21 moved for that reason: between them stood the leg (800, 11400), no line had more than 63 cm.

## Game tests to run, in this order
1. python tools/tests/test_garden_route.py --shots seen drain right right4 wall cliff stairs water   (probe on this PC, its own level copy)
2. A walk along the slope below NoWalk_01 / 21 to the far right.
3. build_mod.py in this worktree, then from tools/: python tests/run_all.py test_garden_route test_water_walls test_weapons_sink
   test_water_guns test_water_guns_banks test_water_splash test_feature_load
4. test_garden_route.py --stock (must FAIL)
A clip for the owner, once `right` passes: from tools/, python re/clip_garden_route.py right -> test-results/clips/garden_route_right.mp4
and a sheet of 30 pictures (720p, 30 pictures a second, only the game's picture). The encoder is tested on made-up pictures
(--selftest: 100 s, 21 MB, limit 25); no clip of the game has been made yet.

## From the restaurant through the yard, in the suit (2026-12-26, test_garden_sneak front, Suspicion=1, nobody's eyes switched off)
- The door men stand aside from about second 8 to 52 of the 80 s round. At the yard's back edge (z 7400) they do not reach him (30 m).
- Slope: upright through the yard (14 s, 155 cm/s), sneaking down to the sand (27 s): nobody reacts, twice; meter at most 86 of 1000.
- Front door: yard, bridge, forecourt and a wait of about 50 s before the door, nobody reacts, three times; meter at most 214. The way on
  from the door to the stairs is NOT shown: the test's driver does not get through the double door (once it opened and he went in 30 s
  before the plan's time: the man in the entrance hall attacked). `front` therefore still says FAIL.
- Control: 2 to 4 m before the two door men, in full view, the meter needs 11 s to fill (about 90 a second), then they attack. With
  Suspicion=0 they attack within a second.
- My install has the stock sneak (70 cm/s); the playtests' Contracts sneak is 133, so the player has more time.
- Saves on a rock and on the beach, old saves on the dock: PASS again with the last round and the door men's new view.
