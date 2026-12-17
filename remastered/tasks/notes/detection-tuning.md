# Detection tuning: every number that decides how fast a guard notices 47 (2026-12-03)

The feature is `detection_tuning` (default `no`). Its code is in `plugins/c47menu/src/detection.rs`, and the table of
numbers is in `tools/detection_tuning.py`. That table writes both the ini section and `tools/presets/suspicion.ini`.

The settings are in **scripts\c47menu.ini [Detection]**. `Enabled` follows the feature, and every other key starts at
its stock value. The plugin reads the section **once at game start**, so the owner edits the ini, restarts the game and
plays again, with no rebuild. Enabled=0 changes nothing: no engine byte is touched, and the suspicion meter keeps its
built-in numbers.

The engine numbers are patched in memory at plugin start, which is the "install" point. The game files themselves are
never rewritten, because then every tuning step would need a new build.

This is static work only: the Ghidra export of HitmanDlc, capstone (tools/re/pe_util.py) and a scan of every level's
scripts. **Nothing was run in the game.** Addresses are HitmanDlc VAs.

## 1. How detection works (three layers), and the number behind each step
1. **Visibility checker** (EventsBase, constructor 0fe0e190):
   - It runs range and line-of-sight tests round-robin.
   - It tells each character's track-link object which objects are in range and line of sight (record +4).
   - The range comes from the script native **SetVisRange(range, speed)** (0fe02850). The native multiplies both
     numbers by 100 (`fmul qword [0feb0ea0]`, 100.0) and sends Msg_SetVisRange.
2. **Track-link update** (0fdfcf00, every frame, for each record):
   - **The view cone:** 47 is visible when he is inside the cone. The test is the cosine of the angle between him and
     the guard's facing, compared with tlo+0xa04 (horizontal) and tlo+0xa08 (vertical).
     - The constructor sets these thresholds at 0fdf29f6 / 0fdf2a64: cos(70 deg) and cos(45 deg). As full angles that
       is **140 deg wide and 90 deg tall**.
     - The script native **SetSight(fFOVH, fFOVV)** (0fe028d0) takes full angles in degrees (0..360 accepted) and sets
       cos(angle / 2).
   - **The always-seen radius:** 47 is also visible when he is **closer than 200 cm** (0fdfd418 `fcomp [0feb0c48]`),
     whichever way the guard faces. The exception is the `invisible` cheat (hero flag 0x40000).
   - **Losing sight:** **ObjectNotVisible** goes out **1.0 s** after 47 stops being visible (0fdfd659
     `fadd [0feb0e98]`). Records out of line of sight are still processed for 1.0 s after their last-seen time
     (0fdfd03d, the same constant).
3. **Script** (Guard.sdl and the per-level variants):
   - ObjectVisible runs ValidateAttack.
   - The guard attacks at once if 47 is armed (outside a priority outfit), is changing clothes or dragging a body, or
     is recognised. Recognised means IsTarget: he wears the same suit as when the guard made him the target.
   - **Stock has no meter: a guard goes from nothing to spotted in one frame.** The time to spot is "the frame he
     enters the cone".
   - The c47menu suspicion meter (`suspicion`, suspicion.rs) holds that event until the guard's own meter is full.
     So with Suspicion=1, the time to spot is the meter's numbers.

`0feb0c48` (200.0) and `0feb0e98` (1.0) are read by other code too (5 and 220 places). So the plugin never changes the
constants themselves. It points **these instructions' operands** at its own values instead.

