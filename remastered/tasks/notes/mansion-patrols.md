# C1_4: Lee Hong's guards walk rounds (branch mansion-patrols, 2026-12-25)

Owner: the guards that stand and stare "need to go on a patrol back and forth", so that 47 can sneak to Lee Hong in his own suit.
Switch `mansion_patrols` (yes). Code: tools/rr_mansion_patrols.py (patches C1_4_TriadLeaderGuard.sdl after rr_enforcers, and C1_4_LeeHong.sdl).
Pictures: mansion-patrols/1-before.jpg (stock), 2-after.jpg (40 s into the round; entrance man simulated),
3-ways-out.jpg (the two ways out after his death), 4-beside-door.jpg (47 waits, Lee Hong walks in).

## What it does
- One clock for all: game time modulo 80 s. 12 men go from their post to a second spot, look away there, and come back.
- 0-10 s they leave, about 13-50 s the ground floor is open, 13-62 s the top floor. HallwayPtrl keeps his stock round.
- The state holds no "step 3 of the walk": the clock says where he belongs, so a load or an alert in the middle needs no repair.
- After a failed or blocked walk that was not enough: Lee Hong and the men believed they had arrived (iRRAt) and stood where they
  were for up to 50 s. Now each measures how far he is from his spot; over 80 cm he walks there, no way: another try (Lee Hong 2 s, guards
  5 s). In the recording they stand within 1 cm of it. Lee Hong asks for his standing pose every 22 s, not once.
  tests/test_mansion_recover.py, no game: runs the scripts' own text on a made-up floor; the version before (d8a3f2e9) fails it.
  Not a case: a sedative (nobody wakes, rr_sleep.py) and Lee Hong's fight (stock: once he saw 47 he never goes back to his round).
- No object reference in a scene int here, so the renumbering after a load (names l...ref..., saves.rs) does not concern us.
- 80 s, not 72: Lee Hong's stock walk is 31.2 s with the plugins (35.4 without). He now follows the same 80 s clock, see below.
- Guard movements are started without waiting for them. Waiting made men set off up to 9 s late; now 1.6 s at most.

## The dock guard: four stops, no pathfinder (the dock has 2 cells)
| From | Where | Looks | Stands |
|---|---|---|---|
| 69 s | centre (-1070, 11600) | under the mansion (+x), looks round | 9 s |
| 1 s | near end (-1122, 10988) | sea, south-west, speaks into his radio | 24 s |
| 30 s | centre | under the mansion, looks round | 9 s |
| 44 s | (-1160, 11900) | sea, west, speaks into his radio | 22 s |

- The radio keeps his head still: "Stand_Relaxed" alone turns it up to 65 degrees to the side, and a man sees where his head points.
- The two door men, turned to the side, stand right above the first rocks and saw 47 there, 7 m below (in the game, both). The
  engine measures 70 degrees to either side flat, and up and down atan(sin(pitch)) against half of 90: never more than 45, so no
  limit at all. Now they have SetSight(140, 60): the forecourt and the bridge as before, nothing on the rocks (owner: only the man
  on the dock is to be read). A fight gives them 140 / 90 back (OnAttackTarget).

- Each stop ends with a 60 cm step in the direction he then looks in: a walk to a bare position leaves a man facing the way he
  walked (measured live on the other men). No facing stored in the level is used.
- **He attacked 47 in the lobby from under the floor** (played 2026-12-26): not through the floor, but out of the lift. Its shaft is open to the dock, and the
  engine's "nothing between them" lags: from the lift it still counted when 47 stood in the lobby and the guard turned to the mansion (seconds 39 to 49).
  47 from the street on the same three spots: never. Cure: more than 2 m above his feet = no attack (his script), no meter (suspicion.rs).
  tests/test_dock_guard_sight.py: lobby, lift, dock, down; with --old-sight the lift part fails. HallwayPtrl may see 47 there: his stock walk
  is not on the clock, and passing z 11640 to 11860 he has a clear line, 15 m, same floor (played once by the lead, after 7.9 s). Seen besides: Zun walks up to 47 in the lobby
  about second 42 to 48 and fills the meter; he does not attack.
  To look at after the playtest: the same rule means he does not shoot back when 47 fires at him from the bridge or a balcony.
- Alert: every state of Guard.sdl / Armed.sdl he can walk in switches the pathfinder on first (rr_hunt_ai.py, rr_disarm.py), a found body
  and a call for help included; a fight does it in his own script too (OnAttackTarget). Read in the scripts, not played.
