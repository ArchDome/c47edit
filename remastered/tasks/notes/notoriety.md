# Notoriety carry-over (feature `notoriety`, default off) - compile-checked 2026-12-02, NOT run

Rank 5 of tasks/notes/re-gameplay-upgrades.md (branch re-objectives).
- Branch `notoriety` = `profiles` + `noise` (alert levels, noise by stance) merged, plus this.
- The merge conflicts were only additive: overlay frame calls, and build_mod's ini text.

## Design (`plugins/c47menu/src/notoriety.rs`)

**Stored value.** Per profile (profiles.rs folder `C47Saves\<key>\notoriety.ini`, `[Notoriety] Value_<difficulty>`)
and per difficulty: an integer 0..`Max` (100).

**After a mission that ends well** (rating.rs `rt_screen_begin`, frozen stats, right after profiles' best time):
- delta = bodies × `WBody` 10 + alarms × `WAlarm` 15 + witnesses × `WWitness` 5 + spotted × `WSpotted` 3 +
  civilians killed × `WCivKill` 8 + guards killed × `WGuardKill` 2 − `DecayPerMission` 5
- A Silent Assassin mission with nothing to add takes off `CleanDecay` 15 instead.
- Failed missions change nothing (no rating screen).
- Target kills never count.

**The next missions:**
- **Suspicion meter** (needs `Suspicion=1`): rise × (1 + value × `SusPerPoint` / 1000), so 100 = ×1.5 with
  `SusPerPoint` 5. This is suspicion.rs `rate()` × `nt_suspicion_factor()`.
- **Alert level** (needs `alert_levels`): a new mission starts at 1 from `Level1At` 50, at 2 from `Level2At` 90.
  alert.rs applies that floor once per mission (`al_set_floor`, consumed at the new-CUI frame).

**Rating screen.** "Notoriety: N (+d)" (orange when rising, green when falling) at the right of the stats.
`Show=0` hides it.

**No profile → nothing.** Without a profile (profiles off or none picked) nothing is stored, the factor is 1 and the
floor is 0.

**Test exports:**
- `c47menu_notoriety[8]`: value, last delta, missions recorded, alert floor offered, suspicion ×1000
- `c47menu_notoriety_set(v)`

**Files:**
- notoriety.rs (new)
- profiles.rs: `pf_ini_get` / `pf_ini_put` / `pf_key_hash` helpers
- alert.rs: floor
- suspicion.rs: one factor
- rating.rs: two calls
- overlay.rs: `nt_frame`
- lib.rs: module + `nt_init`
- tools/build_mod.py: [Notoriety] ini, plugin gate
- mod/features.ini: `notoriety = no`

**Also on this branch: options.rs fix (2ac92d9).** The "Button pictures" row had live id 10 = the rating-screen row
(`L_RTSCR`) after the controller + rating merges into main. Changing the glyph style set the rating-screen switch
instead (compiler: unreachable pattern). It is now 13. **This bug is on main.**

## Tests to run (game slots; RUN_ALONE)
- **`python tools/tests/run_all.py notoriety`** (new, `tools/tests/test_notoriety.py`): **PASS 2026-12-02** (branch
  nonlethal on main). Two test-setup fixes:
  - `DifficultyFromProfile=0`: in the mission the difficulty came from the profile (Normal), but the value was set on
    Easy.
  - profiles.rs: a profile picked by the test export `c47menu_profile_pick` now stays current. The headless copy's
    own engine profile, set on the way into a mission, used to replace it.
  - Also passes: `alert_levels` (headless + static), `profiles`, and the static `witness_report` / `door_notice`.
  - profile picked; value set to 60 → floor 1, suspicion ×1.3
  - a new mission (C1_2 real route) starts at alert level 1
  - one guard killed, good end → delta −3, value 57 in notoriety.ini
  - screenshot `test-results/notoriety_screen.png` (look: the line does not overlap the stats or the profile line)
  - `--stock` must FAIL
- **To write when slots are free:**
  - (a) a Silent Assassin end (`c47menu_rating_end_test` with no kills) → −15
  - (b) difficulty switch (Easy) → its own value
  - (c) profiles off → value never stored, factor 1
- **Regression:**
  - `profiles` (helpers added)
  - `alert_levels`, `noise_stance`, `suspicion`, `rating_screen`
  - `options_pages` / `controller_rebind` (the L_GLYPH fix: "Button pictures" changes the glyph style, and the
    rating screen switch stays as set)
- **Build check:** `python tools/build_mod.py` writes `[Notoriety] Enabled=0` + all keys.

## Rank 7: civilians report a gun in a disguise (feature `witness_reports`, default off) - static test PASS, not run
**Stock** (AllLevels/Std/Neutral.sdl, identical in C1_1, C1_2, C1_3, C1_4, C2_1, C3_1 and C5_1):
- A civilian who sees 47 armed panics only in his own suit ("Hero") or while he is killing.
- When he panics, RunToSafeLocation already broadcasts a help request with 47's position and **current outfit**
  (`sHelpSuit`). Guards answer it (`ExamineHelpRequest`) and that outfit becomes the threat.

**Now** (`tools/rr_witness_report.py`, after the anchor `int iIsKilling = ...` in ObjectVisible):
- 47 armed, in a disguise, within `RR_WitnessRange` cm → the same panic + report.
- `RR_WitnessRange` is written by alert.rs from `[Alert] WitnessRange` 1200. Unset (alert_levels off) = 12 m.
- It sets `RR_DressSeen = 1`, so with alert_levels the outfit becomes blown and the level goes to 1.
- Built only with `script_size_limit` (BIG_SCRIPTS), like the other script patches.

**Tests:**
- `python tools/tests/test_witness_report.py` (static, all 7 levels: anchor, once, idempotent, line endings):
  **PASS here**.
- **To write when slots are free** (headless): C1_4 test copy, 47 in a Red Dragon outfit with a pistol drawn
  (giveall + draw), 6 m from a civilian:
  - "RRWITNESS armed" in the log, the civilian runs, a guard answers the help request
  - holstered (or 15 m away) → nothing
- `compile_check.py` on a build with the feature on (Neutral.sdl compiles: the int / float lines).

## Ranks 8-10 (value order): status
- **8a guards notice doors opened near them** (done, below): rr_door_notice.py.
- **8b a missing patrol guard is noticed:** done as "missed rounds" (below): patrol.rs, feature `patrol_checkin`.
- **9 thrown-item lure:** first question now has a test, `test_drop_sound.py`: does a dropped item already make a sound
  record? See noise.md "Rank 9". The text below is the old status. Blocked on the one RE item of
  re-gameplay-upgrades.md §2 (where sound records are created,
  to add a fake impact at a thrown item). Breakpoint recipe in noise.md. Then: on MSG_DROPITEM near a guard, add a
  type-6 record at the item. Not compile-only work.
- **10 accidents:** large (no push physics). Builds on the furniture-physics prototype (graphics notes §9). Out of
  scope here.

## Rank 8a: guards notice doors (feature `door_notice`, default off) - static test PASS, not run
- **Stock:** DOOR sounds (type 5) reach guards within 10 m, but the main Guard.sdl handler ignores them.
- **Now** (`tools/rr_door_notice.py`): a new `case 5:` in the main handler's Msg_Sound switch, before the noise lure's
  case 6.
  - An idle guard who can't see 47 hears a door within `RR_DoorRange` cm (alert.rs from `[Alert] DoorRange` 600;
    unset = 6 m) and walks to the spot: the lure's `Alert.SlowApproachAiming`.
  - Only while 47 trespasses (`HitmanNotAllowedHere`) or the alert level is ≥ 1, so public doors stay ignored.