## 2. Every number, where it lives, and its stock value
| [Detection] key | Stock | Where it lives | Notes |
|---|---|---|---|
| VisRangePercent | 100 | SetVisRange native, `fmul` at 0fe02885 | Scales every script's range. See table 3 for the stock values |
| VisSpeedPercent | 100 | Same native, `fmul` at 0fe02892 | The second number. **What it controls is still open**: probably how often the line-of-sight test runs for that guard (alert guards use 50, relaxed ones 2). One game run with VisSpeedPercent=10 against 1000 settles it |
| FovH / FovV | 140 / 90 | Track-link constructor 0fdf29f6 / 0fdf2a64 | Applies to every character built after game start. Scripts that call SetSight still override it (GuardDog.sdl, C2_1 / C2_2: 270 / 180) |
| NearCm | 200 | 0fdfd418 | The always-seen radius |
| LostSightMs | 1000 | 0fdfd659, 0fdfd03d | Also sets how soon a guard who lost 47 "sees him again" as a new event |
| Rise | 500 | suspicion.rs (was BASE 0.5) | Meter per second at every factor 100 %. Example: a guard 1.5 m away, facing 47, 47 trespassing, Normal = 0.5 x 1 x 1 x 1 x 1 = full in **2 s** |
| Decay / DecayAfterMs | 150 / 1500 | suspicion.rs (DECAY, DECAY_AFTER) | The "forget time": from full to empty takes 1.5 s + 1 / 0.15 = **8.2 s** |
| FullHoldMs | 10000 | suspicion.rs (FULL_HOLD) | A full meter stays full this long after the guard last saw 47 |
| FullNearCm / ZeroFarCm | 500 / 3000 | Distance factor | 100 % up to 5 m, then linear down to 0 % at 30 m |
| ConeFullDeg / ConeEdgeDeg / ConeEdgePercent | 30 / 60 / 30 | View factor | **See finding 4.1** |
| Crouch / Sneak | 50 / 70 | Stance factor | Crouch only counts c47menu's own crouch |
| Drag / Armed / Running / Still | 300 / 250 / 150 / 60 | Action factor | |
| RunSpeed / StillSpeed | 350 / 30 | cm/s | Thresholds for running and for standing still |
| Disguise | 25 | Disguise factor | Applies in an outfit other than the guard's own. Same outfit as the guard (peers) = 100 % |
| Trespass / Hostile | 100 / 200 | Zone factor | Scene ints HitmanNotAllowedHere / RR_HostileZone. In public areas, with no suspicious action, the factor is 0 and the stock event passes at once |
| EasyPercent / ProPercent | 60 / 140 | Difficulty factor | |
| MeterSizePercent / MeterTopPercent / MeterFlashMs | 100 / 10 / 1000 | meter.rs | The HUD, see section 5 |

The suspicion rows are multiplied further by the alert level (alert.rs: [Alert] Level1Suspicion 1400, Level2Suspicion
2000, BlownSuspicion 3000) and by notoriety ([Notoriety] SusPerPoint).

**Hearing** is already tunable in [Noise] (noise.rs):
- Footstep radii: FootWalk 600, FootRun 1500, FootSneak 150 and FootCrouch 100 cm. The game's own value is 10 m
  whatever 47 does.
- Strangle and SilentShot radii per difficulty (stock 7 m).
- Heard* values: the suspicion added per sound.

**Disguise checks**:
- Stock is IsTarget only, and it is instant.
- [Alert] Level1Range 500 / Level1SpotMs 4000, Level2Range 800 / Level2SpotMs 1500 and BlownSpotMs 800. These need
  alert_levels and the guard scripts.
- C1_4's enforcers (rr_enforcers.py) have **script constants**: 4 m, a hint at 1.5 s, spotted at 5 s, at most 3 s
  counted per check. They are compiled into the level at build time and are **not** in an ini yet (follow-up 6.2).
- These are listed in the preset file. They are not repeated in [Detection], so each number has one place to change.