- With hunt_ai or script_size_limit off those states do not do it, and a found body has no hook in his script: he then keeps his stock
  post (build_mod passes dock=False). The 12 others never switch the pathfinder off and walk in every build.
- Led off the dock by an alert (over 6.6 m from his post) he first runs back to his post by the pathfinder.
- C1_4StandTense: he runs straight to his stock post. Only C1_4_AlarmGuard sends it, when he has run to lock the house.

## Beside the office door: garrote and hide Lee Hong (owner, 2026-12-25)
**Measured in the game, 2026-12-26:** (1) at the sun room window he took the facing of the marker PosHQ_Hong3 (110, into the room): no way for 47
past the living room until second 27, no way out while he lives. Cured: his last step to each window is a walk to a bare position. (2) He does not cut across the
office as simulated below: he passes the corner at 1.5 m in second 33 to 35 and sees it for 0.2 to 0.6 s. So the way that counts is BEHIND him: 47 waits on the
upper stairs, goes when Lee Hong is THROUGH the office door (second 33), strikes from second 48, out from second 14 of the next round for 38 s.
Not earlier: a clear line through the doorway counts for some seconds after it has closed (the engine's lag); a 47 who set off at 28 was attacked.
**Played in full, 2026-12-26** (test_mansion_patrols.py, the first moments): in, wire, body hidden, out to the lift, nobody alarmed, StatusHong = 1.
Once with the suspicion meter off, and as the owner plays (`--sus=1 --peek`: meter on, 47 watches from the top of the stairs). In seconds of the round:
top of the stairs 18, Lee Hong at the door 32, beside the door 47, wire 51 to 58, body in the east half 64, off again 14 to 22, at the lift 45 to 50.
- It is tight: at 64.5 the man at the stairs looks through the office door again. The same walk 3 s later (`--late`): Lee Hong dies, but 47 is seen
  with the body in his hands. So straight after him, no waiting at the door.
- From the landing he cannot see Lee Hong, from the top (400, 11440) he can. With the meter on nobody noticed him there in 22 s, standing or sneaking;
  with the meter off the man at the stairs or Lee Hong attacks after 7 to 8 s, although the first looks the other way.
- Beside the body he sees no guard: he has to count. Any time from 30 to about 65 s after letting go of the body fits.
- Not part of the proof: the lift (he is put before its upper door; the ride with real keys was played on its own), the way from the lift to the car.
- The wire: 92 cm behind him it works, at 106 it misses. Fire held 0.6 s, then LET GO; held on, nothing happens. Clip 5.8 s.
- walklib's held() reads a field that names the item in some rooms only; its grab() presses B twice and lets go again; its _drag_walk loses the body here.
  mansion_walk.py has its own three.

Lee Hong's new day (LEE in rr_mansion_patrols.py), seconds of the 80 s clock:
| From | Lee Hong | Looks |
|---|---|---|
| 79 | sun room window | out |
| 26.5 | walks to the office, in the door at 34 | ahead |
| 37 | office west window (-480, 12580) | west, back to the door |
| 57 | leaves; out of the office at 61, back in the sun room at 79 | ahead |

The older plan, worked out only: 47 is in the corner BEFORE Lee Hong. Sneaking at 133 cm/s all the way (measured by footstep-turn; a sneak makes no guard turn). Seven rounds, the tightest in brackets:
| Step | When | To choose from |
|---|---|---|
| Upper stairs to the spot right of the door (-100, 12580), 13.5 s | 12.6-17.4 | 3.4-4.8 s (3.4 only in the first round) |
| Waits. Lee Hong passes at 206 cm and never sees the spot until he turns at 57 | 27-31 to 35 | there 2.9 s before him at the latest moment |
| Up behind him, 2.2 s; garrote 6.4 s | 34.8-53.0 | 18 s |
| Takes hold (1.5 s, a guess), drags to the east wall (84 cm/s), 5.0 s together | body away by 67 at the latest | |
| Out to the upper stairs, 14.2 s | at once after an early strike | 3.2-3.8 s |
| or waits beside the body for the next round | 14-52 | 31-38 s |

- Right = as 47 walks in. The left side (-280, 12360) is unseen too, but Lee Hong passes at 70-100 cm: only a sneaking 47 is safe there.
- The garrote: the nearest man is 6.4 m away. A guard within 4 m who does not see 47 is alarmed by the sound (Guard.sdl, STRANGULATED).
  That is why Lee Hong stops at the west window: from his stock spot the living-room guard is 3.5 m away.
- The body: the east half of the office (x over -240, z over 12540) is never seen by any man. Left at the window it is seen at about 64-67 and 73-15.
- Sneak is a toggle: it stays on when the key is let go. The engine's 2 m rule does not count for a sneaking 47.
- His death, wherever he dies: OnDead completes EliminateLeeHong and sets StatusHong. The safe scripts do not mention him, his safes are not
  in this house, C1_4Panic and GoLookForTriadLeader are commented out: nobody misses him.
- The stock game locks the front double door 20-30 s after his death. With house_stays_open it does not (next section): front door or dock lift.
- Calculator: tools/re/mansion_garrote.py REC.json (--spots: every place in the office).

### The house stays open (switch house_stays_open, tools/rr_house_open.py)
- Two scripts lock the front double door and none opens it: C1_4_PatrolGuardLeader after his death (taken out), C1_4_AlarmGuard when a guard
  who found a body reaches the house (stays while Lee Hong lives; after his death he no longer locks).
- A door keeps a list of protectors and stays shut while one of them exists, a dead one too. Now the invisible guard leader is the only one: the
  alarm guard sends him RRHouseLock, he locks, and unlocks when Lee Hong dies. Scene int RR_HouseLock: 0 never, 1 locked, 2 opened by the death.
- Saves: a load does not bring a door's protectors back. The leader's idle loop (every 10 s) locks again if it was locked, and never after his
  death. A save from before this change holds no RR_HouseLock: the door is open.
- The alarm itself (attacks, C1_4StandTense, GoLookForTriadLeader) is as before. No other script of the level locks a door on his death.
- Clash: basement-shift also edits C1_4_AlarmGuard.sdl (off by default), another place in it. lei-gate and garden-route touch neither script.
- Test: tools/tests/test_house_open.py (static part passes; game part not run yet).

### 47's own car, a second way out (switch own_car_exit, tools/rr_own_car.py, picture 3-ways-out.jpg)
- C1_1 to C1_3 have 47's car 3 m from his start, C1_4 has none. C1_2's copy (the same car as C1_3's) is taken from the player's own install
  at build time. It stands on the road at the south kerb, front to the west, its nearest side 1.6 m from 47. At the start he looks at it.
- C1_3's exit: a box round the car. No key, no cut scene, no script. Here the box is a copy of the boat's and tells 47's script, which asks
  for the same four objectives. All done = success, without the boat scene. Something open = the laptop's status page, and he plays on.
- Not as in C1_3: the car counts only after 47 has been 8 m away (box RR_OwnCarNear, scene int RR_CarLeft), or one step forward at the
  start would open the laptop. In C1_3 only the 1.1 m gap prevents that.
- Clear of trees, kerb, fence, truck and Smith's way (51 m off). No cut scene has an object there. street_civilians (off): man 1 passes
  36 cm from the car's side; move his points 010 / 011 if that switch comes on.
- The people's path grid still counts the car's place as free ground, as in C1_3: a guard who chases 47 there may run against it.
- Test: tools/tests/test_own_car.py (static part passes; game part not run yet).

The way there in the suit, from the 12 minute recording (door men and dock guard included), 3 s to spare, sneaking:
- Stairs to front door 22 s, out of the door in second 30 to 46 of the round. Then he waits right outside it, between the two door men
  (2.8 m from each, both look to the sides), and goes on when they look away again, about 40 s later. Restaurant's back door: 105 to 185 s
  after the stairs. Then the restaurant, its front entrance and the street, about 130 m, no forbidden zone on the ground floor.
- Where he can be seen: the bridge and the forecourt (forbidden: they attack), whenever a door man looks south, about second 50 to 12.
- The man inside the restaurant's back door sees him come in. By the scripts he only says that nobody may go there.
- The garden gate is nearer (31 m, not 47), but the left door man looks at that side all round: never unseen, neither sneaking nor running.
- lei-gate's yard cannot be reached from the forecourt.
- Not in the numbers: guards who are alarmed because the body was found, and the restaurant's men.

Merging: git finds no conflict with lei-gate 51e1c039, basement-shift or garden-route, and none of them puts anything within 15 m of the car.
lei-gate's fault with the light maps of its ten room boxes is fixed in 341c86b4.

### Fallback, with Lee Hong's stock loop (tools/re/mansion_options.py; its picture is in git at a7ef4bef)
A: nothing changed, 47 waits by the sun-room vases: 6 of 7 rounds, 3.0 s at the tightest. B: Lee Hong stops 15 s at the sun-room window: 32 of 35
rounds. C: he stops 6 s at his stock office spot: every round, but the living-room guard would hear the garrote.

## Measured in the game (12 minutes, 13 men, before the last two changes)
Every man walked every counted round; nobody set off more than 1.6 s late. The lift ride with real keys works: button on the
dock, about 8 s up, door. The front door opens by hand too.

## Worked out from that recording (entrance man and dock guard simulated)
Older table, with Lee Hong's stock loop: sight as the engine does it, 47 sneaks at 160 cm/s (too fast, 133 is right) and RUNS across the
living room (400 counted). Running is heard once footstep_turn is on; the plan above only sneaks.
| Way | Stock | Now: when he can set off, with 0.6 s to spare |
|---|---|---|
| Lift door to office | never | twice a round: from 11 s for 19 s, from 36 s for 12 s |
| Front garden to office | never | once a round: from 13 s for 23 s |
| Office back out | never | every round once for 14 s; the second moves with Lee Hong's walk (16 to 42 s) |

## The rocks (garden-route 44553d0c), tools/re/mansion_dock.py, no game
| Way | Watches the guard, waits behind legs | Never looks |
|---|---|---|
| Right side to the lift | 10 of 10 (48-73 s) | 0 of 10 |
| Drain to the near end | 10 of 10 (21-79 s) | 1 of 10 |

- With 0.6 s and with 1.0 s to spare the same 10 of 10: the 14 s look can stay. Sneak 133 cm/s, 2 s a jump (an estimate).
- garden-route has since put forbidden boxes over the whole dock, the pier and the rocks (RR_NoGo..., rr_garden_route.py) and lands the drain route at about (-1045, 12050).

## Found on the way
- tools/levelmap.py draws every man of this level looking the opposite way (180 degrees; it reads the object's z row, the engine's row
  points backwards). PLAN.md's picture 2-lee-hong-sightlines.jpg is wrong because of it. Other levels not checked.

## The film (tools/re/guard_film.py, no game)
python tools/re/guard_film.py REC.json OUT.mp4 --from 160: the round at 160 s, then the one at 240 s with 47's planned way (off at 11 s, office at
43 s). The video is not in git. Another level: a new entry in SCENES. The rocks come from branch garden-route (sibling worktree).
Red there = he sees a point of the way from the lift (or of the climb to the dock); the front way is not counted.
The garrote: python tools/re/mansion_garrote.py REC.json --out NEW.json, then python tools/re/garrote_film.py NEW.json OUT.mp4 (60 s, not in git).

## NOT proven
- (Before 2026-12-26.) The script as committed has not been compiled by the game. ab4acb96 would not have compiled (negative numbers as arguments of a script
  function, an if without braces in an event handler); gsc_check.py now finds both and has nothing against the present text.
- test_enforcer.py with its new timing (47 is hidden until second 67 of the clock, when the lobby guard is home again).
- Lee Hong's new script: compiled by the game, his walk, his facing at the windows, his standing pose, his clock after a load.
- Lee Hong and a guard going back to their spots after a failed walk: only on the made-up floor, not with the engine's pathfinder.
- Save and load, alerts, a found body and Lee Hong's death with men on their rounds. The dock guard's walk and turns. Nothing in a real build.
- 47's car: how it looks in the street, whether 47 gets close enough to it to touch the box, the status page, the mission's end there.
- Whether an upper body still in a guard movement looks right while he starts to walk.

## Game tests to run, in this order
1. python tools/build_mod.py in this worktree, then python tools/re/compile_check.py C1_HongKong/C1_4.zip --errors
2. python tools/tests/test_mansion_patrols.py            (10 minutes with all 12 men and the dock guard, then 47 twice: in by the lift, beside the door,
   garrote, drag, out by the lift; at the first and at the last moment)
3. the same with --entrance front, and with --stock      (--stock must FAIL)
4. test_house_open.py                                   (front door before / after his death, 60 s later, after loads, after an alarm)
   test_own_car.py                                      (nothing at the start, laptop page with jobs open, after a load, success; look at own_car_start.png)
5. test_mansion_patrols_saves.py                         (three saves in the middle of the round; the dock guard and Lee Hong are judged too)
6. a probe: teleport Lee Hong, then a lobby guard, some metres off his spot while he stands: is he back within half a minute?
7. from tools/: python tests/run_all.py test_mansion_recover test_enforcer test_script_refs test_patch_anchors test_leehong_voice test_dinner_paths test_saves_c1_4 test_saves_waiters test_features_help
