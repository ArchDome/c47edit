# Saves: messy soak + respawn flake (2026-12-20, helper, branch worktree-agent-a35851517e33e55d1)

From tasks/notes/known-fail-triage-1219.md: test_playthrough_messy (all 3 level jobs fail after F9) and
test_saves_respawn (flaky 4/6). Every game run on the hidden desktop, hitman gate before each run.

## 1. test_saves_respawn: the stall on the death laptop

**Reproduced** 2 of 2 with a diagnostic copy of the test (prints restart.rs / checkpoint.rs state and the shown laptop
buttons every 0.25 s after Enter; scratch, not committed).

Evidence (run 1, seconds after Enter):
- 1.0 s: death laptop up (`ButtonPower;ButtonMenu`), restart.rs state 1; 4.5 s: power pressed, state 2.
- 5.6 - 9.2 s: phase 1 repeats power every ~1.2 s (ck_repower 1 -> 4): the "restart?" box does not open (long frames
  while the laptop comes up).
- 10.4 s: `ButtonOk` shown; restart.rs puts the cursor on it (the UI dump: root cursor 566.9 / 365.9 = the OK button's
  centre, so the aim was right) and clicks (state 3, 4).
- 11.6 s: restart.rs state 0 (idle, "restart started") **but `ButtonOk` is still shown**. CK phase 2 then pressed power
  at the box every 1.5 s (briefs 1 -> 80) for 120 s; no "Prescene push C1_HongKong"; the test: "47 not found".

**Cause** (restart.rs state 3 / 4, the OK click): the button down and up were posted 250 ms apart by the clock. The
plugin's own click reads "down" to the game's polls only until the marker behind the up is pumped (load_lock.rs
OURS_DOWN). Right after the death laptop comes up the game's frames are long (the box needed ~6 s after the first
power press), so the down, the up and the marker came through in ONE pump: the laptop's poll never saw the button
down, the click was lost, and restart.rs went idle as if the restart had begun. A first fix that only re-clicked showed
it: clicks 1-6 were all lost (box up 10 s -> 25 s), the 7th worked - the click itself, not the aim, was the problem.

**Fix** (commit 21010fb):
- load_lock.rs `lk_click_down`: the down plus a marker behind it; `lk_click_pumped()` = the game thread pumped it.
- restart.rs state 4: the up waits until the down was pumped (and >= 250 ms; at most 3 s).
- restart.rs new state 5: 1.5 s after the click, `ButtonOk` still shown = click again (up to 30 times); export
  `c47menu_rs_reclicks`.

**Result**: test_saves_respawn 6/6 PASS (was 4/6 in the triage, 0/2 in my first runs).

## 2. test_playthrough_messy

Instrumented the test (kept): every world-item failure logs the per-model wrapper lists at the save and after the
load (wrapper, parent, holder, position, hidden), and "47 gone from the object table" logs the plugin's restart /
death / drown state.

### 2a. World items change count across a load: the test counted HIDDEN wrappers

