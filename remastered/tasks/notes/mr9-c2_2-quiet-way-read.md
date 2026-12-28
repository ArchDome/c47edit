# MR9: C2_2's quiet way, the test read against the script (2026-12-28, no game run)

Read at join-11e 109f13f11 (branch a3-mr8-axe). Read-only: nothing edited, built or committed.

- Test: `tools/tests/test_c22_quiet_way_game.py` (11 cases). Clip: `tools/re/clip_quiet_way.py` (uses the test's `Ship`).
- Script: `tools/rr_quiet_way.py` patches four level scripts of C2_2 (Enemy.sdl, BodyGuard.sdl, Boris.sdl, Std/Guard.sdl).
  It runs from `build_mod.py` line 1088, only with `script_size_limit` on, one flag per switch (`QUIET_WAY`). The level parts are
  `rr_stern_ladder.py` (stern_ladder) and `rr_quiet_crates.py` (boris_storage). The plugin parts are `sleeping_bomb.rs` + `sb_pure.rs`
  (the bomb asleep) and `bomb_save.rs` (the flags the test reads). The test's walk timings come from `re/quiet_way.py`.
- The scripts were read in the form the build leaves them: `tools/script_stack.py` from 109f13f11, run in memory, with
  `mod/features.ini` plus the five C2_2 switches and coin on. Its note list says "quiet way (ship_corridor_sight, ship_guard_shift,
  boris_storage, quiet_bomb)". Other patches stack on the same files (gate lines, lure, coin, hunt AI, challenge facts, disarm).
  None of them touches the quiet way's lines. The coin's Guard.sdl `case 21` and `RRLureFree` claim work together with
  `RRQwHeard`'s claim: the men at the talk claim the spot, so nobody else walks to it.
- At 109f13f11, features.ini has all five switches OFF (ship_corridor_sight, stern_ladder, ship_guard_shift, boris_storage,
  quiet_bomb). The C22 build has to turn them on.

## Worst disagreements first

1. **The coin case (and the clip) walk 47 into the storage while Boris is on his first trip.** Boris.sdl `RRBsTime`
   (rr_quiet_way.py line 820): with no change yet, his own clock is set to **60 s** after his first Guard pass, so he goes at about 60 to 65 s
   game time. The docstring says "every OWN (120) s when there is no change". `re/quiet_way.py` only plans a trip SOON s after a
   change. The first change starts at about 45 s (FIRST) and reaches phase 3 at about 65 to 70 s. `coin` throws at once, and 47 is at the
   storage door (-505, 2750) at about 77 to 80 s. By then Boris is either at GOODS_SPOT (-610, 2735) or walking back out through that
   same door (his path goes through (-440, 2770) and (-505, 2750), and IN[-1] is (-560, 2765), 58 cm from his spot). The likely outcome is
   that Boris sees 47, goes to sArmNuke, and "nobody saw him" fails with the bomb armed. The script is not wrong as code. The test and
   the paper timetable assume a Boris who is home. The clip has the same timeline (piece 2).
2. **The clip strangles nobody: `said()` searches the whole log.** In `clip_quiet_way.py` line 56,
   `s.until(lambda: s.said("RRBORIS goes"), 60)`. Then `T.boris(film=True)` waits for `said("RRBORIS there")`. Both lines are
   already in the log from the 60 s trip in point 1, so both waits return at once. Piece 3 then films 47 sneaking up and
   "strangling" at an empty GOODS_SPOT. The run writes the verdict "not judged", so only a person watching would catch it. (In the test's own `boris`
   case the game is fresh, so the first "RRBORIS there" is the real one.)
3. **`action` docstring vs code.** The docstring says: "If the first is NO and the second yes, all is well (the plugin does it)."
   The code puts only `"the script's message alone shows the action"` into `res`. The plugin's answer is only printed. So in the
   "plugin does it" case `action` FAILs (exit 1), and MR9's "action PASS" cannot be reached even though the design calls that
   outcome good. Someone must decide which one is meant before the run is judged.
