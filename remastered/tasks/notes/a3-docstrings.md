# a3-docstrings: tests whose text promises more than the code checks (second round, 2026-12-24)

Branch a3-docstrings, from swarm-next 3692ee2b. Newest first.

## What was looked at

Tests under tools/tests added or changed since 2026-12-20 (`git log --since=2026-12-20 --name-only -- tools/tests
tools/installer`): each test's module docstring was read against its verdict (res / checks / check() / `ok = ...`).
Left out: the first round (commit dda5087c: dinner, intro_lines, takedown_port, death_music, attract_demos), anything
that touches the enforcer / throw / disarm / takedown code, test_pain_voice, test_water_guns and test_signatures
(they point at files on the skip list), and tools/re/headless.py.

Rule kept throughout: no check was loosened. Where the code was right and the text said too much, only the text
changed. A check was tightened only where the docstring clearly meant it and a working game cannot fail it.

## Findings and changes

| test | what the text promised | what the code checked | what changed (commit) or why left |
|---|---|---|---|
| test_snapshot_stall | the snapshot PNG is valid and at the window's size | the PNG is valid (`bool(size)`); the size is only printed | docstring (0d518d9c) |
| test_detection_arrows | item 3: while B's meter fills, B has an arrow | B's arrow in at least n - 2 of n frames, A's in none | docstring gives the n - 2 (0d518d9c) |
| test_fp_slide | item 1: the C1_2 Berettas hold all their slide vertices | every Items/Gun* frame with a _Slide in every built mission level; baked, or the moving slide drawn at rest; the stock low-res Desert Eagle skipped | docstring (0d518d9c). The code checks more than the text said |
| test_saves_load_theme | the stream fades and stops within ~3 s | a stop after the curtain and a fade of 1000..4000 ms on the plugin's clock; the time to the stop is only printed (the samples can be > 2 s apart) | docstring (0d518d9c) |
| test_dual_uneven | both clips full, right first, then left | both full and an RR_Mir_ clip played; the order is only printed | docstring (0d518d9c) |
| test_crouch | item 2: the plugin reports one engaged press; item 3: back to full speed | the plugin value was only printed; full speed = over 85 % of the first walk | **tightened**: the verdict now needs CROUCH_DBG's engaged count (bits 8..15) to be 1; game 1 sends one Ctrl down and only a first key-down engages (window.rs). Docstring gives the 85 % (216a5bcf). **Not run yet** |
| test_keyhole | item 2: frames are being set; item 5: 47 not moved by the peek | peek_on read only keyhole[0]; 47's position is not checked; hero_not_turned (yaw < 4 deg) was not named | **tightened**: peek_on also needs keyhole[9] (a running count of frames the peek set the camera) to grow after K. Item 4 names the turn check; item 5 no longer promises "not moved" (the W press that ends the peek can move him) (7ec71cd9). **Not run yet** |
| test_focus | item 4: the centre is bluer and less saturated | only blue / red is judged; colourfulness is printed | docstring and check name (16f832b5). A saturation check is not safe: the Cool preset's blue tint (post.rs FOCUS_PRESETS, variant 1) adds chroma back after its desaturation |
| test_death_grace | pass = no end before 2.8 s | held_at from 2.75 s was accepted, so an end right after the E release at 2.6 s could pass if it landed late | **tightened**: the last step sent before the end must be the 2.8 s "E down" (sent 0.02 s early, so 2.75 stays the time limit); docstring says so (3e2d8370). **Not run yet** |

## Read and fine (text and code agree)

alt_beep, dual_uneven (apart from the order above), saves_c5_1_load, saves_objectives, saves_quicksaves,
saves_main_menu_load, saves_quicksave_after_load, saves_input_lock, saves_respawn, saves_f9_early, saves_doors,
stungun, vp_race, game_over, c2_2_dog_death, geom_guard_log, death_log, post_viewport, q44_bar_write, perf_overlay,
jump, jungle_spot_range, hrtf_switch, fp_look_snap, fire_mode_label, npc_collision, recoil, crouch_turn, ao_shimmer,
alpha_coverage, slowmo_meter, respawns, crash_report, exit_vs_crash, soft_shadows, options_pages, options_pad, fov,
fog_grade, death_reload, cut_chats, quick_restart, take_menu_lock, graphics_restart, graphics_resolution, body_blame,
hunt_ai, walk_feet, remote_agent, and the static unit tests close_hunt_units, dodge_units, pair_death_units,
free_speech_units, talk_anims_units, steps_units.

## Open

- **Game runs needed** (the three tightened checks were never run): `python tools/tests/test_death_grace.py`,
  `python tools/tests/test_keyhole.py`, `python tools/tests/test_crouch.py` (needs the Contracts clips, else it SKIPs).
  If one fails on a good build, read its printout before blaming the game: death_grace prints the step before the
  end, keyhole prints "frames set", crouch prints "plugin %#x" (engaged count = bits 8..15).
- Not audited fully: test_playthrough_messy (too big for this pass); test_hunt_move is measurement-only.
- Checks run here: py_compile and tools/tests/lint_tests.py on every changed test (all ok, 0 unexplained findings).
  None of the changed tests is static, so none could be run without the game.