Evidence, C5_1 step 21 (save after 2 SWAT kills; HKMP5 "13 at the save, 15 after the load"):
- at the save: 11 guns held by living SWAT + 2 lying in C5-1_Lobby at (80, 3, -573) and (-339, 4, -404) (the dead
  SWATs' guns);
- after the load: 11 held + C5-1_Lobby (81, 3, -575) and (-338, 3, -406) visible = the saved two at their saved spots,
  plus (385, 3, -523) and (-135, 3, -359) **hidden** = the two re-killed guards' guns, which fell elsewhere.
- step 24: saved 15 (3 visible + 2 hidden), after the load 16 (3 visible at the saved spots within 3 cm + 3 hidden).

That is saves.rs `witems_restore` working as designed: an unmatched item of the kind is taken out of play with flag
0x400 (not drawn, no pickup; there is no safe way to destroy or move it, see the KNOWN LIMIT above MAX_WITEMS) and the
saved one is made from the template at its saved spot. The hidden wrapper stays in the object table. The test counted
every wrapper, so every load after a kill failed (+1 per re-killed gun), and a save made in a copy that already held
hidden ones failed the other way (triage C1_2 "Uzi 4 -> 1", C1_4 "R93Tactical 3 -> 2").

**Fix (test)**: compare visible items per model (count - hidden), hidden counts in the message. Commit fbfdd44.
Not a mod change: the visible world after the load is the saved one.

### 2b. C5_1: a load that lost 47's inventory, his spot and the dead (triage step 21)

Evidence (triage run): "slow load" 66 s, scenes `pop`, `push c5_1`, `push c5_1_laptop`, `pop`, **`push
optionsscreen`**, `pop`; plugin `checkpoint 0x100` (the replay count did not go up: no WM_CK 1 for this load),
`ck_why 0xe032073` (last reason 0x20 = menu up), `sv_dbg 0x230206` (the living were placed: sv_place_living ran).

**Cause**: CK phase 2 presses the briefing laptop's power (Esc) every 1.5 s while its buttons show. One press came
after the laptop had gone, in the fresh mission, where Esc opens the Options screen. Phase 2 then waited behind it
(menu up). WM_CK 1 was put off (not 47's scene: CK_AT = now + 60 s), the phase gave up, and SV_LOADING went on to
sv_place_living without the replay: 47 at the mission start with an empty inventory (0 items), the dead
alive again, the world items off. (WM_SV 2 already Esc'd a stray Options screen - which is the final `pop` - but by
then the replay had been given up.)

**Fix** (commit 91c5095, checkpoint.rs phase 2): menu up + the new 47 alive behind it + no laptop buttons = Esc every
1.6 s, 3 per load (`c47menu_ck_opt_esc`). Not reproduced in my 2 C5_1 runs (the stray press is a timing race), so the
fix is verified only by reading; the next C5_1 soak that hits it shows `ck_opt_esc` > 0.

### 2c. C1_2: a respawn "restored the wrong state" (new in my run, step 16)

47 was shot dead under fire (the test's "47 died on his own"); the respawn put him 2907 cm from the test's last F5, at
111 hp, with 2 more guards dead. **Cause: the 5-minute autosave** (the test plays Easy, AutosaveMinutes default 5)
was made ~2 s before the death; a respawn loads the NEWEST save, which was that autosave. The mod did the right thing;
the test compared with its own older F5. **Fix (test)**: `[Saves] AutosaveMinutes=0` in the soak's plugin ini.

### 2d. "47 is gone from the object table during kill" (triage C1_4 step 13; my runs C1_4 step 19, C1_2 step 19)

The test now logs the plugin state when 47 vanishes. C1_2 step 19: new scene lines `Pop Scene`, `Push C1_2_Laptop`;
`sv_respawns 0x2630102` (a 2nd respawn, from slot 99), `rs 0x70301` (restart route state 1), `checkpoint 0x1...`
(phase 1), `drown 0x1400` (no drowning). The C1_4 cases were before this logging; their screenshot is C1_4's loading
screen (a reload), so presumably the same. **Cause**: 47 was shot
dead during the kill step, and the step's own held left click landed on the death screen, where a click = Accept =
respawn (death.rs dh_msg; by design). The level went because the respawn was restarting it. **Fix (test)**: a respawn
count that went up during a step = a respawn: the test waits for it and runs the after-load checks (commit 1a4e358).

### 2e. World items: the first 96 wrappers of the object table only

C1_4 step 24 (my run 2): AK47 26 -> 27 visible: the two saved lying AKs in C1-4_Basement_Corridor07 at their spots
plus a third at (145, -298, 3478) - a re-killed guard's gun that the load's restore should have hidden. **Cause**:
saves.rs `witems_now` took the first MAX_WITEMS (96) Item wrappers of the object table as candidates BEFORE testing
for a level parent, counting ROOT-parented inventory items and characters' guns too. C1_4 at that point: 89 wrappers
with a non-ROOT parent (the test's count, run 3) plus 47's 26 inventory items under ROOT = ~115 > 96, so the save and
the restore each saw a table-order-dependent subset of the lying items. **Fix** (commit 02d83cd): every wrapper is
tested (character groups collected once), only level items count against the cap; `c47menu_sv_items_over` = lying
items past the cap (0 in every run since).

### 2e'. Guns in characters' hands were counted as world items (test)

C1_2 step 24 (run 3, the triage's "Uzi 4 -> 1" again): at the save the lying Uzi in C1-4_RoadOutside08 (4854, 3,
-3864) plus three held by BlueLotusMember SE2 / SE3 / SE4 (alerted by the SE1 kill just before the F5); after the load
the lying one at (4856, 3, -3866) and the three guards' guns holstered (no wrapper). C1_4 step 22: Beretta92 2 -> 1,
the same with AsianBodyguard_YoungLobby4. The world is right; the difference is the guards' alert state (drawn guns),
which the saves restore by script state name only. **Fix (test)**: guns with a character (or 47) as parent are not
world items; a difference is logged as a note (commit 4021d60). Open (not a world-item bug): an alerted guard comes
back from a load with his gun holstered.

### 2f. C5_1: a load that replayed onto the OLD level (my run 2, step 21)

"done in 6.1 s" (normal 9-14 s), ck_why 0x260103 (reasons 1 = no 47, 2 = 47 at the old address), then 47 at the
mission start (6417 cm off), the two dead SWAT bodies in `Being.Respawn`, 10 of 32 living off their spots. **Cause**:
during the QuitLevel restart hero() read no 47 for a moment while the old level was still up, which set CK_HERO_GONE;
the old 47 then came back at the old address and counted as the fresh one (soak bug A's rule), so WM_CK 1 replayed
onto the old level and the fresh mission ran with nothing restored. **Fix** (commit 1a4e358, checkpoint.rs new_hero):
a 47 at the old address counts as the fresh one only once a scene has been pushed since the load started (airport.rs
am_seq; every restart route pushes the mission scene). `c47menu_ck_same_wait` counts the refusals.

### 2g. C5_1 "item in hand: saved 'PianoWire', in hand '?'" (test)

Every C5_1 load from a save with an item in hand. '?' = hero +0x4c is a wrapper without a model pointer: in C5_1 that
slot holds the level start's "OutLine" object and the item in hand is a child of its parent, the "Hero" group - the
rule checkpoint.rs `held_wrapper` already uses. The test read +0x4c only. **Fix (test)**: the same rule (commit ed53f10).

### 2h. Still open

- C1_4 respawn (run 2 step 21): Beretta92 2 -> 0: one held by the alerted AsianBodyguard_YoungLobby4 (2e'), one lying
  in C1-4_Lobby at (-2027, 304, 1271) that did not come back - before the cap fix (2e), probably that. Not re-checked.
- The C5_1 drag check ("dragged body rests on the floor ... moving 11.9 cm in 3 s") from the triage came back in run 4
  (step 17, 14.6 cm in 3 s). Not analysed.
- C5_1 run 4 step 21: "47 spot 501 cm from saved spot" after a load that finished in 5.9 s (ck_why 0x240103). Not
  analysed: 47 placed then moved, or placed wrong. Log: scratchpad messy4_C5_1.log / soak4_C5_1.
- C5_1 run 4 step 24: "no phantom item in hand: 47 holds PullWeapon" 1.0 s after load - the 2g walk accepted a
  non-Item child of the Hero group; commit 7a999c7 limits it to Item wrappers. Not re-run.
- Guards' drawn guns: a guard holding his gun at save holds none after the load (C1_2 Uzi 2-4 -> 0, C1_4 Beretta 5 -> 0).
  The test now only logs this. Whether the restore should give the gun back in hand is a design call.

## Results

- test_saves_respawn: 6/6 PASS with the fix (plus a 7th PASS). Before: 2/2 reproduced the stall.
- test_playthrough_messy, seed 47, last run (asi with all fixes): C1_2 PASS (10 loads: 8 F9, 2 respawn), C1_4 PASS,
  C5_1 FAIL (3: drag check, 47 501 cm off at step 21, PullWeapon read - see 2h). So 2/3 levels, not 3/3.
- tools/tests/test_saves*.py, all once: PASS for all but three. FAIL test_saves_all_levels (only C2_2: 47 at health 0,
  20 m away before F9 - the test's walk drowned him; C4_3 SKIP as known), test_saves_c1_4 ("Lei Ling on her way to the
  ladder" 443 cm > 300 from saved spot), test_saves_load_theme (music-preview/Main/Main.wav missing in this worktree
  build - environment). None touch the code changed here. Reruns: test_saves_c1_4 PASS; test_saves_all_levels --levels C2_2 FAIL again the
  same way (health 150 at save, 0 and 22 m away after the test's move, before F9 - the test's walk kills 47 in C2_2;
  test-side, not a load bug).