## 3. Stock SetVisRange / SetSight values in the level scripts (scan of every level zip)
| Script | Relaxed (range m, speed) | Alert |
|---|---|---|
| Guard.sdl (all 13 copies: C0_1 to C5_x) | 30, 2 | 50, 50 |
| Enemy.sdl, Boris.sdl, C4_1_ColumbianGuard | (Guard's) | 35, 35 |
| C4_2 guards (pig, square, follower, patrol, 180) | 25, (2) | 35 |
| C4_2 natives / ledge native | 30 / 35 | 45 / 50 |
| Ivan.sdl | 5 | 50 |
| sniper.sdl | 45 | - |
| C1_1_BlueLotusMember | 20, 2 | - |
| HotelGuest (C3_1) | 30, 2 / 0.1, 0.1 (blind) | - |
| SwatMember (C5_1) | - | 50, 25 |
| C4 Colombian scripts | 1.0, 2.0 (nearly blind, e.g. asleep) | - |
| C4_1_SoldierInRiverHeli | maximumAttackDistance, 10 | - |
| GuardDog.sdl (C2_1, C2_2) | SetSight 270 / 180 | |

VisRangePercent scales all of these together. Per-script ranges would need script edits (follow-up 6.3).

## 4. Findings to keep in mind while tuning
1. **The 60 to 70 degree gap:** the meter's view factor is 0 beyond ConeEdgeDeg (60). The engine's cone reaches 70
   (FovH 140 / 2).
   - In that 10-degree band the meter rises at rate 0. suspicion.rs reads rate 0 as "no grounds", so the stock
     event passes **at once**.
   - So in a trespass zone, a guard who has 47 60 to 70 degrees off his facing reacts in one frame, as in the stock
     game.
   - Fix by tuning: keep `ConeEdgeDeg >= FovH / 2`. Example: ConeEdgeDeg=70 with stock FovH. Both presets follow
     it (forgiving: 50 is under 55; harder: 80 = 160 / 2). The defaults keep today's behaviour.
2. Inside NearCm (200), 47 is visible whatever way the guard faces. The meter's view factor is also 100 % under 2 m
   (suspicion.rs skips the angle under 200 cm). So NearCm effectively sets "felt from behind".
3. A FovH / FovV change only reaches characters created after game start. That is every level loaded afterwards, since
   the plugin starts in the main menu.

## 5. Where the suspicion meter and the HUD show
- **The meter** (meter.rs `sus_draw`, drawn from the overlay every frame):
  - Position: top centre of the screen. The centre sits MeterTopPercent (10 %) of the height from the top, plus the
    radius. The radius is 1/16 of the screen height x MeterSizePercent.
  - Shape: a flat half disc with a point aimed at the **top watcher**, meaning the guard whose meter is highest.
  - Colour: it fills white to yellow with that guard's level. When full it flashes at 8 Hz for MeterFlashMs, then stays
    solid.
  - A dark glyph inside shows the biggest factor: zone (an arch), weapon, body, action (a chevron), disguise (a
    circle).
  - It is hidden on Professional (Difficulty=2) and with [Menu] SuspicionMeter=0.
  - Test readouts: `c47menu_meter` [1] needle in degrees, [2] fill x1000, [3] reason. `c47menu_sus` (suspicion.rs
    header) has the rest.
- **Text hints** (the game's own DisplayWarning line, middle of the screen):
  - Alert levels: RRAlertDoubt "A guard is looking at your disguise closely", RRAlertSpotted.
  - C1_4 enforcers: RREnforcer / RREnforcerSpotted.
  - Trespass warnings (guard_escort).
- **Rating circle** (bottom left, rating.rs): it turns red when a guard saw 47.
- The stock game has no detection HUD.

## 6. Not done (follow-ups)
1. VisSpeedPercent: settle what the second SetVisRange number does (one game run, section 2).
2. Enforcer numbers (4 m, 1.5 s, 5 s, 3 s) into [Detection]. rr_enforcers.py would read scene ints written by the
   plugin, as alert.rs does with RR_AlertRange.
3. Separate scales for relaxed and alert range: the native sees only the numbers. Speed 2 means relaxed and 50 means
   alert in Guard.sdl, but other scripts differ.
4. The dogs: the SetSight native could take a percentage too.

## 7. Tests to run (game slots)
- **Enabled=0 (the default build):** `c47menu_detect[0] == 0`. Spot checks show stock bytes at 0fe02885
  (`dc 0d a0 0e eb 0f`), 0fdf29f6, 0fdfd418 and 0fdfd659.
- **Enabled=1 with stock values:** `c47menu_detect[0] == 0x7f01` (all 7 sites in). Behaviour is identical to Enabled=0:
  the C1_4 trespass test (tests/test_suspicion.py) gives the same warning times as in FIXES.md (4.1 s Normal).
- **VisRangePercent=50:** a relaxed guard no longer reacts to 47 at 20 m in his view (stock: 30 m range).
  VisRangePercent=200: he does.
- **FovH=60:** standing 45 degrees off a guard's facing at 5 m no longer fills his meter (stock FovH 140: it does).
- **NearCm=0:** standing 1.5 m behind a guard does nothing. NearCm=400: 3 m behind him he sees 47.
- **LostSightMs=3000:** after 47 steps out of view, bHitmanVisible stays on about 3 s. Read the guard's member, or look
  for the delayed ObjectNotVisible.
- **The meter rows:** Rise=1000 halves the C1_4 time to full. Decay=500 empties a full meter about 3 s faster.
  MeterSizePercent=200 / MeterTopPercent=30 move and grow the meter. Screenshot it.
- **The forgiving / harder presets** (tools/presets/suspicion.ini): one C1_4 run each, then note the time to spot
  close up and at 10 m.
