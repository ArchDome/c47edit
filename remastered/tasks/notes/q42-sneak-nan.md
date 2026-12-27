# Q42: 47's position turns NaN on sneak (Space) (branch q42-sneak-nan, 2026-12-22)

## Outcome
- **Cause (proven in the game):** c47turn `[Turn] StayDown` copied 47's whole sneak idle slot (+0x1001, 0xa4 bytes) over his
  Std_Pose slot (+0xae1) as soon as the sneak bit was set. Only that slot's first dword (the clip handle) is ever set up:
  the set-up never runs its step analysis (hero vfunc 0x80c) on an idle slot. The other 0xa0 bytes are leftover heap
  memory. Std_Pose is also the slot the engine plays during a **run-stop slide** (after W + run are let go he still moves
  ~19 cm a frame for ~15 frames, state 0x10100). The position step (HitmanDlc 0xfde3120) scales the move by that slot's
  step length (+0x34 / +0x3c, the larger one) before it builds the box over the two foot links, so the garbage went
  straight into 47's x / z.
- **Not the standing turn.** The C1_3 bot's stuck check calls `cruise(False)`, which lets go of W + run, and presses
  Space in the same frame. So Space landed in the run-stop slide. The long turn before it was the bot's face loop
  (HeadFollow body turns), and that is why it looked related. Turning on the spot then Space is fine before and after
  the fix (test part "turn": drift 0.00 cm, no NaN).
- **Fix** (plugins/c47turn/src/lib.rs head_fix): while sneaking, the Std_Pose slot keeps its own analysed data (STD_SAVE,
  copied at the clip lookup) and only its handle becomes the sneak / crouch idle's, the same way the turn slots already
  get it. Test switch `[Turn] StayDownSlot` (missing = 1; 0 = the old whole-slot copy, for tests/mutate.py).
- **Test:** `tools/tests/test_sneak_stop.py` (C1_3, unported, shipped inis): reference run-stop slide; turn round; run
  back and let go with Space; then a standing mouse turn with Space. MUTATE: StayDownSlot=0 and StayDown=0 both red.

## Evidence
- Slot dumps (scratch `tools/scratch/q42_sneak_slide.py`; C1_3, c47turn + c47menu):
  - Std_Pose +0xae1: speed +0x1c 0, frames +0x24 1, step lengths 33.65 / 33.65.
  - Sneak_Ambient +0x1001, level loaded straight (DefaultScene): speed 7.06e-304, frames 16711680 (0x00ff0000), step
    lengths 7.06e-304.
  - Sneak_Ambient +0x1001, level reached through the menus + briefing laptop (walklib.start_game, as the bot does):
    speed 7.4e168, frames 1560234339, step lengths 2.7e101 / 7.4e168. The raw bytes look like BGRA texture pixels.
- Run 1 s, let go + Space in the same frame, through the menus: frame 1 (-5397.8, -3.8, -242.6) with the slot playing
  Sneak_Ambient. Frame 2 (nan, -3.8, nan), y kept, then y falls (state 0x52100 = falling). This is the bot's exact
  signature (two jumpy frames, then x / z NaN, y kept, later all NaN). With the fix: finite every frame, and the slide is
  the same frame by frame as with StayDown=0 (f7 (-5363.2, -6.5, -355.8) in both).
- Through DefaultScene the old copy gives no NaN (tiny garbage). The slide stopped and reversed in the probe: f7 at
  z -317.6 against -355.8 with the fix. test_sneak_stop's slot-data check is what goes red there (39 of 39 sneaking
  frames carry frames 16711680 / step 7e-304; fix: 39 of 39 Std_Pose's own).
- StayDown still works: reloading while sneaking (C1_2, shotgun), the slot +0x945 plays Sneak_Ambient for all sampled
  frames with the fix and with the old copy (Std_Pose with StayDown=0). The pose read as test_crouch_turn does (head bone
  above the lower toe) is identical, number for number, for fix and old copy: 99.4 before, 100.1-106.6 during. Not
  checked by eye: the pose array doesn't show the stand-up even with StayDown=0 (as test_crouch_turn's docstring notes),
  and the over-the-shoulder screenshot shows only the head.
- Ruled out on the way: 20 s of pure camera spin (HeadFollow body turn, 20-400 px a frame, C1_3): no drift, no NaN.

## Results
- `python tests/test_sneak_stop.py`: PASS. Slide 66.6 cm reference, 86.5 cm with Space (130 %, min 60 %); sneaking
  frames 39, all with the sneak idle's handle and Std_Pose's own data; turn 98 deg, drift 0.00 cm (max 5).
- `python tests/mutate.py sneak_stop`: baseline PASS; StayDownSlot=0 red (verdict); StayDown=0 red (verdict).
- `tools/lint_plugins.py`: clean. `tools/tests/lint_tests.py`: 404 tests, 0 unexplained findings.
- Related tests: `C47_REMOTE=0 C47_SLOTS=1 C47_LOW_PRIO=1 python tests/run_all.py crouch sneak_stop steady_turn mouse_turn strafe walk_directions walk_feet contracts_walk sprint side_step head_follow unlocked_move free_look` -> "20 of 20 passed in 2020 s" (sprint_modifier FLAKY: the first try timed out waiting ~840 s for another session's game slot, passed when re-run alone).

## Open / follow-ups (not fixed here)
- **Running zig-zag with free look (seen in the trace, C1_3, scene probe):** while 47 runs and the bot steers with the
  mouse, his heading swings +-20-30 deg every frame (turn bits 0x20 / 0x40 alternating from camera.rs follow_input, the
  "moving: follow at once" branch) and his position zig-zags 40-60 cm a frame (run speed is ~19). The first running frame
  after the 20 s standing turn jumped 124 cm: the steady-turn stub held x / z while the engine's own position moved on.
  This is likely the "jitter before Space" the bot saw, and a player could see it too. It needs its own look (camera.rs
  follow gain / a frame of lag in HH_OFFS).
- The play-through bot no longer takes the 17:05 path from this session's runs: it splits at 19.3 s against the logs'
  19.4 s with the same plugins and walklib (the bot enters the level through screenshot-checked menu clicks). The
  `--menu` probe above reproduces the NaN in a few seconds of game time instead.
- Other slots that only have a handle set up: if any other code copies a whole idle slot, it has the same problem. In
  c47turn this was the only one: the turn slots get STD_SAVE + a handle, and the move slots get RUN_SAVE stock data.
