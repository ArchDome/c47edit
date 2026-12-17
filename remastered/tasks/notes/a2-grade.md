# a2-grade: colour grade debug keys (playtest 021)

2026-12-10. Owner: "colour grade debug toggle on/off in game + in-game intensity adjust".

- F7 (c47menu [Menu] GradeToggleKey=118): grade on / off. Ctrl+F7: LevelGrade (the chapter's own grade) on / off.
- F8 (GradeStrengthKey=119): strength +10 %, Shift+F8: -10 % (0..100, GradeStrength's scale).
- Each press shows "Colour grade ON  80 %  (chapter grade)" for 1.5 s (overlay toast 60).
- Not saved: the ini's ColorGrade / GradeStrength / LevelGrade are back at the next start (debug keys for tuning).
- Keys checked free: F1 first person, F2 camera mode, F3 camera unlock, F4 HUD, F5 / F9 saves, F6 save menu, F11
  restart, F12 snapshot; Shift+F7 is a playtest debug view (camera positions), Ctrl/plain F7 and F8 were unused.
- Code: c47gfx post.rs c47gfx_post_grade(cmd) (mask bit 1, GRADE_K, LEVEL_MODE + LUT reload); c47menu modern.rs
  grade_key (window.rs hook, eats repeats and key-ups), overlay.rs text; build_mod.py ini lines + comment.
- Without c47gfx (Direct3D / Glide) the keys go on to the game untouched.
- Test: tools/tests/test_grade_keys.py (C1_2, posted keys; picture compared at the same game instant). PASS x2,
  --stock FAIL.
