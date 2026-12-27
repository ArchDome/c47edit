# sw-rating (swarm 12-22): Q21 slow-mo meter level tag, Q14 take-clothes menu lock

## Q21 test_rating_level_tag: 0 slow-mo frames in one level (12-22)
- Cause 1 (the main one): a test timing assumption, not a plugin regression. badass.rs counts a frame as played only
  when the laptop is not up, and c47menu's `laptop_up()` (laptop.rs, lib.rs ACTIVE_MS = 400) means "the laptop drew a
  frame in the last 400 ms of REAL time". The test pressed Esc and ran `advance(8)` in lockstep: 240 frames as fast as
  the PC draws them. After the power-off that wall-clock window covered a varying share of those frames, all of them
  on a fast streak (= 0 slow-mo frames).
- Evidence: new test counters c47menu_badass [10..13] (frames not played because of no mission UI frame / load / laptop
  / pause hub); the test prints them counted from the Esc, plus the wall time.
  - `--unpaced` (the old steps), 2 runs: 8 s of game time took 0.51-0.98 s of wall time; "laptop" ate 124-226 of the
    240 frames; played 21-123 (C5_1 21, C4_1 28).
  - probe with 0.5 s steps and plugin calls between them (wall time passes between steps): 210 played in every level.
  - paced (fix), clean runs: 229-230 played in every level, "laptop" 17-18 frames, 1.9-2.6 s wall.
- Cause 2 (rarer): an Esc that leaves the briefing laptop up. Paced run 1 (first version, one Esc): C3_1 laptop up for
  all 246 frames, 0 played. Second version, run 3: C3_1 needed 2 Escs, C4_1 3. The Esc becomes a click on ButtonPower
  that the worker posts as down, then up 30 ms later in WALL time (laptop.rs lap_tick). Over the 5 clean runs 5 of 15
  level starts needed a 2nd / 3rd Esc. UNEXPLAINED: probe_q21b (Esc, then frames at 30 fps real time, c47menu_lap power
  clicks counted) worked with one Esc in all 3 levels at 30 fps and at 60 fps (6 of 6), so "down + up land between two frames" is not
  shown, and why the test's Esc fails more often than the probe's is not known. Open for
  the laptop.rs owner; a player would just press Esc again, but it is worth a look (C47 must work at any fps).
- Proof: 5 of 5 clean runs PASS (229-230 of 240 frames played per level, laptop 17-54 frames). mutate.py
  rating_level_tag: proven (baseline PASS; Rating=0 red by verdict; Meter=0 red by verdict, re-run alone in 94 s after
  a first attempt only timed out in the slot queue).
- Fix (test only, verdict unchanged): frames around the Esc run at real speed (paced, 30 / s); another Esc (at most 3,
  printed "Escs") only while the laptop is still up after a real second (never after it is down: that opens Options);
  then advance(7). `--unpaced` keeps the old steps.
- Not a player bug for cause 1: in a real game, game time and real time run together, so the window is 0.4 s of play
  after closing the laptop. Proposal for the laptop.rs owner (not done here): count laptop frames instead of real ms.
- Hazard found (my own runs, not the fix): the test's private plugin folder test-results/rating_tag_plugin is shared by
  every run of this test in one checkout; a mutate.py run queued at the same time wrote its sabotage ini (Rating=0,
  Meter=0) there and two of my plain runs loaded it (all counters 0 / played 229 but 0 slow-mo). Never queue mutate
  and a plain run of the same test together. Those two runs are not counted.

## Q14 test_take_menu_lock: menu entry '' (nightly 12-22)
- Cause: the test's set-up, exposed by the headless System.dll gate (376ec72, 12-21). setup() (test_hold_context) turns
  47's BODY towards the body on the floor with small mouse moves until within 3 deg. With c47turn loaded, [Camera]
  HeadFollow=1 (owner 020): the mouse turns the camera, the body follows only past 40 deg. The loop never got under
  3 deg (stuck 4.1) and kept nudging the camera: it ended 25.6 deg off 47 (47 -24.8, camera 0.8). The context menu picks
  along the camera ray -> 0 entries -> the pick did nothing -> 47 walked 214 cm.
- Evidence (tools/tests/probe_q14.py, scratch, not committed):
  - c47menu + c47turn, current harness: err 4.1, menu count 0 through 12 tilts (repro).
  - c47menu only (test_hold_context's plugins): err 2.6, count 2 at tilt 3, "Take clothes (T)".
  - c47turn with HeadFollow=0 (C47_MUTATE ini): err 2.8, count 2 at tilt 3.
  - c47turn, pre-gate headless.py (47340e5): err 2.8 (loop ended under 3 deg), count 2 at tilt 3.
  - c47turn, current harness + camera turned onto 47's heading (c47turn_cam [6]/[7]): err still 4.1, count 2 at tilt 3.
- Fix (test only, c38c566): align_camera() after setup() turns c47turn's camera onto 47's heading (small moves, the
  body stays). Not a game bug: the player aims the camera at the body.
- Proof: 3 of 3 PASS ("camera vs 47: 25.6 deg off -> -0.0", entry 'Take clothes (T)', 0 cm after 1 s and 4 s,
  Hero -> RedDragonMember). mutate.py take_menu_lock: proven (baseline PASS, DisguiseNoSkip=0 red by verdict; run
  alone: entry found, outfit changed, but 47 walked 211 cm).

## Q55 part 3: `now | 1` stamps (branch q55-wrap-sites, from main 6a27fcf)

- Cause: a "when" stamp stored as GetTickCount | 1 (so 0 = none) is one ms AHEAD for an even tick; a read in the same
  15.6 ms tick computes now.wrapping_sub(at) = u32::MAX -> "too old" at once, about every second time.
- Fixed (store now.max(1), aad1e6d): takedown TD_PEND_AT (victim clip), restart QL_AT (quick reload -> kill fallback),
  skip_hint CS_PRESS_AT, pad_game LOOK_AT / PAD_INPUT_AT (+ VIEW/SH_DOWN_AT, already signed), trophy_air rel,
  markers READ_AT, rating TAG_TICK, elevator SCAN_AT / DROP_AT, window RS_ARMED, restart RS_SEEN (flag only).
  Left alone (correct): skip_hint CS_UP_AT, pad_game RUMBLE_UNTIL (future deadlines | 1, read as due-or-not).
- Not mine, still `| 1` with an unsigned same-tick read (lint_plugins check i lists them all, warning only):
  load_lock.rs LK_SINCE (166-167: the input lock drops for the rest of that tick during a load), R_AT ring (81/104:
  a plugin's own post read in the same tick is not recognised); loadscreen.rs LS_BAR_T0 (493: the bar shows full for
  one frame); lean.rs LEAN_CAM_AT (332 vs 247, signed but -1 is outside 0..=500: the lean is refused that tick).
  checkpoint / saves / subtitles / hints are Q55 parts 1-2; menu.rs PTR_MISS_AT (111/115) goes to the Q7 shift.
- Proof hook: c47menu_ql_same_tick(1) = ql_start stamps an even tick and runs ql_tick in that tick; 2 = old stamp.
  test_quick_restart: hook 1 PASS (started 1, gone 1, 0 fallbacks, gone after 16 ms, reload 0.3 s); hook 2 (old stamp)
  FAIL for the right reason (gone 0, 1 fallback to the kill, death-screen route, reload 5.2 s). mutate --only 1: red.
