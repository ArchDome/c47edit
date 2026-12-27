# a3-review (2026-12-24): a fresh read of swarm-next 3692ee2b vs main a6725e7b

Three readers, read only, each from what came after tasks/notes/review-1224.md: (A) crashes and memory, (B) game rules and
what a player sees, (C) two changes that work against each other. Left out on purpose: throw_any.rs, disarm.rs,
takedown.rs, rr_enforcers.py and the ab-* branches (reserved for a side-by-side test). No game was run.

## Fixed on this branch (certain from the code; static tests only)

| commit | what | found by |
|---|---|---|
| 6bc1fbc4 | c47turn orbit camera: a NaN heading returns 0 for that frame; a NaN in ORB / CH is dropped (it stayed for good: wrap_pi passes NaN on, the hook would write a NaN camera) | A |
| 9bdeaa14 | second_wind with quick_items = no: the pause hold waited for CUI_FRAMES, which only moves with QuickItems' cui_hook, so 47 stayed at 1 HP and 25 % speed for the rest of the mission. No CUI seen = wall time, as before a3-hunt | C |
| 31af96ff | c47turn F3 camera: a load that puts the new 47 at the old address now also starts behind him (hero_gen, as rating.rs / feet.rs) | C |
| c0464c63 | test_h1w_draw_distance / test_plugin_patch_order: their `feature_off first_person` mutation stopped biting after a3-camkeys (FirstPerson=0 no longer skips h1w_undo / fpq_install). h1w: no_plugin c47menu; patch_order: the c47menu half dropped (no switch any more) | C |
| a7c50c21 | second_wind: a pause took up to 0.25 s off the window (the hold starts after SW_STALL_MS); the first held draw now gives that back | B |
| b9531a8c | installer label laptop_keys: "Esc closes" -> Esc is the power button (at the briefing it starts the mission) | B |
| 45257249 | build_mod: jungle_radio_range 0 / negative / not finite falls back to 500 (it went straight into the radio sounds' range) | B |
| (this commit) | training-tips.md pad texts: R3 is the camera side, not the view (Back is); LB/RB are holster/wheel and run, not item steps; the D-pad leans (left/right) and steps the list (up/down), it holds no quick items; the laptop has no pad button since 12-16; leaning is on the pad (D-pad), not keyboard only. Checked against pad_game.rs CTRLS | B (+ the lean line) |

Checks: build_plugins, lint_plugins clean, test_plugin_units PASS, test_features_help PASS (167), test_installer_window PASS.
Need a game run: test_second_wind (no pause case exists yet), test_steady_turn / F3 camera after F9, test_training_tips
(the pad texts are not covered by it), mutate.py for the two changed tests.

## Not fixed here: for others or for the owner

1. **QuickItems=0 starves every CUI_FRAMES / CUI_PTR user (C, certain the hook is missing; effects partly traced).**
   items.rs cui_hook is installed only inside the QuickItems block (c47menu lib.rs ~571). Since a3-ini made QuickItems=0
   a setup for the other keys, these also go without: badass.rs play time (never counted -> the slow-mo meter never
   drains, so bullet time on F never runs out), checkpoint.rs:989 (waits for 10 mission frames: no-touch file),
   alert / death / hints / hud_hide / sedative / lappage / markers / trophy_air. Fix: install cui_hook whenever NAV is set
   (it only stores the CUI pointer and counts frames); needs a game run with quick_items = no. second_wind is covered
   above either way.
2. **npc_collide.rs:303 TeleportCm has no upper clamp (A; no-touch file).** `.clamp(50, 1000)`.
3. **FirstPerson=0 is no longer a way to switch off the camera hooks (A).** Before a3-camkeys it skipped fp_hook /
   cg_install / fpq_install / scope; now nothing does. Idea: a `[Menu] CameraHooks=1` safety switch. Owner question.
4. **recoil.rs:43-55 hand_group walks a game pointer chain on the worker thread (A, possible, low).** Fix: work it out on
   the game thread and keep it in an AtomicUsize.
5. **rr_hunt_ai.py patch_guard drops the whole hunt AI for a level without a word if one anchor stops matching (B;
   no-touch file).** All 8 anchors match once in all 13 stock Guard.sdl today. A build-log line or a static check that
   every level got it is missing.
6. **second_wind: if the window runs out inside the first 0.25 s of a pause, the failure still fires behind the menu
   (B, narrow).** The time is given back afterwards, too late. Would need the failure to wait for a mission frame.
7. Unproven, game needed: whether the game clock ever goes back inside a mission (a skipped cutscene?) - rating.rs,
   c47turn hero_gen and npc_collide would all take it for a load; the a3-frame changes marked "not run" (markers.rs,
   newgame.rs, pad_tick early return, c47gfx window cache); the cg jmp at 0xfce7eaa..eaf (needs the decompile); the
   data_trap kernel-write caveat (A).

Missing tests worth writing: a second-wind pause case (Esc 2 s mid-window, the window ends >= 2 s later); a static
check of the training tips' pad texts against pad_game.rs CTRLS; a static unit test of the jungle radio range build_mod
passes on.

## Checked and found fine (no need to re-read)
badass 3 s kill window (game time, cleared on load); rating.rs clock-back; c47turn hero_gen / FootStance forget / 80 cm
limit (hero only); Options defaults SteadyHead 0 / HeadFollow 1; camera.rs FirstPerson=0 (F1 swallowed), rc3_apply views,
weapon group names, CameraGround only lifts; input.rs early returns; lib.rs keys without QuickItems; items.rs / pad_game.rs
key-release waits and QI_SLOT; saves.rs door offsets and old-save fallback; npc_collide slot 0x5a0 (no loop), 250 cm
height limit; rr_trespass / rr_ivan / rr_hunt_ai anchors; the controller set-up order (pad_init before the camera block);
all game-clock detectors read sysi+0x37c5 with a 0.5 s drop and ignore 0; hook ranges (CameraGround starts where FP_HOOK
ends); installer window rows / HIDDEN / player_ini / post boxes.
