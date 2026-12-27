# knife-aim: the knife stab as a modern melee (owner 12-23) - session notes, newest first

## 2026-12-23: walk while stabbing + camera-aimed stab (branch knife-aim)

Owner: "while the stabbing animation is playing, I can still walk around ... the attack is directed where my mouse is
aiming ... start facing one way, turn to keep looking at a guard, and because my cursor is on him, he gets stabbed."

### How C47 stabs (HitmanDlc, read from the decompile + disassembly)
- **player vfunc 0x8a8 = 0xfde8750 (item)**, the fire button with a knife:
  - `vfunc 0x8c4(&(0,0,-70), &(30,40,70))` (0xfde74f0) = the nearest living character in a box 70 cm in front of 47
    (half sizes 30 / 40 / 70 cm, 47's local axes), returned as a ref (resolve: 0xfe06a10, fastcall ecx = ref).
  - Found, its name not "Carrot_Dummy" and `|victim vfunc 0x2c4(47's ref)| > [0xfeca8d0]` (unaware): the
    **Cut_Throat takedown** (handle +0x2e41, `vfunc 0x534` = full body, unlock callback 0xfdf2220 -> vfunc 0x8a4 at
    frame 30, ProjectileHit sent at once, the victim moved to 47 by its vfunc 0x5a0).
  - Otherwise a frame window of **"Stabbing"** (handle +0x2e29, frames 0..217, 29 bones) through
    `vfunc 0x52c(clip, 1, f64 from, f64 to, f64 0, f64 1.0)` (0xfdb81a0, ret 0x28; returns the clip's TRACK):
    no target: [h+0x2e99] % 3 -> 49-72 / 75-100 / 100-129; a target in front (dot test 0xfe76d90 vs [0xfec97f0]):
    0-27 / 27-49 (from behind) or the three above + 129-180. Then `0xfdb2800(frame, 0xfdf2210, item)` with ecx =
    that track (events live on the track, +0x3c) at the blade frame: 57 / 83 / 108 / 8 / 35 / 137.
  - It sets 47's busy bit 0x8000000 (+0x3034): that bit is what stops his walking.
- **0xfdf2210 = `mov eax,[ecx]; jmp [eax+0x8a0]`** -> **vfunc 0x8a0 = 0xfde83b0, the blade test** (4 stack args from the event call: ret 0x10, test_signatures),
  called every frame from the blade frame (0xfdb2800 = repeat event, 0xfdb2740 = one-shot): 47's hand bone (+0x73d)
  world position (vfunc 0x70c + 0x1d0) -> scene query (0x3d8, half size 5, mask 0x200000) -> every living character
  (vfunc 0x324(0x200027)) whose geometry the hand point is in gets ProjectileHit. It clears the busy bit when it hit or
  the swing is over. So **the hit is decided where the blade is when it lands** - stock already.
- Clips carry only the bones they animate (record +0x68 NrLinks, bone table): C47's `Ub_*` clips (reloads,
  `Ub_Stab_Injektion`: Spine, Spine1, Neck, Head, both arms + fingers = 18) play over the walk; "Stabbing" has all 29,
  so it plays full body. A second clip started on 47 (e.g. a pickup) replaces a playing one and flushes its callbacks
  (c47turn garrote notes: 0xfdb26b0 <- 0xfdb5536).

### What changed
- `tools/anm_crouch_port.py` OWN_UPPER: **RR_Stab_UB** = Stabbing's own keys re-encoded on those 18 bones, frames kept
  (0..217), in every mission level (build_mod own_clips; the installer's crouch step uses the same tool).
- `plugins/c47menu/src/knife_aim.rs` ([Knife] WalkStab=1, AimStab=1):
  - wrapper on 0x8a8 (chains to takedown.rs' knife wrapper when that is on); wrapper on 0x52c swaps the Stabbing
    handle for RR_Stab_UB only while 0x8a8 runs for 47; after 0x8a8 the busy bit is cleared (legs keep walking);
    wrapper on 0x8a0 sets the bit around the engine's own blade test and ends the stab when the engine clears it
    (or at the window's end + 0.1 s). No second stab while one plays. The takedown stays full body.
  - AimStab: at the start 47 is turned (vfunc 0x5a0, own position) to the camera's heading (c47turn_cam[7]); while
    the stab plays c47turn turns his body to the camera at once (camera.rs menu_stab: HeadFollow off for it).
  - export c47menu_knife_aim (see the module) for tests and c47turn.
- `plugins/c47turn/src/camera.rs`: menu_stab() - one condition in follow_input.
- `plugins/c47menu/src/takedown.rs`: td_knife_hooked() (one line, so knife_aim can chain).

### Findings while testing (test_knife_aim.py, C1_2)
- **vfunc 0x8a0 pops 16 bytes** (ret 0x10: 4 args from the track's event call) though the decompile shows none: the first
  wrapper declared 0 and crashed the game on the first blade test (test_signatures caught it).
- **A swing at nobody never sets the busy bit** (only the target branches do): stock, 47 already isn't "busy" then, yet
  the full-body clip holds his legs still. So the upper-body stab is marked active on the swap alone.
- **The blade test returns 1 when it hit OR when the swing is over** (fStack_24 test at its end): not a hit counter.
- **Reach:** FK of Stabbing vs RR_Stab_UB (right hand, cm forward of Ground): frame 35 97 vs 28, 60 82 vs 47, 108 13 vs
  -39 (behind), 137 48 vs 0 - the full clip's hips and legs lunge. A guard 70 cm out (test_knife_damage's distance)
  was missed by the upper-body stab. Fix: during the engine's blade test only, its hand point (47's vfunc 0x1d0, the
  test's one call on 47 at 0xfde83fa) moves ReachCm (30) along his facing; a scene ray from his chest (100 cm up),
  ARM_CM 60 + ReachCm long, shortens it to (wall distance - 60), so it never passes a wall. Other characters' 0x1d0
  are their own vtables' (only VT_PLAYER is wrapped).
- **Reach calibration** (scratch reach_probe.py, C1_2, 47 placed facing a standing guard from +z, one stab per try; hits /
  tries, stabs that did not start left out): ReachCm 0: 50 cm 3/3, 65 cm 1/3, 80 / 95 cm 0/3. ReachCm 30: 65 cm 3/3,
  80 cm 2/3, 95 cm 1/3. ReachCm 60: 65 cm 0/3 (the 5 cm query point lands behind his middle). So the shift moves the
  engine's own query point; 30 is the default. Windows 27-49 (the quick stab, the hand only 33 cm out) and 100-129 (a
  high stab at head height) seldom hit past 50 cm whatever the shift. Stock (full body) the lunge also stepped 47 forward.
- Test pitfall: posting WM_ACTIVATEAPP / WM_ACTIVATE (the tests' "activate" before a click) makes the game drop held
  keys: hold W AFTER the click, or the walk never starts (state word without bit 1).
- Run 8 (DIST 60 cm): B missed in window 75-100 (16 blade tests with the 30 cm shift); B2 (100-129) and C passed.
  Run 9 (50 cm): B (75-100) AND B2 (100-129) missed. The windows come in the same order each run (A 49-72, B 75-100,
  B2 100-129, C 49-72), so this is the clip's hand path, not luck.
- **Blade sweep (replaces the fixed shift):** each blade test (one per frame, blade frame -> window end) now queries at a
  point on 47's facing line at chest height (100 cm), stepping 30, 45, 60, 75, 90 cm (NEAR_CM, STEP_CM, up to
  ARM_CM 60 + ReachCm 30), cut 5 cm short of a wall ray. A guard under the aim inside 90 cm is hit in every window;
  one 75 deg off the line is not. Export [16] = the last sweep distance, [17] = swept blade tests.
  Run 10 (60 cm, point at 47's 0x190 spot + 100 cm up): B and B2 still missed. Disassembly of 0xfde83b0: 0x70c(bone,
  M, P) -> 0x1d0(M, P) -> scene query 0x3d8(M, P, half {5,5,5}, 2, 0x200000, 1): the box is centred on P (the point
  overridden), so the order is right; suspect the height (0x190's spot may not be the feet). Now the point keeps the
  engine hand's own height and only its x/z go onto the facing line; the wall ray runs at that height. Export [18] =
  the hand's height over 47's spot, [19] = its distance in front (to settle the frame).
  Run 11: **47's 0x190 spot is at his hips** (the hand reads +51 / +31 / -10 cm over it), so run 10's +100 point was
  over the guard's head. The wall ray (throw_any mask 2) also hit the guard himself and cut the sweep to nothing:
  now first_hit_mask(.., 5), the camera's walls-only mask. Run 12: 16 sweeps 30..90 cm at the hand's +51 in window
  75-100, still no hit (B2 hit at +2). Now each distance is asked at spot +5 and +30 (SWEEP_Y). NOT yet run (freeze
  04:30-08:00).
- run_all batch 12-23 03:30: test_holster_knife TIMEOUT after 900 s, all of it waiting for the slot gate (not run).
- Walk during the stab measured: 150 cm in the first 0.7 s (W alone: 158 cm).

- **Review 12-23 (Antigravity, via the coordinator): stale stab across a load.** Confirmed: active() and c47turn's
  menu_stab() checked only now < end, and game time restarts on a load / restart, so F9 at t = 48 s mid-stab left the
  stab "active" for ~50 s of the new mission (HeadFollow off, and a new hero at the old address refused). Fix: export
  [20] = the stab's start; both sides need start <= now < end; active() clears the state (finish) when it fails;
  ka_hit passes through unless active(). The RR_Stab_UB handle cache (per hero pointer) is dropped too - a new level can
  reuse the address with another clip table; find_clip runs per stab. Test: test_knife_aim case D writes that state by
  hand (c47menu_knife_hero test setter for KA_HERO) and checks HeadFollow turns 47 (camera +120) and the next stab plays.
  NOT yet run (freeze 04:30-08:00).

- **12-23 08:00-14:30, B (aim on a guard 75 deg off the body) still the one red case:**
  - Run 13 (sweep at hip +5/+30): A, B2, C, D pass; B misses. Height probe (scratch height_probe.py, a fixed point
    60 cm ahead at -60..+120): hits / misses followed the swing WINDOW (every miss was 100-129), not the height ->
    moving the engine's box point (0x1d0 output) likely does nothing. Disasm: per candidate the engine reads the
    victim's own bone and calls the candidate's +0x14 test with no point; the box query 0x3d8(M, P, half 5) picks them.
  - So the 0x1d0 wrapper and the sweep are GONE. Instead **aim_hit**: at the first blade test, if the engine hit
    nobody, the nearest living character on 47's facing line (10 .. 60 + ReachCm ahead, <= SIDE_CM 35 off, UP_CM)
    with no wall (first_hit_mask 5, chest height) gets the engine's knife ProjectileHit with hit info at his torso
    (badass.rs op 2's block, TLO message handler 0x0fdf34d0 - already in test_signatures; knives::held_knife_ref
    made pub(crate)); ka_hit then returns 1 (ends the swing's tests: no double hit).
  - Candidate positions must be vfunc 0x190 (world): the group's +8 is parent-space (run 16/18: nobody found).
  - Run 19: B2's guard seen 60 cm ahead, 1 cm off the line, yet refused -> the height check (UP_CM 80) between 47's
    0x190 spot and the guard's 0x190 spot. UP_CM now 200 and export [25] logs that height. Run 20 was running at the
    reboot notice. **Run 20:** the aimed hit WORKS - B2's guard killed by it (aimed hits 1, dead), height gap -113 cm
    (47's 0x190 spot is ~113 cm over a guard's). B still red: its guard 71 cm out, but the logged 'nearest' was another
    character (60 cm, 59 off the line), so the reason SE2 was not taken is unknown. Diagnostic [22..25] now logs the
    character closest to the facing line within 150 cm ahead instead. Re-run test_knife_aim first.
  - Export now 26 entries: [16] last aimed-hit distance, [17] aimed hits, [18] nobody on the line, [19] wall refused,
    [21] characters looked at, [22..25] the nearest one's flat distance / along / off / height.
- Resume: run test_knife_aim (one game test at a time - PC memory). Green -> mutate.py test_knife_aim, then
  run_all knife_aim knife_damage takedown_garrote_coop knife_idle_kill holster_knife signatures; one manual check that D
  fails with the old `now < end` checks; then report to the coordinator.

- **12-23 evening (after the reboot; main 40e2d8a0 merged, lib.rs conflict = two adjacent init lines, both kept):**
  - Run 21-24 diagnostics: in the snapped cases (B, C) nobody was 'ahead': after face_camera's 0x5a0 turn, 47's
    0x190 spot is not where he stands (now his world feet +0x8e8, as headless obj_pos), AND c47turn's camera heading
    read at the blade frame was the pre-turn body heading + ~180 deg (B -13 instead of +90, C 178 instead of +75).
    Not c47turn's JUMP rule (its counter did not move at the snap; an edit there changed nothing and was reverted).
  - So aim_hit aims by KA_SNAP_H = the camera heading face_camera turned him to, when it turned him (>= 2 deg); with
    no turn, the live camera heading (B2: the camera turned onto the guard after the start). Limitation: after a
    start turn, turning the camera DURING the stab does not re-aim the aimed hit (follow-up: find why c47turn's CH is
    off after the 0x5a0 turn; the visible camera did not seem to jump - not checked by eye).
  - **test_knife_aim PASS** (direct run 28: A 150 cm, B killed by aim_hit 71 cm / 2 off, B2 hit, C 25 along / 54 off
    -> no hit, D pass). **mutate.py: proven** (WalkStab=0 -> A, D red; AimStab=0 -> C red). B alone stays green with
    AimStab=0 (the engine's own target box catches that guard), so C is what proves the aim.
  - run_all knife_aim knife_damage takedown_garrote_coop knife_idle_kill holster_knife signatures: 6 of 6 passed (20:54).

### Open / not done
- CinematicCursor mode (mouse cursor free on screen): the stab follows the camera heading, not the cursor point.
