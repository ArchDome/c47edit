# Playtest 022 plan (owner goal: ready 2026-12-10 20:00, thorough testing)

## Timeline
- 14:00 lanes code-done (unfinished = switched off / stays on its branch)
- 16:00 lanes' own tests pass 2x; each hands a branch tip + "what's in / what to test"
- 16:00-17:00 merge into main in this order (smallest risk first): movement-020, badass-rating, disarm-021,
  saves-solid, then any A2 branch that met 14:00. After each: lint, build_plugins.
- 17:00-19:00 full checks on merged main (below), one game at a time, no lane runs during it
- 19:00 write FOR PLAYTEST 022 in tasks/PLAYTEST NEXT.txt
- 19:30 make_playtest quick (must-run list below), 20:00 handed over

## Full checks (merged main, run alone, each 2x unless noted)
Saves / loads (the owner's core):
- test_saves_ragdoll, test_saves_drag, test_saves_dead, test_saves_special_bodies, test_saves_uzis
- test_checkpoint, test_saves_respawn, test_quick_restart, test_saves_f9_early, test_saves_falling
- test_saves_input_lock (new): keys blocked during a load, movement works the moment 47 is back
- load timeline (scratch/load_timeline.py): hands-off load time, no death scene / laptop visible
- restaurant staff after a load (C1_4): the saves lane's new test
- soak: test_playthrough_messy --seed 1 --levels C1_2 --steps 3, and --seed 2 (1x each, ~10 min)
Movement:
- test_head_follow (unarmed + --armed, 30 + 120 fps), test_crouch_turn, test_steady_turn, test_crouch,
  test_sprint_omni, test_walk_directions, sneak_head_probe (on)
- strafe / crouch-loop tests if those items made 14:00
Disarm:
- disarm -> re-arm: the gun is visible in the guard's hand and he fires (the owner's invisible-gun bug)
- the lane's pick-up animation test; skeletons that can't be disarmed refuse cleanly
Rating:
- the lane's scripted mission: headshots only -> Badass; 2 slips -> not; stats in the pause menu; stats survive F5/F9
Throw / knives (regression): test_throw_repeat, test_knife_flight, test_throw_hits
Boot: make_playtest --check (every level boots)

## Owner reminders for the FOR PLAYTEST 022 list
- REMIND THE OWNER: the laptop purple bleed - open the laptop where it shows and press F12 (and try it with texture
  filtering off) so A2 can see it (A2 couldn't reproduce it below 1440p).
- REMIND THE OWNER: test the controller (never tested yet): menus, game, laptop map (right stick pan, triggers zoom, glyphs).

## Must-run for the quick build
test_head_follow, test_checkpoint, test_saves_respawn, test_saves_drag, test_saves_ragdoll, test_saves_input_lock,
plus each lane's main new test. Known-fail: the 15 harness-click tests (FIXES "TEST HARNESS").

## Lane status
- movement-020 READY at 11cd966 (lint clean, signatures PASS). ON: HeadFollowAngle 40, gun-out gaze, SneakLookAhead, SlotRecalc. OFF: FootStance, CrouchClipData (foot snap = engine planted-foot IK). Eyes-on: look 30/50 deg + shoot snap; sneak W/W+A/W+D head; strafe A/D feet; crouch unchanged.
- movement-020 UPDATED to 7f0fec7 (session said c93a58d; no such object): CrouchClipData=1 default (crouch ~46 cm/s, feet match), CrouchSpeed=100 (150 ~= old 70 cm/s). Per-cycle foot snap still open. Eyes-on: crouch walk feel/speed.
- disarm-021 READY at f345a85: re-armed gun visible + fires (proof disarm_rearmed_zoom.png; 3x PASS + 1280x960). Feature default OFF -> turn ON for 022. shot.rs per-gun counter reviewed OK. Eyes-on: shoot gun arm C1_4/C1_2, he picks up + fires back; take gun first = stays unarmed. Known: F5/F9 while disarmed not handled.
- saves-solid: 61b9092 QuitLevel restart (F9 4-6 s, was 12-15; QuickRestart 0.3 s) + input lock, 2f1ef4e lock crash fix. [Saves] QuitLevelRestart=1, 5 s fallback to kill route. Second regression pass running; then C1_4 staff. Eyes-on: F9 speed, F10x2 restart, input lock feel, no death screen.
- saves-solid 5981b95: C1_4 staff fix (bad path ends ignored), test_saves_c1_4_staff before 2/3 walk out, after 0. input_lock 3/4 (one unexplained 2nd load). Next: load sounds + menu theme. Eyes-on: C1_4 F5/F9 near restaurant, staff stay in.
- saves-solid 16bdcc6: load_theme (menu theme during load, 2 s crossfade). Eyes-on BY EAR: game sound muted during load and fades back in. Next: real loading screens.
- saves-solid b73d4d1: load curtain shows the level loading art (shot C47-wt/saves-dead/tools/test-results/load_theme_shots/load_02.png). airport.rs scene-load hook now ALWAYS installed (name pass-through) -> watch in merge/full checks. Eyes-on: load art at widescreen (likely stretched), theme/mute/fade with DSOAL. Item 6 widescreen not started.
- a2-grade READY 303a9f1: F7 grade on/off, F8/Shift+F8 strength, Ctrl+F7 chapter grade (debug, not saved). test_grade_keys PASS x2. Eyes-on: F7/F8 in-game.
- a2-laptop 36a1412: map pan/wheel not reproducible; adds PlaytestDebug "map" log events + wheel priority over scope zoom. Mercers digits black in harness. OWNER: in 022 open the map once (pan + wheel) and F12 on the laptop showing purple bleed + money counter. Controller binds in progress.
- a2-laptop 37a2aab READY: controller map (RS pan, RT/LT zoom, labels by tools) + map diagnostics. REMIND OWNER: controller on map. After 022 grep "e":"map" in Feedback session_*.jsonl.
- a2-harness 8c259ba READY (tools only): 8 of 9 never-passed tests now PASS; eax_variants still known-fail. Shrinks the 022 --known-fail list (keep the other 12-07 ones until re-checked).
- a2-crt 0f19ca4 READY (contains a2-grade, merge a2-crt only): CRT=0 default, Ctrl+F8 cycles Off/Clean/Arcade/Old TV. Eyes-on: Ctrl+F8.
