# a3-redfix (2026-12-24 evening): the red tests of the 23f8002a full run that came to account 3

Branch a3-redfix from swarm-next 41579038, worktree C47-wt/a3-slot2 with its own test install (worktree_setup.py).
Game runs: two lanes (a3-scratch/lane.py: one game at a time per lane, C47_ALONE=0, no laptop). Newest first per item.

## 1. C5_1 elevator door (game fault, fixed) - a14281ca
- Cause: elevator.rs c5_doors set DOOR_HERO before it had found any car room or door, so a look made before the
  elevator's records exist was never repeated for that 47 (full run: slide time stayed 0.78 on the busy PC).
- Fix: done for a 47 once a car door was found, or after 15 looks 2 s apart (other levels have no such rooms: at most
  15 extra table scans in the first 30 s of a mission). c47menu_elev grew to 15 entries: [14] = looks by this 47.
- Test switches (env): C47MENU_DOOR_EARLY=1 = each 47's first look sees nothing; C47MENU_DOOR_ONCE=1 = the old way.
  test_c5_1_elevator_door always runs with DOOR_EARLY and needs >= 2 looks; MUTATE = DOOR_ONCE.
- Proof: fixed PASS (0.35, 2 looks); DOOR_ONCE FAIL (0.78, 1 look); --stock 0.78 as expected. Build, lint, units,
  test_vprot_writes clean.

## 2. test_saves_special_bodies: the drag after the load (test fault at one spot; nothing in saves.rs) - f9eb0491
Probe tools/scratch/special_bodies_drag_probe.py (the test's own set-up, then measurements), 2 runs (the second with
the drag let go before F5):
- At the test's drag spot (body +70 cm x, walk back) 47 walked back 30 cm and 1 cm in 3 s WITHOUT dragging anything:
  something is behind him there. Dragging from that spot: 47 0-9 cm, the body jiggles 13-74 cm (the test's 14-22 cm).
- Same body from -x / +z: 47 311-321 cm in 3 s, body 63-187 cm. From -z: blocked too (47 0 cm).
- The stripped body (lying at F5) over 12 s: 47 1118 cm, body 925-1007 cm. A body killed after the load: normal.
- With or without a drag going on at the F5: the same. A player would not notice anything.
- Test fix: the retries drag from -x, +z, -z instead of other walking keys on the same spot. 2 runs PASS (first try 39
  and 22 cm, then 189 and 103 cm).

## 3. test_swat_walkie, test_kitchen_doors (test faults; both features work) - 7008a8b5, 70198bf7
- swat_walkie: the lines were requested and played but no subtitle key was looked up in the muted test game. Now the
  engine's "OneLiner: <key>" lines are judged (as test_intro_lines). PASS: 1S / 2S / 3S at 0.0 / 6.3 / 13.3 s after
  the go code, a SWAT man moves 2.3 s after it, 0 script errors.
- kitchen_doors: the first probe (Lei's script sends "OpenDoor" for 47) moved no door with or without the fix. Then
  "walk up and press action" from 1.2 m reached no door either (action works from ~35 cm; GetObjectPos is the pivot).
  Now 47 tries each side at points along the wall (up to 60 cm either way), walks up until he gets no closer, presses
  action; the first try that opens the door or gets a refusal counts. --stock: 0 of 3 opened, 3 ProtectDoorOpen +
  3 "Locked" (the probe reaches the protection); fixed: 3 of 3 opened 0.1 s after the press. kitchen_doors_open stays.

## 4. Test-side fixes - f90f16ba, 8e91a86b, c835ec44, a609726f
- test_run_all_reruns: LOG_OK for run_all's own "could not run on the laptop" summary line (red / green shown with
  run_all.log_denied on the real output).
- test_playthrough_messy: REMOTE_TIMEOUT = 900 (laptop limit 870 s; 270 s cut C1_2 at step 9).
- test_playthrough_messy C1_2 step 24, health 129 after the load, saved [132, 126]: the two values are the snapshots
  just before and after the F5; three guards had Uzis out and 47 was hit while it saved (132 -> 129 -> 126). Test
  tolerance, not a fault: a value between the two now passes; above the highest, or below the lowest when not under
  fire, still fails (checked offline: 129 / 132 / 126 pass, 133 / 120 fail).
- test_soft_shadows: the shared scripts/c47gfx_textures.log (CREATE_ALWAYS, rewritten by test_texrep /
  test_squid_head games beside it) is shown, not judged; the plugin's own count is. 3 runs: 2 PASS, 1 FAIL on the
  OTHER part-A check (rest of the frame 0.540 vs 0.017-0.029 in the others, HUD 1.19 < 3x): a separate rare flake.

## 5. test_game_over golden (no code change)
The full run looked for the golden in the main checkout (run_all.py:89 sets C47_GOLDENS there for worktree runs);
game_over's golden exists only in the coordinator's worktree's own goldens\PC47\game_over. Its newest picture there
scores 0.0 against that golden. Fix: copy load_selected.png + .json into the main checkout's goldens (coordinator).

## Also run on this install (one slot, all PASS)
newgame, pad_game, pad_mission, borderless_clip, markers, profiles (the a3-frame / a3-units tests never run before).

## test_game_clock (a3-f9proof's, first run ever): FAIL - one real finding, and the test's own controls do not work yet
Log a3-scratch/lanes/A4_6_test_game_clock.log. The clock plugins read (HitmanDlc system object +0x37c5, f64; c47turn
game_time / hero_gen) per phase, C1_1:
- **The Esc pause hub restarts it**: opening the hub 13.500 -> 0.000, closing it 3.133 -> 0.167 (two drops > 0.5 s per
  pause, time scale 1.00). After the pause the mission's clock goes on from ~0, not from 13.5.
  hero_gen() counts a drop > 0.5 s as a new 47 (lib.rs:1004), and its callers (c47turn camera.rs:139, feet.rs:125,
  lib.rs:364) most likely do not tick while the hub is up: they would see 13.5 -> ~0.2 = a "load" after every pause
  (the F3 camera starts behind 47 again, FootStance forgets its feet, the steady-turn stub drops its feet box).
  npc_collide reset twice in judged phases (the two pause drops). Other code reads the same clock and treats it going
  back as a load (badass.rs:131 kill window, coin.rs:66 / :189, rating.rs f8605b8a, knife_aim, jump, ...).
  NOT shown yet: that a plugin really reacts after a pause (a camera / feet / rating export read across a pause would).
  Bullet time, Second Wind and the death camera: no drop.
- The test's controls failed, so it is not usable as a gate yet: "F9 load finished" FAIL (213 s, no drop seen),
  "F11 F11 pushed the level" FAIL, fast forward (middle mouse held) never raised the time scale (1.00), the intro cut
  sequence was not seen running (frames 504 -> 504). These are test-side steps to fix before its verdicts count.
