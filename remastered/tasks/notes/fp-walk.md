# fp-walk (owner feedback after playtests 008/009: first person jitter, third-person walk feet), 2026-12-03

## 2026-12-05: owner (013) "first person jittery while moving, strips of the world appear and reappear when looking
## around; bring back 006; pause third person on ladders; on ladders keep the camera off the rungs"

Rebased on main (4e29997). What changed:
- **Strips = FirstPersonFov (shipped 110 since 008).** cursor_aim.rs ca_frustum widens only RenderOpenGL's glFrustum; the engine
  culls and clips with its own (stock) view before that, so everything outside the stock frustum is missing. Proof (scratch
  fp_shots.py, C1_4 street, 12 frames 30 deg apart): at FirstPersonFov=140, beyond x = W/2 +- (W/2)/1.4 (the stock frustum edge)
  buildings break into floating plank strips and holes; at 110 that band is the outer ~9 % each side - strips flicker in and out
  at the screen edges while turning. 006 had no Fov option. Shipped FirstPersonFov=100 now (the option stays, its ini comment
  warns). A real wider view would need the engine's own camera angle (not found; not attempted).
- **Jitter: shipped 006's camera** - FirstPersonAnchor=0, FirstPersonBack=0, FirstPersonFov=100. Measured with today's code and
  these settings (test_fp_jitter, 165 fps): walking / running eye speed rel sd 0.000 / 0.000, yaw per frame even = identical to
  the 006 build. The price (as in 006): the eye trails 47 by 24-47 cm walking and up to 1 m running (the 007 "face clip when
  sprinting and shooting"). The anchored eye with FirstPersonSmooth=2 (rel sd 0.09 / 0.04, no trailing) stays as the option.
- **Ladders:** new FirstPersonLadderThirdPerson=0 (the third-person switch on ladders, off; pickups keep FirstPersonThirdPerson=1).
  New FirstPersonLadderBack=25: on a ladder (fp3_tick's signal: state bit 0x400 / the guide) the first-person eye eases 25 cm
  back along 47's back (+row0 of hero+0x8c4), not the view, over ~120 ms; export c47menu_ladder_eye. Still no headless way onto a
  REAL ladder (the --guide phase never got a real climb): test_fp_third_person sets the bit itself and checks first person stays,
  the eye moves 18-32 cm back and returns; `--ladder3p` checks the old third-person path.
  Measured: first person stays, export 25.0 cm, eye 27.3 cm in front of 47 -> 2.3 cm (= 25 back) -> back after the bit clears.
  Frames (outside the repo: J:\GameDev\C47-wt\fp-walk-shots): compare_turning.png (new / 006 build / 013 Fov 110),
  sheet_fov140.png (the culling proof, magenta = stock frustum edge), compare_ladder.png (at a wall / bit set / after; vs 006).
- Interactions found by the regression set and fixed: with Anchor=0, FirstPersonBack did nothing (it lived in fp_anchor) - it
  now moves the eye straight back along the view without the anchor; the lean eye needs the anchor (the game's lean slides the
  stock camera ~1 m sideways) - the eye is anchored while a lean is engaged (lean.rs lean_engaged) and until the stock camera is
  back within 5 cm of 47's spot (max 2 s), so leaning works with 006's camera too.
- FirstPersonSmooth=2 (anchor option) now smooths only 47's ground point, from his geometry node [hero+0x44]+8 (moves with his
  average speed every frame and, unlike the stock camera, does not slide with pitch or the game's lean); the forward offset is
  added unfiltered, so turning / looking down act at once. Jitter test with -iFirstPersonAnchor=1: 0.092 / 0.045, turning even.
- Regression set (run_all: fp_jitter, first_person*, fp_back_fov, fp_third_person, lean, pickup_head_follow, free_look,
  cinematic_cursor, walk_feet): all pass except test_lean_wall_shot (already failing on main: KNOWN in the coordinator's last run)
  and test_first_person_run's height check flickering (eye height 1.5 vs 5.9 cm in two identical runs while running backwards:
  the stock camera's height, untouched here; its "ahead" bounds are now 5-60 cm from a third of each phase on).

## PAUSED 2026-12-03 ~22:45 (coordinator: one lane at a time; resumes after the SAVE lane's gate)
Where it stopped:
- DONE + measured in game: the first-person fix (FirstPersonSmooth=2 camera follow, section 1): test_fp_jitter passes with it,
  fails on 007 / 008 / 009. Third-person walk: no plugin regression found (section 3); the cause is the stock walk clips.
- NOT DONE: the regression set on this branch was stopped before it finished (it had just synced to the laptop). To resume, in
  this worktree: `python tools/tests/run_all.py fp_jitter first_person fp_back_fov fp_third_person walk_feet lean free_look
  cinematic_cursor`. Expect to check: test_first_person_run (changed here: judges "ahead" against the drawn body, not yet run),
  test_walk_feet (stance rule fixed after its last game run; offline rescoring of its CSVs passes for stock and 009).
- The worktree's test install was rebuilt (build_mod.py) with FirstPersonSmooth=2 / FirstPersonSmoothMs=150.
- Per-frame CSVs of every build: J:\GameDev\C47-wt\fp-walk-bisect (006..009 = each playtest's scripts\ plugins + inis,
  bisect.log = all results; feet*.csv = pose data). Offline scripts (models / rescoring) were in the session scratchpad:
  sim_offset.py (eye = camera + filtered offset, per tau), feet_score.py (planted-toe slide); easy to rewrite from section 1/3.
- Follow-up, not started: new walk / run clips (Contracts port) for the third-person foot look (section 3).

Owner snapshot numbers (playtest 009 Feedback, all THIRD person, no F1 in the session): 001 walking, 165 fps, dt 5-11 ms,
max_eye_step 7.6 cm (steady 0.7 cm a frame = smooth camera), max_dyaw 3.44 deg; 002 max_eye_step 5.4, max_dyaw 3.03;
003 turning, max_dyaw 10.9 deg in one frame with a 37.8 cm eye step (camera orbit radius ~195 cm).

## 1. First person "jacked up and jittery": FOUND + FIXED (FirstPersonSmooth=2, camera follow)

Bisect, headless, the same measurement on each playtest's own c47menu/c47turn + inis (copied to J:\GameDev\C47-wt\fp-walk-bisect,
never run from playtests\): tools/tests/test_fp_jitter.py --build DIR, 165 fps virtual clock (6 ms frames, the owner's rate),
C1_4 street (47 put back at his start before each phase), eye ground step every frame:

| build | walking: eye speed rel sd / spike | running | what the eye rides on |
|---|---|---|---|
| 006 | 0.000 / x1.0 (0.94 cm every frame) | 0.000 / x1.0 (3.45 cm) | stock follow camera + forward offset |
| 007 | 2.42 / huge (0 on 4-5 frames, then 2.6-8.1 cm) | 2.38 (0, then 9.5-30 cm) | 47's raw logic position (FirstPersonAnchor) |
| 008 | 0.445 / x2.0 | 0.389 / x2.0 | raw position through 2 x 22 ms low-pass (FirstPersonSmooth=1) |
| 009 | 0.446 / x2.0 | 0.371 / x1.7 | same as 008 |
| fix | 0.092 / x1.2 | 0.044 / x1.1 | stock camera + 150 ms-filtered offset to the anchor (FirstPersonSmooth=2) |
| fix, 80 ms | 0.213 (fails) | 0.131 | (FirstPersonSmoothMs=80: too short) |

Turning on the spot was even in every build (yaw per frame constant at a constant mouse move; 007+ turn twice as far per count as
006 - FirstPersonTurnSpeed / free look, not jitter).

Why: 47's logic position (hero+0x8e8) does not move at a constant speed even walking straight. It is the walk clip's root motion
applied once a logic tick (~33 ms): walking 2.6 cm a tick for 7 ticks then 8.1 cm for 6, every step; running 9.5 x4 then 20-30 x5.
The drawn body and the stock camera move at his AVERAGE speed every frame (his geometry point [hero+0x44]+8 moves 0.94 cm every
frame, 100 cm above and ~70 cm behind the logic point; with it a planted toe stays within 0.05 cm a frame). 007 put the eye on
the raw position (stutter on tick frames); 008's 22 ms filter removed the tick steps but followed the stride surge: the eye's
speed swung +-45 % every step at 165 fps (at 30 fps lockstep, where it was written, one tick = one frame and nothing showed).
Offline model (scratchpad sim_offset.py on the 006 per-frame data) predicted 0.444 / 0.364 for 008 and 0.09 / 0.05 for the fix:
the game matched both.

Fix (plugins/c47menu/src/first_person.rs fp_follow_cam, fp_anchor): the eye moves with the stock camera point (smooth every
frame) and the offset from it to the anchor point (47 + forward x ahead) goes through two low-pass stages of FirstPersonSmoothMs
(150). On average the eye is where the anchor puts it (the face-clip fix of 007 stays); it no longer rides the surge. Snaps on
teleport / new level / a long frame (>200 ms) / an offset jump > 60 cm. The wall ray starts from the eye minus the forward offset.
Switches (c47menu.ini [Menu]): FirstPersonSmooth=2 (default) / 1 (008 filter) / 0 (raw); FirstPersonSmoothMs=150 (10..1000).

Evidence notes:
- All three of the owner's 009 F12 snapshots were THIRD person ("over the shoulder"), and the 009 session log has no F1 at all
  (the key log records F1..F12). Snapshot 3's 37.8 cm "eye step" is a camera orbiting ~2 m behind 47 (step / yaw = 195 cm).
  So the owner's look_last_2s numbers say nothing about first person; the bisect is headless.
- C1_2 is useless for walk/run measurements: a script event ~12 m ahead of the start stops 47 (and turns his input off).

Tests: tools/tests/test_fp_jitter.py rewritten (165 fps; `--build DIR`, `--csv`, `--vary` = old random frames, `-iKey=value`);
limits speed rel sd < 0.15, spike < 1.6: FAILS on 007 / 008 / 009 (the owner's pattern), passes on 006 and the fix.
tools/tests/test_first_person_run.py now judges "ahead of 47" against his drawn body (geometry point + its mean offset), since
the logic position surges +-10 / +-30 cm (raw numbers are still printed).

## 2. First-person features and their switches (owner: "keep every feature but make each switchable")

All c47menu.ini [Menu] unless noted; every one already had a switch except the smoothing mode, which now has three values.
| feature | switch (off value) |
|---|---|
| eye on 47 instead of the trailing camera | FirstPersonAnchor=1 (0) |
| smoothing | FirstPersonSmooth=2 (1 = 008 filter, 0 = raw), FirstPersonSmoothMs=150 |
| eye back / wider view | FirstPersonBack=5 (0), FirstPersonFov=110 (100) |
| look down shows the body | FirstPersonDownForward=15 (1000) |
| pitch | FirstPersonPitch=1 (0) |
| lean eye | Lean=0 |
| third person on pickups / ladders | FirstPersonThirdPerson=1 (0), ThirdPersonPickupMs |
| ladder guide span | FirstPersonLadderGuide=0 |
| cinematic cursor | CinematicCursor=0 |
| head follow / pickup head follow | c47turn.ini [Camera] HeadFollow=0, PickupHeadFollow (009 shipped 1) |
| free look (camera heading turns 47) | c47turn.ini [Camera] FreeLook=1 (0) |
| steady head on turns | c47turn.ini [Turn] SteadyHead (009 shipped 0, 006-008 shipped 1) |

## 3. Third-person walk "janky when zoomed out, foot placement": straight walking is NOT a regression

- 47's animation data is the same in all four builds: decoded Pack.ANM of C1_4, set 0 (47), 006 vs 009: same 150 clips, no
  rotation differs by more than 1 deg (007 -> 008 re-encoded every clip by up to 0.5 deg; Walk_Forward 0.3 deg on one LCalf key).
- tools/tests/test_walk_feet.py (new): 165 fps, reads 47's pose array every frame (skin [hero+0x1f6], pose [skin+0x18], bones in
  Pack.ANM order; Ground bone stays at the model origin: no root motion in the pose), puts the toes into the world on the geometry
  point (model z -> row0 of hero+0x8c4, x -> row2), stance = toe down and moving back under him. Straight walk, stock / 006 / 009:
  planted toe median 0.00, 95 % 0.05, max 0.3 cm a frame; body step 0.94 cm every frame. Identical. (On the logic position the
  same toe would slide 0.94 cm a frame and jump 7 cm a tick: the engine draws on the smooth point, so that is not what is seen.)
- The camera distance does not change the animation (close / far identical). Note the far distance (V) only exists since the
  camera-keys commit after 006: 007 was the first build where the owner could see all of 47 walking from far.
- Diagonal walking (W+A: two directional clips blended) and walking while the mouse turns him (free look), stock vs 009, planted
  toe slide median / 95 % / max (cm a frame): straight 0.00/0.04/0.33 vs 0.00/0.04/0.19; diagonal 0.01/0.07/0.29 vs
  0.01/0.07/0.17; turning 0.05/0.28/0.41 vs 0.05/0.29/0.42 (turning = the body rotating about the foot). Identical: no plugin
  changes how his feet land. Running was not measured (same engine path).
- What does look bad from far, in STOCK too (the clips themselves): (a) the right toe's swing skims within 0-2 cm of the
  floor while moving forward ~2.5 cm a frame (frames 115-123 / 274-283 of the straight walk: it reads as the foot dragging),
  (b) at push-off the toe stays low but stops moving back and drags ~0.9 cm a frame for ~6 frames. Until 007 the owner could not
  zoom out to see all of 47 (the far V distance came with the camera keys after 006), which fits "janky when zoomed out".
- So the fix is new walk clips (port Contracts' Walk / Run like the crouch port, tools/anm_crouch_port.py + build_mod), not a
  plugin change: proposed as its own task. test_walk_feet guards the plugins meanwhile (straight / diagonal / turning, stance
  slide median < 0.2, 95 % < 0.6 cm a frame, body speed even).