4. **`below` can pass without the coin reaching anyone.** coin.rs `sound_event` tells nobody more than **400 cm up or down**. 47 is put
   at y 603 and the men stand at FLOOR 1002, so the gap is 399 cm. A coin that lands 2 cm lower is heard by nobody, and
   "nobody turns to it" (RR_QwTricked == 0) passes without the deck rule (`RRQwDeck`, > 250 cm) ever running. The number told is
   exported (`c47menu_coin[3]`, "last told count"), but the test does not read it. Its second half, `not said("RRQWAY stays")`, looks for
   the wrong line: during the talk a same-deck coin prints "RRQWAY coin", not "stays". It does no harm, because the Tricked check covers it.
5. **`coin` never checks that the guards heard the coin or turned.** "the coin lands" counts landings (`c47menu_coin[1]`), not
   listeners. "3 s to spare round the corner" is worked out from the test's own `Q.LOOK` and the landing time, not from when the men
   really turn back ("RRQWAY back N"). If the coin is never heard, the row still passes as long as nobody happens to see 47.
   Only `nocoin` (seen without a coin) makes `coin` mean anything, and it is a separate game.
6. **`action` "nobody arms it after" passes if nobody ever looks for Boris.** It is only `not said("RRQUIET armed")`. In the
   script, the arming is held back by RR_QwOff. After the disarm, the only thing that sets RR_QwOff is the plugin, once the test
   switches it back on (`sb_pure` OFF bit). LeaveShip sets it too, but nothing shows that the disarm sends LeaveShip. So the row
   tests plugin + script, not the script alone, and it has no positive event: "RRQUIET looks for him" is not required.
7. **`corridor` "unseen" has no proof that the stock alarm was armed.** 47 is PUT into the box (EnterWarningBoxB). If a
   teleport does not raise the box event, stock BodyGuard.sdl (alarm within 15 m without sight) would stay calm too. The row would
   then pass on the shipped script. `not s.said("ArmBomb")` (test line 153) can never be true: no script prints "ArmBomb".
   Only `corridor --stock` going red on "unseen" proves the row.
8. **`watch` "the other one is midship" has about 3 s of margin.** The check comes at the third take-over + 57 s (SOON + 45). Change 4's
   phase 1 starts at change 3's phase 1 + 90 s (RR_QwNext), which is take-over + (90 - D), where D is how long a change lasts. On the
   straight-line count D is about 30 s. A change of 33 s or more means BodyGuard1 has already set out from REST, and the row FAILs
   with nothing wrong in the routine.
9. **`disarm()` gives the flag 3 s.** `flag(0x216)` comes from bomb_save's snapshot. `bs_frame` stops updating it behind a scene over
   the mission (gate 3), and the disarm cutscene lasts 275 frames (CUT 15 s). If the level flag only shows after the cutscene, the
   test reports "the key did nothing" and tries to place 47 again during the cutscene. That gives a false NO for "disarmed".
10. **The test never checks the switches except quiet_bomb.** The assert `RR_QwSleep` only guards the SLEEPS cases. On a build without
    ship_guard_shift, stern_ladder, boris_storage or ship_corridor_sight, the other cases go FAIL or VOID instead of saying "wrong build". That is not a false
    PASS, but a red run from a wrong build reads like a fault.

Agreements checked and found right: role numbers (1 BodyGuard1, 2 ShipCrewRegularB03, 3 BodyGuard2, 4 ShipCrewRegular03)
match the script's `NameForParentObject` tests. Phase numbers match (TALK = 3 = the relief's password; 4 answer; 5 then
take-over by the relief, RR_QwDuty := his number). Boris' state names match (Guard, RRStorage, sArmNuke, GoToCar). The scene
names match (RR_QwPhase, RR_QwDuty, RR_QwQuiet, RR_QwTricked, RR_QwSleep, lRRQwBombRef, lRRQwBorisRef). The printed lines match
(RRBORIS goes/there/home, RRQUIET sleeps/armed/looks for him, RRQWAY phase/coin/looks/back/post/stays). The coin settings match
(ini ThrowCm 1200 / NearCm 500 / HoldMs 800 = ship_sight CM_FAR / CM_NEAR / HOLD). MISS 120, LOOK 10, FIRST 45 and EVERY 90 are the
script's own constants, imported. System.print reaches the test: `capture_log` sets the ScriptDebugPrint flag (headless.py 1268).
bomb_save bits: +0x214 shown (objective listed), +0x215 killed, +0x216 disarmed, as the test reads them.

## Case by case (what the script does / what the test waits for / where they part)

