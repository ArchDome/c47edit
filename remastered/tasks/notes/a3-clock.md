# a3-clock (2026-12-24 evening): the Esc pause and the game clock

Branch a3-clock from swarm-next 4234ef34. Job from the coordinator: prove what the pause hub does to the code that
reads a clock drop as "a new 47 / a new level", fix it with one shared check where a fault is proven, repair
test_game_clock's controls, then (time left) the menu's 530 object scans a second.

## What the engine does (measured)

tools/scratch/clock_pause_probe.py, C1_2, the four plugins of the build:

| moment | engine clock (sysi+0x37c5) | last scene loaded | c47turn_hero_gen | c47menu_rating_backs |
|---|---|---|---|---|
| playing | 92.7, 105.8 | C1_Hongkong\C1_2_Laptop | 1 | 3 |
| hub up 3 s | 19.6 (the hub's own time, from 0) | OptionsScreen | 1 | **4** |
| hub closed, 3 s later | 125.3 | OptionsScreen | 1 | 4 |

The clock is the TOP scene's. The hub (Esc: "Execute Push Scene OptionsScreen") reads its own time from 0; closing it
gives the mission's clock back where it stood (it does not run during the hub). So:

- code on the **game thread** (47's hooks: c47turn, knife_aim, jump) does not run in the hub and sees no drop at all.
  hero_gen stayed 1 over the pause: **c47turn is not affected, left alone.**
- code in c47menu's **overlay** (overlay.rs ov_swap: every SwapBuffers, the hub's frames included) saw the hub's 0 as
  "the clock went back". That is where the faults were.

The earlier first-run reading "closing the hub 3.133 -> 0.167" (a3-redfix note) was test_game_clock's hub never
closing: its second Esc started another menu scene, and the whole rest of that run stayed in menus (see below).

## Per plugin (before the fix)

| code | runs in the hub? | what a pause did | player sees it? | proof |
|---|---|---|---|---|
| suspicion.rs sus_decay (meter.rs sus_draw, overlay) | yes | `now < last_seen - 1` emptied EVERY watcher at hub open | **yes: every guard's suspicion meter is gone after Esc-Esc; pausing resets detection (exploit)** | test_pause_clock (below) |
| rating.rs rt_draw (overlay) | yes | `gt + 0.5 < RT_LAST_T` = new copy at every hub open: ba_reset, sm_reset, objective baseline + pending death/flip pairs + dead poll re-adopted, target list cleared and the level tag scanned again (in the hub's scene) | rarely: a headshot victim hit just before Esc who dies after it is lost from RECS (a body kill = a slip, can cost Badass Assassin; no Focus refill); up to 0.25 s play time per pause (PEND_S); Focus: 2 s grace after the reset (a kill in the first 2 s after a short pause pays nothing); is_target false until the tag is found again (sedative TargetPolicy). The hub's stats block shows the frozen LIVE set, so the hub itself looks right | c47menu_rating_backs 3 -> 4 (probe), test_pause_clock |
| badass.rs | yes (via rating) | ba_reset (above); its own `t >= r.at` drop also clears RECS | see rating | code |
| slowmo.rs (Focus meter) | yes (via rating) | sm_reset: GRACE 2 s re-adopts the deed counts, the c47gfx focus look switched off | Focus refills missed near a pause (meter is [SlowMo] Meter=1, default off) | code |
| coin.rs co_frame (overlay) | yes | a coin in flight (`now + 5 < CO_LAND_AT`) dropped, a running lure released (`now + 5 < LU_UNTIL - ...`) when the mission time was > 5 s | a guard walking to a thrown coin loses interest after a pause | code |
| npc_collide.rs nc_frame (overlay) | yes | `now < last` at hub open and `now - last > 1000` at close: everybody let go twice per pause | an NPC held off scenery could step into it right after a pause | code (file not touched: fixed through sus_now) |
| radio.rs, secure_gun.rs, hunt.rs, noise.rs, alert.rs, knives.rs, sedative.rs ... (sus_now users in the overlay) | yes | timers measured against the hub's clock | not looked at one by one | fixed through sus_now |
| c47turn hero_gen (camera orbit, held feet, steady stub) | no | nothing (hero_gen 1 -> 1) | no | probe |
| knife_aim.rs, jump.rs (raw clock, game thread) | no | nothing | no | code |
| second_wind.rs | - | uses CUI_PTR, not the clock | no | code |
| hints.rs | - | no clock-drop logic found | no | code |
| fp_hands.rs now_s (raw clock, from fh_frame in the overlay) | yes | not looked at | ? | open |
| saves.rs fall detector (raw, worker) | ? | the wrapped u32 makes the old samples "far back": no false fall | no | code (no-touch file) |
| death.rs go_page_time | - | sums its own steps, made for scene changes | no | code |

## The fix (22b62f88)

plugins/common/clock.rs `MissionClock`: holds the mission's time still from the load of a scene WITHOUT a folder
(OptionsScreen, Intro) until the mission's UI runs frames again (items.rs CUI_FRAMES, 2 frames); a scene WITH a folder
(a mission, its laptop) passes its own clock on, so a load / restart / new mission still drops as before. The second
sign is airport.rs's scene-load hook (the name the engine loads); no hook = the raw clock, as before. Used in one place:
suspicion.rs game_time = c47menu's shared `sus_now`, which rating, badass, slowmo, coin, npc_collide and the other
overlay code read. Not used in c47turn (no fault there). env C47MENU_CLOCK_RAW=1 = the raw clock (MUTATE switch).
Unit tests: test_plugin_units (clock: hub held, push seen before the drop, a hub open longer than the mission, a real
load drops, exit to the main menu then a new mission, no hook).

## Tests

- test_pause_clock.py (new): C4_1, a soldier's meter to 0.3, 47 out of sight, Esc, 3 s, Esc. Judged: c47menu clock held
  in the hub / running after, the meter kept (>= half), no rating restart. `--stock` / MUTATE env
  C47MENU_CLOCK_RAW=1 = red. Results: see the end of this note.
- test_game_clock.py repaired: the hub phases are kind "engine" (the engine's clock is the top scene's: not judged), the
  hub is judged on c47menu's clock instead (held / released, no rating restart); the hub is closed with up to 3 Esc
  presses until the mission's clock is back past where it stood; the intro watch starts 0.3 s into the mission's clock
  instead of after the settle (it had ended during the settle: 504 frames at the first look).

## Results (12-24, a3-slot2 install, two slots)

- test_pause_clock (C1_2): **PASS** with the fix (hub up: OptionsScreen, engine clock 80.5 -> 3.1; closed: 81.1;
  c47menu_clock_held 1 in the hub, 0 after; rating restarts 3 -> 3). `--stock` (C47MENU_CLOCK_RAW=1): **FAIL**
  (held 0, rating restarts 3 -> 4). The meter part did not run: C1_2 has no soldier who sees 47 at once, and in a
  menu-started C4_1 Esc opened no hub (clock ran on, no OptionsScreen load: 2 runs) - not found out why. A level
  loaded straight (headless.Game("C4_..zip")) has no hub at all. So the suspicion wipe is shown by the code path
  (sus_decay: `now < x.last_seen - 1.0` with `now` = the hub's 0..3 s) and by the same clock the test proves held,
  not by a meter read in a game.
- test_game_clock (repaired): see below.

## Item 3: the menu's ~520 scans a second

tools/scratch/scan_who.py (c47menu_scan_by), main menu, shipped ini, 10.8 s: 517 scans/s =
restart.rs:46 493/s (hero_scan from `hero()`), items.rs:173 21/s (qi_list), first_person.rs:708 1.3/s, the rest < 1/s.

Cause: restart.rs `hero()` keeps only a LIVE 47 for 500 ms (HERO_PTR); with no 47 (any menu) every caller - ~80
places, many each frame - scans the whole table (0x40000 slots) again. qi_list (items.rs) the same with no
InventoryList. **restart.rs is a no-touch file: not changed.** Proposed: remember "no 47" too, e.g.
`static NONE_AT`; if the last scan found none less than 50 ms ago (TICKS), return 0 without a scan (<= 20 scans/s from
hero() in the menus; a new 47 is seen at most 50 ms late; a live one still at once from the cache). qi_list: the same
with 250 ms. Check with scan_who.py (main menu) and tools/re/scan_rate.py.

## test_game_clock: repaired only in part, still FAIL (run 2, 21:36-21:45, 526 s)

Changed: the hub phases are kind "engine" (the engine's clock is the top scene's, not judged); the hub judged on
c47menu's clock (held / released, no rating restart); Esc pressed up to 3 times to close; the intro watch starts 0.3 s
into the mission's clock.
What run 2 showed: in C1_1 the first Esc POPS a scene (at the "hub open" drop the log says "Execute Pop Scene": the
intro's scene, still on top although its frame counter stood at 510); each later Esc pops and pushes OptionsScreen
again ("Execute Pop Scene", "Execute Push Scene OptionsScreen"), so the run stayed in the hub: c47menu clock held up 0
/ after 1, a rating restart, bullet time only by the test hook, no fast forward, no quick save in 30 F5 presses, so
F9 had nothing to load (no scene line in 240 s), F11 F11 nothing. The intro was never seen running (510 frames at the
first look, 0.37 s into the mission's clock: it runs before the level's clock starts, or is that popped scene).
Not done by 22:00. Next: C1_2 by test_checkpoint.to_mission (where the probe and test_pause_clock open and close the hub
cleanly, Esc + g.advance), open the hub until the last scene loaded is OptionsScreen, close it until the mission's clock
is back past where it stood, then the controls; the intro check needs a level whose intro runs on the level's clock.
