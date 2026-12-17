# Load speed lane (branch load-speed, worktree J:\GameDev\C47-wt\load-speed) - newest first

## 2026-12-08 status (late)
- Death camera measured (tools/tests/test_death_cam.py, C1_2): hold/prompt at 18.75 s of game time with DeathCamSecs=0
  (stock), 4.00 s with the default 4, 1.00 s with Enter at 1 s; then Enter -> laptop in 0.5 s. test_death_wait PASS.
- [Window] NoGhosting=1 (c47gfx texrep.rs setup): DisableProcessWindowsGhosting - a long load no longer becomes the
  "Not responding" ghost window whose click offers to close the game (019's first-load "crash"). Verified on in game
  (c47gfx_texrep(28) = 1). Worst unanswered stretch with the cache: ~1.9-2.8 s (C1_4), 4-10 s on C3_1 (see below).
- Final clean reruns, owner preset, cached: C1_4 2.9 / 4.5 / 4.9 s (before 10.7 s); C3_1 4.3 / 4.5 / 4.8 s (before
  20-21 s). OPEN: the C3_1 briefing laptop took 0.36 s in one run and 12-13 s in two (every phase slow, also
  push -> VTX before any texture work; our GL time 1.4 -> 4.5 s). The old plugin's C3_1 laptop: 1.6-3.3 s. Looks like
  GPU / 32-bit memory pressure (1160 big textures resident) or other sessions' games on the GPU - check in the owner's
  next playtest (session log "Alloc Sequence ok in" of C3_1_Laptop) before chasing it.
- respawn_timing.py is UNFINISHED (F9 / respawn stalled at the laptop in that harness); the respawn numbers below are
  from the owner's 019 log + the parts measured separately.

Done on the branch (see commits): PNG decoder 1.9x faster, decoded-texture cache (TextureCache=1), rating scan off
during loads, overlay font cache (4 sizes), shorter death camera (DeathCamSecs=4), uninstall removes the cache folder.
Open: respawn / F9 timeline before vs after (tools/re/respawn_timing.py, written, not yet run), respawn laptop
waits in restart.rs/checkpoint.rs (2.5 s + 1.2 s + 0.5 s... wall-clock steps; not changed), window "Not responding"
(DisableProcessWindowsGhosting idea, not done), F9 in-place write-up (below).
Note for the coordinator: respawn.rs has an old LOCKS row ("Claude ui", 2026-12-01); this branch adds 2 lines there
(RP_ANY_MISSION). tools/installer/c47rr_install.py: 2 lines (uninstall removes scripts\textures\cache).

## Tools (this lane)
- `tools/re/load_timing.py --level C1_4 [--game DIR] [--plugins DIR|none] [--only a,b] [--runs N] [--sample]`:
  real menu -> level route, engine log lines stamped on arrival, phases push > VTX > LGT > PAL > pathfinder >
  Alloc Sequence ok, WM_NULL watchdog (longest unanswered stretch), c47gfx texrep timers, `--sample` = game-thread
  sampler (tools/re/thread_sampler.py: EIP + plugin frames on the stack; its own overhead adds ~10-20 %).
  PlaytestDebug=1 takes over the engine log window, so preset runs use PlaytestDebug=0.
- `tools/re/png_bench.py <png folder>`: builds plugins/c47gfx/src/png.rs natively, decodes, compares every pixel with
  PIL. All 3218 mod textures: PASS (bit-exact). Old decoder 40.8 MB/s, new 78 MB/s (x64 host, opt-level s).
- `tools/re/respawn_timing.py [--plugins DIR]`: F9 and death -> respawn timelines (C1_2).
- c47gfx_texrep(16..27): QPC timers (file, decode, engine upload, GL, world upload), PNG bytes, misses, cache hits /
  writes / time.

## Findings (C1_4 menu -> level, mission scene; warm file cache; shared machine, +-30 %)
| setup | load | worst "not answering" |
|---|---|---|
| fresh GOG copy (OpenGL renderer, no plugins) | 0.70-0.74 s | 0.16 s |
| mod install, no plugins (mod level packs) | 0.74-0.99 s | 0.2-0.5 s |
| mod, no plugins, packs STORED instead of deflated | 0.91-1.16 s | (no gain) |
| mod, no plugins, the fresh C1_4.zip | 0.62-1.00 s | |
| mod, no plugins, no DisablePAL/DisableDXT in Hitman.ini | 0.67-1.01 s | |
| mod, c47hud + c47turn only | 0.77-1.01 s | |
| mod, c47gfx only (build ini) | 1.03-1.26 s | 1.4-1.5 s |
| mod, c47menu only (build ini) - before | 1.8-2.8 s | 1.2-2.0 s |
| mod, c47menu only - after (rating + font fixes) | 0.9-1.0 s (some runs 2.1: engine script setup) | |
| owner's 019 preset (graphics_new, hd_textures) - before | 10.7 s (x3) | 9.3-9.9 s |
| owner preset, TextureReplace=0 - before | 5.7 s | 3.3 s |
| owner preset - after, first load (cache empty) | 8.3 / 10.0 s | 5.1 s |
| owner preset - after, cache filled | 2.2-2.8 s (sampler runs 3.8-4.9) | 1.9 s |
C1_2 owner preset: before 8.5 s, after (cached) 2.6 s; fresh 0.31 s. C3_1 owner: before 20 s (busy machine), fresh 0.59 s.
(more rows: .tmp/res/summary.txt in the worktree, JSON per run in .tmp/res/)

Where the time went (owner preset, before): texrep timers for the whole route (menu + laptop + C1_4): 963 textures
replaced, 150 MB of PNG read in 0.25 s, **PNG decode 7.0-8.9 s**, GL work ~0.6-0.9 s, engine world uploads 0.6-0.9 s.
The decoder inflated bit by bit (one Huffman bit per loop). Now: 10-bit lookup tables + 64-bit bit buffer + per-filter
unfilter loops (in game 7-9 s -> 2.7 s), and the cache: each PNG decoded once into TextureFolder\cache\<name>.c47t
(raw BGR / BGRA + header with the PNG's size and write time; a changed PNG is re-decoded). C1_4's set = 887 files,
331 MB on disk (all 3218 textures would be ~1.4 GB; only textures the player's levels load get cached).
c47menu during loads (sampler): rating.rs load_level scanned the whole object table (0x40000 slots, IsBadReadPtr per
object, ~0.3-0.6 s per scan) on every engine swap while a level loaded, because its throttle used game time (0 while
loading). Now: only once the mission clock runs (> 0.5 s) and at most once per wall second. Then overlay.rs
ov_draw_pos rebuilt its 96 glyph bitmaps (wglUseFontBitmaps -> GDI GetDIBits) on every draw that changed the font
size (rt_mini draws two sizes each frame): now 4 sizes are kept.
Zip size / deflate: no measurable cost (the extra 17 MB inflate in ~0.1 s).

## Respawn (owner's 019 log, C1_4)
death 09:14:37 -> Terminatelevel 09:14:57 (engine death camera ~19 s, then the hold; owner pressed Enter at once) ->
laptop push + Alloc 1.33 s -> Pop 09:15:02 (plugin's restart steps: 2.5 s, power, 1.2 s, OK, 0.5 s) -> C1_4 Alloc 5.49 s
-> laptop again 1.34 s -> Pop 09:15:11 -> restore ~2 s -> settle ~3 s.
Fix 1 (done): DeathCamSecs=4 (default): after 4 s of game time dead, or Enter / click during the camera, the plugin
runs the failed end itself through death.rs's hold (dh_terminate on the mission object respawn.rs saw last), so the
prompt shows ~15 s earlier. Test: tools/tests/test_death_cam.py (--stock = DeathCamSecs=0 fails).
Texture cache also cuts the reload (5.5 s -> ~2 s) and both laptop loads (1.3 s each with the preset).
Not done: the plugin's own wall-clock waits on the laptop (restart.rs RS_AT 2500/1200/500 ms, checkpoint.rs 500 ms
steps) - ~4-5 s per respawn/F9; they exist for robustness (test flakes), shortening needs the saves tests re-run.

## F9 restore in place (write-up, not built)
Today F9 = full level reload (restart route) then replay of the save (positions, dead + bodies, items, scripts).
In place would mean: keep the level, put every character back (alive/dead state, position, AI state, script state
machine + its variables), remove/restore bodies, items, doors, triggers, alarms, timers, cut sequences. The engine has
no API for "un-dying" a character or resetting a script's state machine; the saves code already writes many of these
fields after a fresh load, but the fresh load is what guarantees everything it does NOT know about (script variables,
door states, triggers fired, sounds, AI memory) is at its start state. Estimate: 3-6 weeks of RE + per-level fixes, with
a long tail of "a door/trigger/guard memory is wrong after F9" bugs; risky to the saves lane. Gain after this branch:
the reload is ~2-3 s with the cache (vs ~6 s), so F9 total would drop from ~8-10 s to ~2 s. Cheaper first: shorten the
plugin's laptop waits (~4-5 s) and skip the laptop scene on a load (it is pushed and popped: 2 x ~0.3-1.3 s).