- **action.** Test: plugin muted (`c47menu_sleeping_bomb(1)`), `shown() is False`, wire (invisible, put 150 cm south of Boris, strangle).
  Script: Boris' OnDead with `!bNukeArmed && !bHitmanSpotted` sets RR_QwQuiet 1 and RR_QwMissAt = now + 120, sends
  EnableNukeObjective to 47 and ActionShow to CSNukeExplode (= lRRQwBombRef), and prints "RRQUIET sleeps". The test reads
  RR_QwQuiet == 1, flag 0x214, and `shown()` on the same lRRQwBombRef, so test and script agree on the object. Whether CSNukeExplode is
  the TimerBox that holds the Disarm action is assumed by the test, the plugin and bomb_save alike, and is unproven. If it is not,
  `shown()` returns None and the `about()` line says "action shown None". Disarm: STANDS within 100 cm of the TimerBox, action key,
  flag 0x216 within 3 s (point 9). Then the plugin is switched back on and the test waits 195 s at FAR. The script's duty guard searches at
  death + 120 s, ending within 60 s in RRQwArm (silent if RR_QwOff). Points 3 and 6.
- **ladder.** Level objects only (stern_ladder); no script involved. Up: quay to the aft deck by the steps; down: backwards to the quay; health unchanged.
- **corridor.** Unseen: invisible, put at (-440, 2450) inside box B, watched 8 s, Boris must stay in Guard/RRStorage. Script: BodyGuard.sdl
  EnterWarningBoxB now needs `bHitmanVisible`; Enemy's ObjectVisible + `RRQwCorridor` alarm only when seen. Seen: put at
  (-395, 2250), 1 m in front of the post guard and inside his view cone (he looks 35 degrees off the corridor). That gives AlertBoris, Boris to sArmNuke.
  A guard who simply attacks 47 sends AlertBoris too (`OnAttackTarget`), so "seen: alarm" proves sight, not the R&R rule. Point 7.
- **watch.** Script: RR_QwNext = first tick + 45. The off-duty man at REST starts phase 1 and pushes Next on by 90. The relief walks to TALK_B; the guard
  leaves his post when the relief is within 7 m, then TALK_A; the relief says his line at a distance under 2.2 m (phase 3), the answer
  (phase 4), then take-over (phase 5 to 0). Test: duty [1, 2, 1, 2], gaps 70 to 115 s, then +57 s: man 2 at POST, man 1 at REST (80 cm),
  BodyGuard2 at POST2, Boris "there" at least 3 times, "home" at least 3 times and within 120 cm of HOME. Boris makes one extra trip at 60 s
  (point 1), which the "at least" counts hide. Point 8.
- **coin / nocoin.** ready(): stairs' room, sneak, stairs' door opened, back to WAITS; `talk()` = phase 3; to THROW; throw
  (194 degrees, 0.5 s). Script: in phases 3 and 4 a same-deck type-21 coin with the man not seeing 47 sets RR_QwTricked once. Both men
  turn and walk up to 150 cm towards it until landing + 10 s, then "back". A line cut short is not said again, and the change goes on.
  Test: walks WAY, storage door, IN, door; nobody seen, at least 3 s spare (computed), x < -515, man 2 at POST within 40 s, still nobody.
  nocoin expects `seen`. Points 1 and 5.
- **boris.** 47 in the corner (HIDES), waits for "RRBORIS there" (195 s; in a fresh game the 60 s trip brings it), +1.2 s, not seen,
  STRIKE, wire. "the bomb sleeps" = "RRQUIET sleeps" and no "armed". Then invisible and "RRQUIET armed" within 270 s, at least
  MISS - 5 s after. Script: the duty man searches at death + 120 (SEEK points; the second is the storage door, where the body lies),
  and RRQwArm prints "armed" and sends ArmBomb2. Agrees.
- **relief.** Phase 1, +5 s, the relief killed (Die native, no OnDead). Script: man 1's RRQwOver sees no beat or a dead mate for 15 ticks
  (3 s) and sets phase 0. Wire, FAR, "RRQUIET looks for him" within 190 s, "armed" within 70 s more. Agrees.
