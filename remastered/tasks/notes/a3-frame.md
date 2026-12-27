# a3-frame - per-frame / per-tick cost (account 3, 2026-12-24)

Branch a3-frame from swarm-next 5e5e1d9c. A helper read c47menu, c47gfx, c47turn and c47hud for work done every frame
(overlay SwapBuffers hook ov_swap, ~15 *_frame + ~25 draw functions) or every worker pass (c47menu lib.rs:772-791,
~40 *_tick functions, Sleep(10) = 64-100 passes/s). One full object-table scan (menu.rs for_objects: 0x40000 slots,
1 MB) is ~1-4 ms in C4_1 (perf-c4-1.md). Only plain fixes here; the rest is listed below with file:line.
**No game was run.** build_plugins.py rc 0, lint_plugins clean.

## Fixed

| Commit | Where | What it cost | Change | How to see it |
|---|---|---|---|---|
| c3b0deb8 | c47menu newgame.rs ng_tick | full scan for SliderDifficulty every 100 ms in every mission (NewGameRules=1 default) | return while no menu pointer is up, as op_tick (options.rs:498) | scan_rate.py "mission" line; test_newgame still passes (not run) |
| 1b0ce0cc | c47menu input.rs pad_tick | menu_up_worker -> pointer_scan every 100 ms in every mission with [Controller] Enabled=1 (default) even with no pad | after two pad-less ticks with nothing posted / held / captured: return before menu_up_worker. The first pad-less tick still runs (releases what an unplugged pad had sent). The fake pad (tests) reads as a pad | scan_rate.py with and without a pad; test_pad_game / test_pad_mission (not run) |
| 6c5881a0 | c47gfx lib.rs game_window | EnumWindows over every desktop window + GetClassName each + 4 export look-ups, every 10 ms in borderless mode (borderless.rs:55-62) and in the background (focus.rs:470-477): 0.2-0.6 ms a call | the last window found is re-checked (its pid = ours, class ZSystemClass*) before a new search | test_borderless_clip, test_focus_* (not run). Note: during a display-mode switch the old window answers until it is destroyed (the search found "the first one" before too) |
| 07393cc0 | c47menu markers.rs mk_draw | profiles=yes (opt-in): rows() scanned the whole table every frame, missions included | return while mission frames are drawn (CUI_FRAMES moved since the last call) | test_markers, test_profiles (not run) |
| 8b15530b | c47menu menu.rs for_objects, tools/re/scan_rate.py | - | `c47menu_scan_stats(0/1/2)` = full scans, their rdtsc cycles / 1024, rdtsc now / 1024; scan_rate.py measures scans/s and ms/s in the menu, a mission and the pause menu with the shipped c47menu.ini (+ --ini overrides) | WRITTEN, NOT RUN YET |

## Open (needs care or another owner)
1. **hero() remembers nothing while there is no live 47** (restart.rs:31-41): front end, briefing laptop, loads, death
   and game-over screens. Per-frame callers da_frame, hu_frame, nc_frame, rd_frame, sg_frame + worker ds_tick
   (every pass with LoadScreen), hp_watch, ql_tick, c5_doors: >= 5 scans a frame on C4_1's death screen. Fix: cache
   "none / dead" for 100-250 ms like suspicion.rs SUS_HERO_AT. Tests: test_restart*, test_saves*, test_checkpoint*.
   (restart.rs is not on today's owned list, but saves / checkpoint depend on it: run their tests.)
2. **Pointer sweep reads the whole table every 300 ms for the whole mission** (menu.rs:198-232 sweep_slice; callers
   lvl_tick 10 Hz, ch_frame, pt_swap, sv_swap per frame). Slow it to 1-2 s while 47 is alive and CUI frames move,
   rely on PTR_ROOTS for the pause menu. Test: test_menu_pointer_scan.
3. **npc_collide.rs refresh: a full scan every 30 frames** (npc_collide.rs:186 / 117-127; 5.5/s at 165 fps). Throttle
   by time (500 ms). npc_collide.rs is owned by another session today: sent to the coordinator.
4. **Save thumbnails: synchronous glReadPixels of the whole frame every ThumbEveryMs=2000** (saves.rs:2046-2054 ->
   1765-1777): the remaining 2 s hitch in perf-c4-1.md. Async PBO (playtest.rs:611ff does it) or a small FBO blit.
   saves.rs is owned elsewhere today: sent to the coordinator.
5. **Playtest logger (PlaytestDebug=1, the owner's builds)**: playtest.rs:1198 -> scan every second, a second scan for
   the level name, and cstr_at (saves.rs:2085-2090) calls IsBadReadPtr per byte. Check once per string / page; skip
   the level-name scan when level_from_scene() answers.
6. **c47gfx post.rs:726-737: 25-40 glGetUniformLocation by name each frame**, 2-3 glGetFloatv (752-770),
   glPushAttrib(ALL). Cache locations per program at build time (reset with the context). Separately, glFinish per
   frame on the stock present path (post.rs:69): glFlush changes pacing - its own experiment (frame_pacing.py).
7. **Knife in flight** (throw_any.rs:764-790 kf_frame): a full scan every frame for up to 5 s. Take the character list
   once at the throw.
8. **Window retries**: hud_edges.rs:99-111 he_find and subtitles.rs:58-72 sub_window every 2 s, hud_hide scan every
   0.5 s while not found, name-checking every object without the page cache. Back off to 5 s.
9. **c47turn find_clip** (lib.rs:150-166): one VirtualQuery per 0x8c step, up to 2048 x ~16 clips at each 47 set-up
   (10-30 ms hitch at level start / restart): one query per region as nearest_body does. heavy_in_hand (249-270):
   ~8 VirtualQuery per walking frame: cache per hand item.
10. **Ini reads on the game thread**: radio.rs:128-133 load (1 s) and hunt.rs:84-93 level_tag (every 30 frames) call
    GetPrivateProfileString when level_from_scene() is None. Cache per 47. (hunt.rs is owned elsewhere today.)
11. **c47hud worker wakes every 1 ms** (c47hud lib.rs:233-234) for the resolution write race (see a3-hunt note gfx #1):
    power on the laptop.
12. **Busy waits**: panic handlers `loop {}` (c47menu lib.rs:227, c47turn lib.rs:37, c47hud lib.rs:21) pin a core and
    hang the game thread on any panic - sleep / ExitThread instead; dsmute.rs:51 unbounded spin lock (short sections);
    playtest.rs:121 spins up to 200K times.

## Measuring later
- scan_rate.py (above) before / after; tools/re/frame_pacing.py LEVEL --asi; tools/re/frame_profile.py (also on the
  worker thread); perf.rs CSV (PerfLog=1) with test_perf_overlay.
- Exports worth adding: per-call-site scan counts split game thread / worker; hero() scan vs cache hits; worker pass
  time (mean / max per second); rdtsc per *_frame in ov_swap as a "mod ms/frame" line; GetThreadTimes of the three
  worker threads into the CSV.
- Scenes: C4_1 standing / walking, main menu idle, C4_1 death screen, level list with profiles=yes, borderless while
  alt-tabbed, the laptop over ssh. A regression test can assert "full scans per second in a steady mission <= N".
