# a3-full2 (2026-12-24): first diagnosis of the failures in the full run from swarm-next 23f8002a

The run: the coordinator's worktree agent-af43d4dc062be8e73, log tools/test-results/swarm_full2.log there (read only).
Per failing test: game fault, test fault or busy PC, with the evidence. No fixes here; files owned elsewhere
(saves.rs, checkpoint.rs, restart.rs, npc_collide.rs, rr_hunt_ai.py, rr_enforcers.py, throw_any.rs, disarm.rs) are
only described.

## Failures

Read from the run's tools/test-results/failed/<test>.txt (the last output of each), the test sources at 23f8002a and
the earlier rows of history.jsonl (this run's rows were not written yet). Status at 17:25: 562 of 562 done, 532 pass,
30 fail, the failures being re-run alone one by one (test_focus PASSED its re-run, 212 s). Two read-only helpers and I
did the reading; the key evidence of each was re-checked by me where marked (checked). "next-merge" = ab3b5e77.
test_disarm and test_throw_any are left out (the A/B test owns throw_any.rs / disarm.rs).

**Summary:** 11 game, 9 test or setup, 8 unsure, 2 left out. Of the game faults, 2 are surely and 2 more likely the
start-up crash next-merge fixes, and 1 is the known parked FootStance.

### Game faults
- **test_exit_record, test_post_ssao** (sure, checked): `c0000005 at c47gfx.asi+0x17242` in both = focus::gate_slot's
  plain write right after VirtualProtect (stack: the worker, g_cds). This is the start-up race that 29ea2f9e fixes in
  next-merge (focus.rs:342 now `vprot::write_slot`). exit_record's record: died 2.4 s in. Next: re-run on next-merge.
- **test_borderless_clip, test_focus** (likely): died in `_startup` (`read failed at 1d10d0 ... read error 299`: 0x1d10d0
  is the harness's lockstep counter in the game, error 299 with VirtualQueryEx failing = the game's address space was
  gone, i.e. the game had ended; the harness only reports it as GameGone from next-merge on). Both load c47gfx with the
  same focus path, so most likely the same crash. test_focus PASSED its re-run alone. Next: re-run on next-merge.
- **test_syringe_sleep** (unsure, leaning game): the same "game gone" read, but mid-test (after a PageDown in take(),
  right after the victim fell asleep), with only c47menu loaded: not the c47gfx crash. Next: re-run alone on next-merge
  with C47_CRASHLOG=1 so GameGone names the module.
- **test_patdown** (sure, checked): the live scenarios pass; the static check fails: `level weapons 17, confiscate list
  16, missing ['PoisonInjection']`. 2e43e228 put the syringe group into every mission; rr_patdown.CONFISCATE
  (rr_patdown.py:38) lacks it. Fix: add it there (no-touch file today), or the owner decides a syringe passes a frisk.
- **test_laptop_previews** (sure, checked): `Syringe with poison -> None` in every laptop: the new syringe row has no
  hi-res preview model (only C5_1 has PoisonInjection_Hires). C2_1 1 empty (0 allowed), C2_2 2 empty (1 allowed).
  Fix: give the syringe its preview (rr_laptop_hires.py / rr_syringe.py; rr_laptop_hires.py is no-touch today).
- **test_c5_swat_search** (likely): every behaviour check passes; `no script errors` fails with 3x `GSCDll.cpp:380
  GSC runtime: Irregular runtime error!` while the squad searches the last known spot. Passed once at 8470e0ed;
  since then rr_swat_ids.py (swat_id_checks, swat_yell on; its WIP commit says not run in game). Suspect: the give-up
  yell put into the kneeling search (GIVEUP_NEW, 50 % roll). Next: re-run with swat_yell = no, then swat_id_checks = no.
- **test_death_music** (likely): the jingle starts, then stops 3.75 s after the death (state 0x10001, want 0x101);
  test_game_over shows "laptop pushed 3.75 s after the death". Q50's automatic game-over laptop (6cba26b1) ends the
  mission view and death_music.rs dj_tick stops the jingle. Last pass 8470e0ed, before Q50; 385fa2b5 moved four other
  hold tests to GameOverScreen=0 but not this one. Owner/owner-session call: should the jingle play on over the
  game-over laptop (fix in death_music.rs, no-touch) or does the test follow Q50?
- **test_c5_1_elevator_door** (possible, a race the busy PC set off): `LiftA door slide time(s): [0.78] (want 0.35)` =
  the stock value, never written. elevator.rs c5_doors sets DOOR_HERO before it finds the doors, so an early first look
  is never retried for that 47. Always passed on the laptop; this run was on the PC. Next: re-run alone, read
  c47menu_elev[13]; fix: set DOOR_HERO only after the doors were written.
- **test_foot_stance** (known): shaky stops, no BAD stops; red in all 5 earlier runs, in tests/QUARANTINE.txt, FootStance
  parked and off (owner decision #19). Nothing to do.

### Test or setup faults
- **test_glb_import** (sure): `import trimesh` (render_icon.py:9) fails on the laptop's Python. RUN_ALONE, so the laptop
  result stood. next-merge does not fix it. Fix: "trimesh" in remote.py LACKS (no-touch file today).
- **test_run_all_reruns** (sure): all checks PASS; failed on the log rule: run_all's own summary line "4 could not run
  on the laptop" (added e936273d, 12-24 11:35) matches LOG_DENY `\bcould not\b`. Fix: LOG_OK in the test.
- **test_playthrough_messy C1_2** (likely): "TIMEOUT after 270 s in the laptop's signed-in session" with every CHECK ok
  up to #9; no REMOTE_TIMEOUT, so the laptop limit is 300-30 s for a test with a 480 s budget. The PC re-run alone also
  failed (727 s; its output was not kept). Fix: REMOTE_TIMEOUT or keep it off the laptop; then read the PC re-run.
- **test_game_over** (sure): every game check ok; only `NO GOLDEN at ...goldens\PC47\game_over\load_selected.png`.
  New test. Next: look at the picture, then --bless.
- **test_dodge_cooldown** (fairly sure, checked): case 0.5 s ok but the guard ends `14.4:Killed`; the later cases measure
  a body (0 dodges, "they lived through it" FAIL). Without --gog the test uses one guard for all three cases
  (`men = [G] * 3`, line 123) and leaves his damage on. Fix: unhurt guard or one per case.
- **test_swat_walkie** (likely; first run ever): game side works (lines 1S/2S/3S requested in order, the raid moves 2.3 s
  after, 0 script errors); only `locale keys looked up: {}` fails in a run without subtitles. Fix: judge the engine's
  `OneLiner: C5_1/Dialog/SwatOfficer/Walkie/<n>S` lines (as test_intro_lines.py:35 does). Until then swat_walkie is
  unproven in game, not shown broken.
- **test_kitchen_doors** (likely; first run ever): `0 of 3 kitchen doors opened for 47, 0 refusals`, 0 ProtectDoorOpen:
  Lei's protection was never involved; the docstring itself warns a script OpenDoor from afar may not open a door.
  Next: --stock; if the same, the probe is blind (walk 47 to each door and press action).
- **test_soft_shadows** (fairly sure): part A fails only on `log has 0 softened lines`, while the plugin reports
  `softened 1 textures` and the HUD box differs (0.766 vs noise 0.023). scripts/c47gfx_textures.log is install-wide and
  opened CREATE_ALWAYS (texrep.rs:109): a parallel game overwrote it. Fix: judge the counter, or a private log path.
- **test_jungle_spot_range** (probably): d1900's soldier saw 47 for 10 frames in 20 s (foliage) and is judged anyway
  (`seen > 0`). Fix: skip a soldier with too short a sight. Could also be the C4_1 cluster below.

### Unsure
- **test_detection_arrows, test_jungle_root_guard** (C4_1 cluster): part 1 of arrows all ok, then `A's meter filled`
  fails; root guard `never attacked from 6 m`. Both passed every earlier run, all on the laptop; this run on the PC.
  No spotting.rs / meter.rs change since 20ff850e, but C4_1's AI scripts changed (8ea09582 dodge / pair death,
  4ef20fe6 hearing, f92ea85c, 950a864f). Next: re-run alone on the PC and on the laptop; if still red, switch
  dodge_cooldown, pair_death and the hunt changes off one at a time.
- **test_saves_c1_4**: on the laptop the game died during the "kill" F9 load (`game alive: False`, no crash record),
  the playtest 007 symptom; a PC copy got past that load at 16:35. next-merge has load fixes and DataHeal. Next: re-run
  alone on next-merge with C47_CRASHLOG=1.
- **test_saves_special_bodies**: only `DRAGGED after the load: it moves with him (>= 25 cm)`: 18/21/14/22 cm per try
  after the load against 229 cm before the save, in game time: looks like a real weaker drag after a load. FLAKY at
  20ff850e too. Next: re-run alone; compare with test_saves_drag.
- **test_saves_load_hush**: `14 samples up (13 of them muted)`: one unmuted sample under the load curtain. FLAKY once
  before (fc947e6). If it is the first or last sample, the mute and the curtain are a frame apart: the gap the
  playtest-022 beep used. Next: re-run alone, print which sample.
- **test_suspicion_restart** (laptop, first time there): 47 found, then at once `47 not found (no level loaded?)`.
  Next: re-run on the PC to separate laptop from game.
- **test_playtest_debug** (laptop, first time there): 1 of 28 checks: "menu flagged, the clean (undimmed) frame kept",
  brightness 39.68 (limit 44), frame age 2672 ms: grabbed before the Esc, maybe just a darker scene. Next: re-run on
  the PC, look at snapshot_003_menu.png.
- **test_graphics_restart** (laptop): only "box on top, No (fullscreen-like)": the window was not topmost after No.
  Passed on the PC in the 11:11 triage. Next: re-run on the PC; if laptop-only, keep it off the laptop.

### Not read
- test_disarm, test_throw_any: owned by the A/B test (throw_any.rs / disarm.rs), not read by request.

### Re-runs worth doing first (one slot, on next-merge)
exit_record, post_ssao, borderless_clip, syringe_sleep (start-up / game-gone: does GameGone show a cause now?);
detection_arrows, jungle_root_guard (C4_1 cluster); saves_c1_4, saves_special_bodies, saves_load_hush; elevator_door.

## Messages for the coordinator (collected here until 15:40)

- **Jobs 21-23 done, branches from next-merge ab3b5e77, each checked (authors, Co-Authored-By, nothing personal,
  merge-tree clean):**
  - 21 a3-review2 e376f3c9 (note only): no crash / F9 / level-change fault shown. For owners: DataHeal leaves the write
    trap's page copy stale (wrong next trap log), a failed save rename leaves the slot empty (old save only in
    archive\), the post-load loose-item check can drop or duplicate an item, raw patch sites left (list in note).
  - 22 a3-vprot-test 6ab6b650: tools/tests/test_vprot_writes.py, static, PASS; --stock and 8 mutants FAIL; stale allow
    entries FAIL. 8 functions are still unguarded in others' files (dsmute patch_vt, first_person fp_set / h1w_undo,
    npc_collide hook_place, saves gaks_install, playtest hook_iat / pt_log_install / pt_async_install): printed as
    OPEN, not failing (OPEN_FAILS = False) - your call whether they should turn it red.
  - 23 a3-playtest043 ca65689c: 043 list rewritten against the 170 game-facing commits since 042 (built from
    20ff850e): the 11 draft items kept, 26 added, numbered 241-277 (the draft reused 042's 220-230).
- a3-dxt: will move onto the new swarm-next once next-merge is it (test_plugin_units: keep both sides).
- **a3-dxt is ready** (job 19): tip b9a75796, 4 commits on 839eed9b, merges cleanly with swarm-next, Co-Authored-By on
  each, nothing personal. c47gfx [Render] TextureCacheDXT=0 (off; env C47GFX_TEXDXT overrides) + TextureCacheMaxMB=0
  (no cap): with it on (and TextureCache=1) world textures come from TextureFolder\cache\<name>.c47d (DXT1 / DXT5 with
  every mip, same PNG key as .c47t, checksum), uploaded with glCompressedTexImage2D; no S3TC or a GL error = the old
  path for the run. The engine's own 2-D upload keeps the .c47t path. Pure part plugins/c47gfx/src/dxt.rs (9 unit
  tests). Off: the old path is unchanged (the test compares the 7 functions with 839eed9b word for word).
  Re-checked by me: build, lint clean, test_dxt_cache PASS (8 real pack textures: level 0 34.7-46.0 dB, worst mip
  28.8 dB, 10.7 MB .c47t -> 3.0 MB .c47d), test_plugin_units PASS, test_features_help PASS. Unproven (game): that it
  loads and looks right, C1_4 load time with / without (`load_timing.py --level C1_4 [--env C47GFX_TEXDXT=1]`), the
  first-load encode (estimated +7-10 s on C1_4), memory, the cap, the no-S3TC fallback. Commands in tasks/notes/a3-dxt.md.
- J2: post_fx and throw_g reruns were stopped for the full run (no result); 58 RUN_ALONE tests still to go.
- My slot plan after the run (one at a time, C47_ALONE=0, worktree a3-slot = swarm-next c1f63c8f with its own test
  install): swat_walkie, kitchen_doors, the a3-frame tests, the a3-gaps2 live parts, game_clock, scan_rate.py last.