- **Tests:**
  - `python tools/tests/test_door_notice.py` (static: 13 levels, once, before case 6, with and without the lure,
    idempotent): **PASS here**.
  - To write (headless): C1_4 NoGo zone, 47 opens a door 4 m behind an idle guard → "RRDOOR", the guard walks over;
    in a public area at level 0 → nothing. Plus `compile_check.py` with the feature on.

## Rank 8b: missed rounds (feature `patrol_checkin`, default off) - compile-checked 2026-12-03, NOT run
- **Why not "the leader counts heads":** C47's patrols are single guards on waypoint loops (AllLevels/Std/PatrolGuard.sdl
  and the per-level scripts that extend it). No script keeps a "my patrol" group; C1_4's PatrolGuardLeader is story
  logic.
- **Now** (`plugins/c47menu/src/patrol.rs`, driven from alert.rs `al_frame` about once a second):
  - Every live character whose script has a state ending in ".Patrol" is remembered. The script VM is track-link
    `+0xa43`, its state table `+0x5d` / count `+0x65`; saves.rs reads the same table.
  - When one has been dead (or asleep from the syringe) for `[Alert] PatrolMissS` game seconds, his round is missed:
    alert level 1, toast 47 "A patrol guard missed his round - the guards are on edge". Once per guard.
  - Found bodies already raise the level (RR_StBodies). This catches the hidden ones.
  - Forgotten on a new mission.
- **Settings:** `PatrolMissS` 0 = off (the default). build_mod writes 90 when `patrol_checkin = yes`. Needs
  `alert_levels`, whose al_frame drives it.
- **Export:** `c47menu_patrol[5]` = tracked, dead, missed, game second of the last miss, scans.
- **Toast id 47** is new in overlay.rs. Check for a clash if another branch added a toast 47.
- **Tests to run:**
  - `python tools/tests/run_all.py patrol_checkin` (new; C1_2 real route, PatrolMissS=5): the patrol guards are
    tracked (the export count = the test's own state-table scan); one killed far from 47; dead counted, not missed at
    2 s; missed + alert level >= 1 by 9 s; `--stock` FAIL.
  - **Look:** does C1_2 have PatrolGuard characters at all? If the count is 0, use C1_3 or C3_1 (both ship
    PatrolGuard.sdl).
  - Regression: `alert_levels`, `notoriety`.
  - Build check (do not run build_mod with probe flags): `[Alert] PatrolMissS=0` with the default features, and 90
    with `patrol_checkin = yes`. Checked statically by evaluating the ini expression.
