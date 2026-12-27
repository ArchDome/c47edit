# C5_1 soak: "living where saved" and "dragged body rests" (2026-12-21)

The real C5_1 soak (`python tests/test_playthrough_messy.py --levels C5_1`) failed two checks after the
saves-c5_1-load.md fix. One is a real saves bug (fixed in saves.rs), the rest were the test's readings.

## Step 24 "8 of 31 living characters over 2 m from their saved spot"
Probe: `tools/scratch/c51_living_probe.py` (one game: F5 at game time T, the level's own course for 25 s = the
no-load control, then F9 and every 0.25 s during the load and 25 s after it; every character, the k-th of a name
keyed `name@k`, group AND world position, skeleton, script state).

1. **REAL BUG (saves.rs sv_place_living): characters that share a group name all went to ONE saved spot.** C5_1 has
   three "Madman - C112 - 1" (two Maddog patients and the basement CellGuy, script CellGuy.DoTheWalk) and two
   "Madman - C112 - 1#0". The placement took, for every character, the FIRST saved entry of its name - spot, state
   and members. After a load all three C112 patients stood on one spot (17-56 m from their own), the CellGuy
   pulled up out of the basement. A player sees patients appear stacked / vanish from where they were. The same
   applied to every level with shared names (C4_1's 23 "ColumbianSoldier_01" crew).
   Object-table order is not a stable identity either: the probe saw the CellGuy 3rd of the name at the save and 2nd
   after the load. Fix: `live_map` - each saved entry gets ONE character: same name + same script class (the saved
   state's "Class." prefix), then same name alive, then any (members' references still need a target); in table
   order within a round. Export `c47menu_sv_shared_live` (shared entries | matched by class << 8 | unmatched << 16;
   C5_1: 0x505). After the fix: every C5_1 character within 1 m of its saved spot at the load's end (paired by name),
   at T = 63 s and T = 158 s; the three C112 patients 10 / 1 / 15 cm.
2. **Test reading: a dict of characters by name.** tc.chars keeps one character per name; which one follows the
   table order, which a load can change. "CIA_Agent_Madman 2323 cm" was the real agent against his scriptless double
   at (0, 0, 0) (2313 cm = the agent's distance from the origin). Now `walk_snap` lists every character and
   `pair_walkers` pairs same-name characters one-to-one, nearest first (stacked ones still fail).
3. **Test reading: the group position.** +0x44 -> +8 is in the group's parent frame; SP_North read 27 m away and back
   in the NO-load control too. Now the world position (vfunc 0x190, what the save stores and places with), all
   characters in one game-thread call (`world_spots`). LIGHT runs keep the group position.
4. **Test timing.** The living were read 1.5 s after the load was done. Running patients (Maddog.RunAround) cover
   2-3.3 m in 1.5 s in the no-load control as well, and the orderlies resume their rounds. They are now read the
   moment the load is done (they are placed by then), same 2 m / 75 % limits.
- Seen once in 4 runs, not fixed: SP_BathRoom placed at the saved spot upstairs (y 500) was on the ground floor
  below 0.33 s later (y 15); his fresh-level copy was downstairs. Looks like the engine snapping him back to the
  floor his path / room membership still says. Not in the soak's failure; worth a look if it shows again.

## Step 17 "dragged body ... moving 13.1 cm in 3 s"
Not saves (that body was killed and dragged after the last load). Probe `tools/scratch/c51_drag_probe.py` (engine
kill, drag 2.5 s, let go, every 0.5 s for 30 s; NOPLUG=1 = no c47menu): a body let go on the porch settles for up to
~9-12 s - plugin: 11.5 cm at 4-7 s, 2.4 cm at 6-9 s, 0.1 cm from 9 s, ragdoll asleep ~21 s; NO plugin: 15.8 cm at
4-7 s, 0.1-0.5 cm at 9-12 s. The engine's own ragdoll coming to rest. The check now looks 10-13 s after the let-go
(`DRAG_SETTLE`), same 10 cm limit. (The probe's first runs died in the drag call: blind Escs had opened the Options
screen in the mission - it now asks the plugin whether an intro is up, like the soak.)

## Test mutations
`MUTATE = [("const", "SV_SKIP_LOADS", 1), ("const", "DRAG_SETTLE", 0.0)]`; run with
`C47_SOAK_LEVELS=C5_1 python tests/mutate.py playthrough_messy --no-baseline` (mutate passes no argv; the env var
picks the level).

## Runs (aa5aec0 + this note)
- Both sabotages red for the right check (mutate.py: "proven"): SV_SKIP_LOADS 1 -> "living where saved: 16 of 36";
  DRAG_SETTLE 0 -> "dragged body ... moving 26.4 cm in 3 s".
- test_saves_c5_1_load, test_saves_respawn, test_saves_f9_early: PASS.
- C5_1 soak (seed 47) with the fix, 7 runs: 4 PASS (0 failed checks; steps 17 and 24 passed in all 7). Two other failures seen (outside the two checks; see below for why they look unrelated):
  - **step 21 F9 (2 runs): 47 back near the level start (5, -51, -6620), the two SWAT bodies dead but in script
    state Being.Respawn, HUD "Professional".** ck_why 0x210103 in both (phase 2 saw only "no 47" / "old 47", never
    the laptop or a cutscene); passing loads show 0x..4053 / 0x..2073 (the cutscene, 64, seen and waited out). Looks
    like checkpoint.rs phase 2 running the replay before the fresh level's own start (intro / TeamCtrl respawn of the
    SWAT dead) - its "47 alive and steady for 1 s" is wall-clock, and a lockstep game under load gets few or many
    frames in that second. checkpoint.rs untouched here; the original plugin passed step 21 in 3 of 3 runs, the
    fixed one in 6 of 8 (7 full runs + the DRAG_SETTLE mutation run), so not conclusive either way. Next: count game time (not only wall time) in that window.
  - step 24 once: "no phantom item in hand: 47 holds PullWeapon" 1.5 s after a load (the gun itself, being
    drawn: draw-tests.md).

## Step 21: the replay ran before the fresh level had started (2026-12-21, second pass)

### Evidence: load trace
checkpoint.rs now keeps a per-load trace (`c47menu_ck_trace`; the soak prints it in each "load wait" note). Each record
reads `event:wall ms since load start/engine game ms/mission frames (CUI_FRAMES)/scene seq/extra`. Every C5_1 load
(4 traced soaks, 12 loads, old wait rule) goes the same way:

    steady:610/0/4931/s9   scene:767/0/4931/s10   why:939/33/4931/s10/10 (laptop)   ...   steady:3610/633/4950
    replay:4626/1733/4983                                                      (tr4 #21, a normal load)

The fresh level's 47 is alive and steady first while the level has not run a frame: game time 0, and the frame count
still the old level's. The briefing laptop comes 150-1050 ms (wall) later. The old rule ("steady for 1000 ms wall")
posted the replay whenever the laptop came after that second:

    steady:1250/0/501/s6   scene:1391/0/501/s7   replay:2375/0/501/s7   step1:2422/0/501/s7   steady:2437/0/501 ...
                                                                       (tr4 #2: replay with 0 game ms, 0 frames)
    steady:658/0/4900/s9   scene:1642/0/4900/s10   replay:1673/0/4900/s10   step1:1783/0/4900   steady:1783/0/4900
                                                                       (tr3 #21: the step-21 load itself)

In those two, WM_CK 1 put itself off (hero_ids_ok: not 47's scene yet) and phase 2 started again, so the runs passed.
When hero_ids_ok already held, step 1 ran at game time 0 and the level's start then undid it: the two failing runs'
ck_why 0x210103 (only "no 47" / "old 47" seen, never the laptop or the cutscene: phase 2 was over before they came), 47
back at the start, the SWAT dead in Being.Respawn. Passing loads show the laptop (16) and cutscene (64) bits.

### Fix (checkpoint.rs phase 2)
The steady window now also needs 1 s of engine game time and 10 mission frames (CUI_FRAMES) since it opened, on top of
the 1 s of wall time; game time going back restarts it. New ck_why bit 128 = waiting for those; `c47menu_ck_run_slow`
counts such loads. A lockstep test is held by the game time; a player at 10 fps by the frames (1 s at 10 fps); at 60
fps it is the same 1 s as before. While the game is paused (window minimised, say) the window does not fill, so the
120 s give-up could come first - unchanged from before for a load that never gets its level running.

### PullWeapon flake (test only)
**Corrected 2026-12-25 (draw-tests.md): not a non-Item object.** It is 47's own gun while it is drawn:
the state group "PullWeapon" is then the item's first child. The vtable rule below could not cure it (pt044 soak 47 had it
again). The plugin names items by the first child too; a wrong save from it was looked for and not seen.
held() took hero +0x4c's model name without checking it is an item; once, 1.5 s after a load, that slot held a
non-Item object whose model is "PullWeapon" (what PullWeapon makes; tasks/notes/disarm-pickup.md). 7a999c7 had limited
the child walk to Item wrappers; the direct read now has the same rule (wrapper vtable = Item, as checkpoint.rs
held_wrapper only counts an item). New check "item in hand reads" (act_holster_swap: the item just taken, not
holstered, reads as itself) so the reading is tested on its own; mutation HELD_VT (another vtable) -> held() reads "?"
for every item -> red there. (The load's "item in hand" check alone could not show it: the save's reading goes "?" too.)

### Runs (fix built: c47menu.asi 870912 bytes)
- C5_1 soak seed 47, 9 runs (soak_fx1-9): 9 PASS, 0 failed checks; 27 loads. In 11 of them the window had its wall
  second at game time 0 and waited (trace "why:.../0/.../80") - each one a replay the old rule would have posted
  before the level ran. Every replay posted with 30-36 mission frames and 1000-1200 game ms in its window.
- Before the fix (same plugin otherwise): 4 traced runs passed but showed the 0-game-ms replay twice (put off by
  hero_ids_ok); earlier 2 of 7 failed at step 21.
- test_checkpoint, test_saves_c5_1_load, test_saves_respawn, test_saves_f9_early: PASS (1 run each, fixed plugin).
- With the held() change and the new check: soak run 10 PASS (step 21 too, "item in hand reads" ok); mutate.py
  `--only 2 --no-baseline` (HELD_VT): red at "item in hand reads: took RubberDuck, held() reads '?'" only - "proven".
  So step 21: 10 of 10 with the fix.
