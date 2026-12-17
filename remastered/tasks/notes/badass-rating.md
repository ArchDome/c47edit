# badass-rating session notes (newest first)

## 2026-12-09 Badass Assassin rating + gunplay stats (branch `badass-rating`)
Owner design 2026-12-09; rules in `tasks/SPEC_RATING.md` section 6. Code: `plugins/c47menu/src/badass.rs` (new),
small hooks in `rating.rs` (Stats fields, rows, title), `sedative.rs` (hit hook call + install), `lib.rs` (module +
install when Rating=1). Ini: `tools/rating_targets.py` WEIGHTS_INI `BadassSlips=1`, `BadassMinKills=1`.

**How it works**
- Shots: shot.rs SHOT_HERO counts calls of the shot function 0x0fdb0220 (once per projectile). RR_StShots now counts
  FRAMES with a shot (was: every call) so a shotgun blast = 1 shot. Shotgun pellet count per call is not measured.
- Hits / headshots: sedative.rs already wraps the one call 0x0fdf39c3 of the track-link hit builder 0x0fdfe170
  (thiscall(tlo, name, blk), ret 8). That wrapper was only installed with the syringe on; now also with Rating=1
  (`sd_hit_hook`, installed once), and it calls `ba_hit(tlo, blk)` first. ba_hit: shooter blk+8 == HitmanGround (or
  resolves to 47), weapon blk+0xc type +0xd9 in 1..4, hit info blk+0 != 0, the person alive (+0x76e != 1). The zone:
  the character's vfunc 0x6c0 = 0x0fd9c130 thiscall(out{zone u32, front u8}, &pos = info+0x2c, &dir = info+0xc),
  ret 0xc (test_signatures line added). **Measured: a hit at 172 cm above the feet gives zone 6 = head** (C1_2
  civilian + guard, 2 runs). second_wind.rs's comment calls slot 0x57c's result the zone; 0x6c0's out[0] is the zone
  after the bone mask -> zone map (0x69c), so 0x6c0 is the right one.
- Headshot kill: the person whose last 47 hit was a headshot is dead (+0x76e) within 3 s.
- Hits taken: 47's health +0x3024 or armour +0x3028 dropped in a frame; not counted while CK_PHASE != 0 (a load
  writes the saved health) or RS_STATE != 0.
- Play time: RR_StPlayMs, game-time deltas of frames where CUI_FRAMES moved, no laptop, no pause hub, no load.
  Stats.time = play time when > 0 (end screen time + profile best time now use it).
- All counters are scene ints `RR_St*` -> saves.rs saves/restores them with no format change (tested F5 / F9).
  For the saves lane: new names RR_StHits, RR_StHeads, RR_StHsKill, RR_StHurt, RR_StDmg, RR_StPlayMs; nothing in
  saves.rs / checkpoint.rs was edited. Note saves.rs's load resets RR_St* not in the save (it has room for 24).
- Display: Esc pause hub column 2 at page x 485 (heading "Badass: held/lost", Slips N of 1, Shots fired, Hits,
  Misses, Accuracy, Headshots, Non-head kills, Hits taken, Time); laptop / debug list the same rows; end screen
  in two columns. Title: Silent Assassin first, then Badass Assassin (RATINGS[5]), then the ladder.
  profiles.rs / notoriety.rs still get the ladder index (rt_rating): no Badass rung in the profile's best rating.

**Test** `tools/tests/test_badass_rating.py` (RUN_ALONE, muted, real route into C1_2): headshot kills through the
real hit path (test export builds the engine's ProjectileHit with hit info at head height), a hit taken, the pause
block (forced on: the harness can't open the Esc menu; screenshot test-results/badass_pause.png), F5, a miss (lost),
F9 (back), end screen title Badass (badass_end.png). PASS 2x (runs 2 and 3). Run 1 failed only because the test
ran at Professional difficulty (no saves); the test now sets Normal.
Not tested: a real fired gun (posted clicks don't reach the game), a shotgun's pellet grouping, the real Esc menu
layout against the hub's own buttons (test_pause_rating needs Esc), `--stock`.

**Open / owner calls** (SPEC_RATING.md section 6): civilians, no-kill missions, kills 47 did not cause, fall damage,
thrown-knife headshots, profile rung.

## Playtest 022 round (branch badass-022 from main 5ce5547)
- **Mission time restarted from 0 in the menu.** The counter itself never reset (the 022 session log shows RR_StPlayMs
  climbing and coming back on loads), so the menu read something else: with the pause menu / laptop up the plugin's
  reads of the mission's numbers are not the mission's (play time read 0 -> the fallback was the menu's own game time,
  from 0). Fix (rating.rs rt_draw): the pause menu and the laptop show the stats of the last frame the mission ran
  (LIVE, per 47); rt_stats falls back to the last played RR_StPlayMs before the game time. Checked on the laptop
  (test_slowmo_meter step 1); the real Esc menu cannot be opened headless.
- **Live timer / live stats** (badass.rs ba_live_draw; [Menu] LiveTimer / LiveStats, Options rows "Live mission timer" /
  "Live mission stats", default off): one box top centre in the HUD's green look, above the suspicion meter (it starts
  10% down): the play time, and one line "Kills, Headshots, Shots, Accuracy, Spotted, Alarms, Bodies found".
- **Slow-mo meter** (slowmo.rs, [SlowMo] Meter=0 default, Options row "Slow-mo meter"): bullet time = the engine's
  SlowMotion (scale 0.1). The bar drains in real time while the scale is 0.1 (Seconds=3 for a full bar); empty ->
  scale 1.0. Refills: Kill 15, Headshot 35, Takedown 30 (any non-gun kill or a sedated non-target), Objective 60,
  Start 100; running totals vs the copy's start, 2 s grace after a new 47 (loads). Bar = scene int RR_SlowFill
  (x10 + 1), saved with the mission. Drawn bottom left right of the SA circle. Needs Rating=1.
- CRT-on-HUD toggle (A2): not in main at 5ce5547, so the new items draw like the other overlay items (after the
  frame, over the CRT pass). When it lands they need routing through it.

## Load re-counted kills (C4_1, 2026-12-11)

- Saves session find: after F9 in C4_1 the stats read "Guards killed 24 / Slips 24" with 2 killed at the save.
- Cause: rating.rs counted dead character objects minus a base; after a load the base was 0. In C4_1, killing
  ColumbianSoldier_01 (he rides the truck at the start) and loading leaves 23 dead objects under his name (1 at the
  save). That is a saves-side matter, sent to the coordinator.
- Fix: a death counts once, when it happens in play, into the scene value RR_StKDead (saved and restored like the
  other RR_St* stats). The first look at a new copy and anything dying during a load / restart / respawn (load_lock.rs
  load_running) and 2 s after it are adopted, not counted. Test: test_rating_load_rider (C4_1 real route, RUN_ALONE).
