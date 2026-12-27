# C1_4: the change of guard at Agent Smith's door (branch basement-shift, 2026-12-25)

Owner: every minute a guard relieves the door guard with a code phrase; the door guard steps away from the door; the new man still looks
down the hallway; a coin at the right time turns both, and 47 sneaks in to Smith in his suit.
Switch `basement_shift` (yes; needs guard_escort and script_size_limit, and the coin of branch coin-shop to fool them).
`basement_door_attack` (no): who of the two SEES 47 at that door in the wrong clothes attacks at once instead of warning him.
Code: tools/rr_basement_shift.py. Numbers: tools/re/basement_shift.py (sight in basement_sight.py, the coin's flight in coin_throw.py),
picture basement-shift/3-plan-real-flight.jpg (2 = the version before the coin's real flight). Way in: tools/re/basement_way.py.
**Played by the test since branch basement-fix (2026-12-25), 47 put near the cell:** see "Measured". The rest is calculated from the level's meshes.

## The scene
- Men: RedDragonMemberBsmtCorr03 (door) and RedDragonMemberBsmtPrisonBlockPtrl. They swap for ever. The round no longer goes to its far west
  point (601, 2062). The lines are the game's own unused ones, GuardShift 1A and 2B; said only with 47 within 25 m and below ground.
- Every 60 s: the new man goes from (1680, 2829) to (1650, 2700), the door guard 3.2 m from the door to (1700, 2575). They talk from 3.9 to 12.9 s.
- A coin during the talk: both turn and walk 1.5 m, until 15 s after it landed; once per change. Heard down the hallway (x below 1700): both look
  along the hallway, not at the exact spot. Heard nearer the door: they turn to it, and see 47.
- A coin at another time: the man on the door stays while his mate is alive. Without a mate he goes and looks, as any guard.
- A mate dead, asleep, fighting or warning 47: no change, the door guard stays at the door. Smith on the run: no change.
- Only being SEEN counts. The warning box at the door is asked only for the man standing there, and only once he sees 47 (since the review; before it
  went off behind his back). No door sends OpenDoor2 (rr_door_guard.py).

## Numbers
| what | value | kind |
|---|---|---|
| both backs to the door | from 2.7 s at the latest to 15 s after the landing | measured |
| niche mouth to door, in, shut | about 8 s | measured; the 2.8 s to the door are worked out (1.33 m/s), he is put there |
| to spare when he sets off 3 s after the landing | 3.4 to 3.5 s | measured, the coin landing 2.7, 6.8, 8.8 and 11.3 s into the talk; the first also with sound |
| throws that work from (2130, 2270) | aim 285 to 300, key held 0.35 to 0.55 s | calculated with coin.rs' rules, 5 degrees of sight to spare |
| other spots in the mouth | 12 to 18 degrees x 0.20 to 0.25 s | same |
| without a coin | no start time in the minute works | in steps of 0.5 s |

Aim: 0 = north (+z), 270 = west. Too short: 47 or his way stays in view. Aims 303 to 309 pass within 35 cm of a man (whether a man
stops the coin is not known: counted as failing).
Where 47 waits: the niche's south-west corner, about (2140, 2175); no man looks in there all minute. In the mouth he is unseen during the walk
up and the talk, but the new man looks into it from 13.7 to 16.6 s, on his way to the door.

## Measured (basement-fix, 2026-12-25)
Why the coin turned only one man before:
- The new door guard turned to his mate by a wrong direction and swung past the niche. Now the engine's own angle to a point is used.
- A `while` loop in a script waits for the next script step (0.1 s) at every pass: the square root alone kept both men still for 1.4 s. No loop now.
- A state that runs to its end is begun again only after a second or so: both states are real loops now.
- The turning movements take 3 s; to a noise they turn with the engine's facing, about 0.8 s.
- Looking right at the coin left the second man 114 degrees off 47, and he saw him. Hence "along the hallway".
The test's own faults: the coin flies where the CAMERA looks, which lags 40 degrees behind 47 after he is put somewhere; and turning by the mouse
pushed 47 back into the swing of the cell's door, which then stayed ajar. Smith kneels right behind the door: go past him to the left.
A dead man's script goes on when the engine's own kill call is used: he used to start a change. Now he starts nothing.
- The end of his walk swung the door guard 45 degrees round to the niche for a second: he saw whoever stood in its mouth. His facing is held
  on his mate for the last 1.5 m now (test case `mouth`).
- The two scripts run between each other's lines: the relieved man read "swap" and took the door straight back. The phase is asked again now.
Where the throw may go (32 throws in the game, three spots in the mouth, aim 281 to 301, key held 0.15 to 0.6 s): all land down the hallway.
With and without Sound.dll the coin case ran the same up to a tenth of a second (compared once).

All cases of the test passed on 2026-12-26 with basement_shift = yes, basement_way = no: watch mouth coin (also with sound) nocoin early dead
smith save run. Smith's run: out of the front door 26 s after 47 is in the corner, 47 unseen; the men then go on at the empty cell.
Not proven: the whole walk by keys into the cell, the way down to the niche, the way out.

## On foot, first results (2026-12-26, night)
- Measured, twice: from the throwing spot W held, mouse steering: before the cell's door 2.4 to 2.7 s after setting off, unseen. Seen again
  about 16 s after the landing (one try). Getting in was not reached: the test pressed the use key too far from the door.
- "Open door" comes up only right before a door: there at about 30 cm, not at 70 (pictures). `wayin` never opened the stairs' door for that
  reason; it is not locked. Since then he got through it and caught on the end of the wall behind (route too close to walls, changed, not run).
- The cell's door lies 50 cm deep in the wall, 1 m wide: come at it square, and leave it straight before turning.
- Second coin on the way out: calculated only. With the door open 47 is out of both men's sight beside the doorway, e.g. (1940, 2120), and
  some throws from there land where both turn away.
- The door jams on 47 within about 1 m of it (5 spots seen in passing, 3 further in were fine); not counted.

## By keys, with both switches on (2026-12-26, morning; the games run frame by frame, so a repeat is nearly the same run)
- **47 must have the sneak the player has.** TEST installs lack Contracts' clips (the installer adds them), and there he sneaks at about 75 cm/s; the
  test now uses test_walk_feet.ported_level() and c47turn.ini: 137 cm/s. **Without Contracts he is too slow for the stairs -> corner stretch and is seen**
  (one traced run). For a public version: longer rounds or a faster stock sneak.
- wayin: through the stairs' door behind the hall guard, stairs -> corner in 21.4 s, unseen; the hall guard did not speak to him. waylate: the same, 5 s
  later in the hall and 3 s later on the stairs. waystay: seen, as it should be.
- The hall guard's first round after a level start goes by his own clock (OWN, 75 s), not by the answer; from the third answer on it fits.
- coin: at the cell's door 3.3 s after setting off, inside after 4.2 s, shut after 7.1 s, 4.9 s to spare; nobody saw him. Five other throws (0.5 to 3 s
  into the talk, aim 284 to 298, key 0.3 to 0.6 s, landings up to 3.4 m apart): the same, 4.7 to 4.9 s to spare. The door shut at the first try each time.
- The cell's door is no trap: in from outside, shut, open from inside, 5 of 5 (47 right before it; from 70 cm the key does nothing). It opens away from
  whoever opens it. After Smith's run it stands open and the test could not shut it from inside.
- wayout, after Smith's real escape: cell -> stairs 25.4 s, then up through the stairs' door into the hall in 9.7 s while its guard was away; unseen.
- All 13 cases passed in one run (12-26, 09:10).
- Seen from the stairs, the niche is on the left, before Smith's door on the same side; the dark corner is at its back right; from its mouth the coin
  goes left. (Pictures; an older report had the first two wrong.)

## Without basement_way (calculated, no game)
- hall -> stairs (8 s): only the hall guard's warning box is in the way, at every second of the minute. A coin opens it: from the east wall,
  (3460, 2230) or (3460, 2330), 6 of 10 throws in all directions send him 0.5 to 7 m off, his back to the door. He is in 47's way for 1 s only,
  and he stays at the noise about 10 s (rr_coin.py). In the stock hall 47 may stand and throw there in his suit.
- stairs -> niche: the guard at the foot, BsmtStairs2, sees 9 s of the way at every second of the minute. The change of guard makes no
  difference to him. No coin helps: the ones that get past him land 2 to 3 m beside him, on 47's way; all others bring him towards 47.
  With him gone it would work in 52 of 60 s, so he is the only thing that basement_way = no leaves shut.
- Clothes that pass (read in the scripts, not played): any Red Dragon or bodyguard clothes, for the hall guard, the stairs guard and the patrols. The
  man at Smith's door still says "no entrance" to every suit of clothes, so the coin is needed there all the same.
- basement_way = yes with a route clear of the walls: hall 40.6 to 53.8 s after the answer, stairs up to 6.3 s, cell -> stairs up to 10.6 s,
  stairs -> hall 38.1 to 51.6 s.

## The whole way (switch `basement_way`, yes; needs basement_shift) - all calculated, tools/re/basement_route.py
Picture: basement-shift/4-whole-way.jpg. Every man on the way is played over the whole minute, 5 degrees of sight to spare.
- **Two guards stand in the way, not one.** BsmtStairs2 (2962, 2644) in the only passage below, and HallRBsmtStrs2 (3298, 2597) upstairs, 2.1 to
  2.2 m from the stairs' only door, (3510, 2505), which lies in his warning box. The box acts only when he SEES 47 step in, but within 2 m
  a guard sees all round. (An earlier report of mine said that box could be walked round: wrong.)
- Each gets one small round a minute, counted from the end of the answer (scene float RR_ShDone): the stairs guard 4 s later, 9.8 m into the
  guards' quarter, looks round 12 s, back; the hall guard 42 s later, 4.2 m, 12 s, back. Without a change they go by themselves after 75 s.
- The code phrase is heard only below ground now (47 lower than -50 cm) and up to 25 m, so 47 on the stairs hears it.

| stretch | 47 can set off, s after the answer | long |
|---|---|---|
| hall (3450, 2230) -> stairs (3620, 2220) | 40.3 to 54.1 | 7 s |
| stairs -> corner (2140, 2175) | up to 8.6 | 21 s |
| after Smith: cell -> stairs | up to 12.3 | 25 s |
| stairs -> hall | 38.3 to 52.3 | 7 s |

- Before the rounds no moment of the minute worked for any of the four. Small rounds 3 s early or late, or 47 at 1.10 or 1.50 m/s: a way in all
  four still, but with the rounds 3 s early stairs -> corner shuts 5.6 s after the answer, and 3 s late cell -> stairs opens only 1.6 s after it.
- Stairs and corner: nobody looks there all minute. Patrol BsmtPtrl1 sees none of it from anywhere on his round (both ways). The other
  patrols are on other floors or further west.
- No coin needed on the way; none looked for.

## Smith (read in C1_4_CIAAgent.sdl and rr_trespass.py)
- Freed, he runs at once and never waits: stairs, hall, front door, down the street. He cannot be hurt. No sewer or other way out is his.
- Every guard within 20 m with a clear line to him stops and shoots for up to 8 s; the last one to shoot stands until he is out of the front door
  (up to 60 s). So there is no quiet way WITH him. 47 stays in the cell, door shut.
- Then both men went on guarding an empty cell, and 47 could not leave. The smallest change: once he has fled nobody stands at that door; the
  man on duty waits by the cells at (1540, 3060). The change with its phrase goes on, as 47's cue. The first one waits for Smith to be out.
- "Fled" is scene int RR_ShFreed, set by Smith's own script when he is freed, so it works with smith_escape off too.
- While Smith opens the door 47 is out of sight in the cell's west end, about (1680, 2140).
- Not known: whether the shots at Smith send other guards looking for 47, or raise the alarm.

## The recess before Smith's door (12-26, round 2's build)
- Case `coin` went red there with "stuck" at (1901, 2322) / (1884, 2275). Traced: nobody and nothing stands there, the door is shut and not locked.
  The test turned in too early (205 degrees, not 180) and pushed 47 against the recess's corner (x 1900, z 2300). He does not slide off it: he stands
  until he steps aside. At that slant the use key (pressed about 45 cm away) did not open the door.
- Letting go of W takes 47's measured place back by up to 50 cm: judge where he stands only after 0.3 s.
- Now he stops before the door, looks at it, goes in straight: at the door 4.8 s, shut 8.7 s, 3.3 s to spare (3 wanted).

## A load
The men's refs and guard points are never written back (names l...Ref...), each man sets his own in his constructor. A mate without a sign ends a
change only after 1.5 s more; until then the other one waits. Read from saves.rs, not run: case `save` of the test.
Compiler rules with proof: branch c2-2-suit, tasks/notes/c2-2-suit/STATE.md; what is not there: basement-shift/script-rules.md.

## Other branches
- lei-gate: no script, object or path cell in common. Its yard leads to the kitchen's back doors; the kitchen stairs end at the two laundry men,
  whom this does not change: that way down stays watched. How 47 gets from the kitchen to the hall in his suit was not looked at. build_mod.py, features.ini, c47rr_labels.py: a trial merge of
  its working files gave no conflict. Same for coin-shop. Order: coin-shop into this, then this and lei-gate in either order.

## Game steps, in order (when the games are free; low priority, one after another)
Needs coin-shop's plugin and rr_coin.py in this worktree first (merge or copy: the lead's call).
1. `python tools/build_mod.py` here. Then the script compile check (tools/re/compile_check.py) for C1_4.
2. `python tools/tests/test_basement_shift.py run` early: the real escape has never been seen with this (who shoots, who comes). Then `watch` - do they swap at all, do the turns look right.
3. `... coin` - prints the door times: replace OPEN and SHUT (and TURN) in tools/re/basement_shift.py and rerun it. Under 3 s to spare: raise LOOK (and the 30 s that end a stuck change).
4. `... nocoin early dead smith`, then `... wayin waystay wayout`, then `... save`.
5. `run_all.py signatures features_help patch_anchors script_refs smith_escape coin one_investigator lure saves_c1_4`
6. `coin` with basement_shift = no, and `wayin` with basement_way = no, must fail (the test's MUTATE).
7. Only if all pass: `python tools/re/clip_basement_shift.py` -> tools/test-results/clips/basement_shift.mp4