- **below.** Point 4.
- **save / nobody.** Through the menus with test_saves_all_levels' plugin set: F5/F9 twice, Boris dead and the bomb asleep. The script
  writes lRRQw*Ref at every level start (kept fresh by saves.rs); RR_QwQuiet/MissAt come back from the save. If a load
  ever left RR_QwQuiet 0, `sb_pure` would write it again after about 5 s, so "still asleep" cannot tell the script's value from the
  plugin's. nobody: men 1 to 3 killed before the wire; no script arms. The plugin arms at MissAt + 210 s (plus 10 looks): about 335 s of the 350 s
  window if the clock comes back with the save. If it restarts, MISS_AT is set again first. The margin is about 15 s.

## What the first game run has to show for it to count

Build:
- B1. The build log line `quiet way (ship_corridor_sight, ship_guard_shift, boris_storage, quiet_bomb)`, no NOT APPLIED line for
  rr_quiet_way, and stern_ladder and the quiet crates applied. The game's compile check (re/compile_check.py) must show Enemy.sdl,
  BodyGuard.sdl, Boris.sdl and Guard.sdl of C2_2 compiled. A crew without AI = the void of 12-27 again.

Every case (the test prints the last 14 RRQ/RRBORIS lines; keep the whole log):
- E1. "RRQWAY phase 1 by 2" within about 50 to 60 s of game time, followed by phases 2, 3, 4, 5 (each "by" the right man) and "RRQWAY post 2".
  Without these lines the routine never ran, whatever the rows say.
- E2. The time of every "RRBORIS goes / there / home", printed next to 47's own times (storage door, corner).

action (must PASS; it is the gate):
- A1. `about()` before the wire: "action shown False" (not None). After the wire with the plugin muted: "RRQUIET sleeps" in the log,
  RR_QwQuiet 1, flag 0x214 yes, "action shown True". If shown stays False and the plugin's turn shows it, record that as its own verdict (point 3).
- A2. "at the bomb" line within 100 cm, flag 0x216 = yes, then the cutscene.
- A3. "RRQUIET looks for him" between death + 120 and + 180 s, NO "RRQUIET armed" after it, RR_QwQuiet 2 at the end, and bomb_save's
  armed bit clear. Without A3's first line, "nobody arms it after" judged nothing.

coin / nocoin:
- C1. "coin heard at" close to the paper's spot for (194, 0.5) from re/quiet_way.py, and `c47menu_coin[3]` (told) at least 2.
- C2. "RRQWAY coin", "RRQWAY looks 1", "RRQWAY looks 2", then "RRQWAY back 1/2" about 10 s after the landing. 47 is round the
  corner (WAY[5]) at least 3 s before the earlier "back".
- C3. Boris' "RRBORIS" times vs 47 at the storage door: he must not be in the storage or on its doorway then (point 1). If he is, the
  case is a timetable fault, not a verdict on the coin.
- C4. nocoin: `seen` yes, with WHO saw him and where. Without that, coin's PASS means nothing.
- C5. A picture at the landing: both men turned to the coin. A picture at the corner: their backs to 47.

below:
- B-1. `c47menu_coin[3]` (told) at least 2 for the below coin; the men at the talk among them. Told 0 = VOID, not PASS.

corridor:
- K1. `corridor --stock` once: "unseen: Boris stays calm" must be NO there. Only then does the row on the C22 build mean anything.

watch:
- W1. The four duty values with times, gaps 70 to 115 s, and the length of each change (phase 1 to "post"). If a change lasts 33 s or more,
  a red "midship" row is the check's margin (point 8), not the routine.

boris / relief / save / nobody:
- R1. boris: "RRBORIS there" comes AFTER 47 is in the corner (fresh game). Then "RRQUIET sleeps", and "RRQUIET armed" at least 115 s later.
- R2. relief: "RRQWAY phase 0" within about 5 s of the kill, "looks for him", "armed".
- R3. save: both loads, lRRQwBorisRef a live object, RR_QwQuiet 1 read within 2 s of the load (before sb_pure could have written it), 47 disarms.
- R4. nobody: RR_QwQuiet 2 with the plugin's ARM (`c47menu_sleeping_bomb(0)` bit 8 in the "everything done" half) and the time from the load.

clip:
- P1. Before filming piece 3, the wait must look only at lines that came AFTER piece 2 (point 2). The film must show Boris
  arriving at his goods while 47 is in the corner, and the wire on him. A picture of the strangle with Boris in frame.
