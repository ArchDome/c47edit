# a3-hunt - reading-only logic bug hunt in the plugins (account 3, 2026-12-24)

Branch a3-hunt from swarm-next 5e5e1d9c. Scope (coordinator brief): c47hud, c47turn, c47gfx; in c47menu rating.rs,
suspicion.rs, second_wind.rs, items.rs (quick items), wheel.rs, checkpoint.rs, badass.rs, slowmo.rs, playtest.rs.
Skipped: what tasks/notes/ptr-audit-1224.md and review-1224.md cover. Read by four helper agents (one per area), each
finding checked against the code here before anything was changed. **No game was run.** "Fixed" = certain from
reading; the tests named run the changed code on its normal path, none of them makes the trigger happen.
Files others own today (not changed here, findings sent to the coordinator): saves*.rs, checkpoint.rs, death_music.rs,
data_trap.rs, npc_collide.rs, hunt.rs, the first-person draw code.

## Fixed

| Commit | File:line | Trigger | What went wrong | Tests that run it |
|---|---|---|---|---|
| 097c0dec | c47menu items.rs:467, 480 | the item menu opened and read back in the same ms | `now \| 1` stamp (Q55): now - stamp wraps, the wait ends at once | test_quick_items, test_wheel_items |
| 1eb54ff2 | c47gfx borderless.rs:67 | DisplayMode=1, then minimise / Win+D | no WS_MINIMIZE check: the icon (160x28 at -32000) moved to the centre and the full-monitor black backdrop shown | test_borderless_clip |
| 4269e866 | c47menu badass.rs ba_reset | a new mission after a finished one | PLAY_SEEN kept: the live timer showed the last run's time for the first frames | test_badass* |
| 1235fd25 | c47menu playtest.rs focus log | PlaytestDebug=1, focus change | the GetCursorInfo call sat after a `//` comment, so it never ran; also the level label kept the last level while there was no 47 | test_playtest_debug, test_playtest_level_label |
| d63191a1 | tools/lint_plugins.py check j | a call statement written after a `//` on the same line | (finds the class of the playtest bug above) | test_lint_plugins.py |
| 47a1e57b | c47menu second_wind.rs sw_draw | pause hub / laptop / menu while the second-wind window runs | the window ran on wall time while the mission was not drawn: it ended unseen. Now it stands still while CUI_FRAMES does not move for > 250 ms | test_second_wind* |
| ed571154 | c47turn camera.rs | HeadFollow with a big mouse move; F3 orbit on a new level | HeadFollow could turn past FOLLOW_MAX in one input frame; the F3 camera kept the last level's angle and took the first mouse delta across the load | test_head_follow, test_camera_* |
| 07b5cbff | c47menu items.rs wheel_tick states 1 / 3 | weapon wheel scroll at high fps | PageDown / PageUp released after one frame (6 ms at 165 fps); wheel.rs already waits for key_release_ok (2 frames, 40 ms) because one frame was lost (test_weapon_wheel 12-18) | test_wheel_items, test_quick_items |
| 9cf51c7b | c47menu playtest.rs snapshot events | an event logged by another thread after `now` was read | now - at wrapped to ~49 days and the event was left out of events_last_30s / script_log_last_30s | test_playtest_debug (snapshot path; nothing makes the race happen) |

## Sent to the owner (file owned by another session today)
- checkpoint.rs: 11 more `now as usize | 1` stamps (lines 671, 689, 715, 835, 914, 916, 937, 964, 966, 984, 1009 on
  swarm-next) + line 155's `& !1`. Patch: J:\GameDev\C47-wt\a3-scratch\hunt-checkpoint-q55.patch (built clean).
- checkpoint.rs ck_message (for playtest, see items/playtest #4 below): a load's replayed kills / hits are logged as
  new ones; fix is a `pt_rebase()` call from ck_message when a load starts.
- saves.rs:1553, 1565: two `t as usize | 1` stamps (lint_plugins WARN, Q55); store `(t as usize).max(1)`.

## Open (not certain from reading, or needs a design choice)

### c47gfx / c47hud
1. **Likely: c47hud + no widescreen fix (h1w): Options > Graphics > Ok can save the HUD's size to Hitman.ini.**
   c47gfx lib.rs:780-788 writer_hook puts the real size at si+0x19/0x1d, then calls the writer; c47hud lib.rs:273
   rewrites those two every 1 ms when they equal (cw, ch) - which without h1w is exactly what real_size returns. If the
   HUD thread runs between the put and the writer's read, "Resolution 853x480" (a mode Windows does not list) is saved,
   and the next start fails to go fullscreen unless FullscreenFallback=1. Same window in apply_hook (lib.rs:473-475)
   for windowed mode. Fix: a hold flag exported by c47hud (`c47hud_hold(1/0)`), set by c47gfx around put / writer /
   restore. Test: test_graphics_resolution never runs c47hud without h1w (part A has c47gfx only, B/C have h1w): add
   that combination, Ok several times, read Hitman.ini. Two-thread race: no unit test.
2. **Possible: post.rs:775 knows a new GL context only by its handle.** After a size switch the driver may give the new
   context the old handle value; PROGS / LUT_TEX / FBO names then belong to the dead context (black LUT, FBO bind
   fails). Fix: also rebuild when `glIsProgram(PROGS[0]) == 0` (needs a NAMES20 entry). Test: test_post_fx /
   test_post_viewport with a resolution change in the middle (none does that today).
3. **Possible: focus.rs:531 console font scale keyed on the device address only.** A new device at the old address
   (heap reuse after a size / driver change) keeps the stock 1.0 scale. Fix: key on (device, height); reading the
   height each frame needs the device to be readable on the render thread (it is the live one there, but the code
   checks ok() first: one VirtualQuery a frame). Test: test_console_font with a size change.
- Lower value: pixfmt.rs GOT_SAMPLES never reset (harmless); stencil.rs:33 BITS read once per process, not per context;
  lib.rs worker `waited += 2` per Sleep(2) makes the 120 s / 5 s give-up limits ~8x longer at 15.6 ms timer
  resolution; post.rs:15's comment says a reloaded RenderOpenGL is re-patched, but every patcher skips when
  `PATCHED == base` and install_rgl runs once (no evidence the DLL is ever reloaded).
- Checked and fine: sway.rs / cloud.rs use game-time dt; post.rs focus fade, startlog, texrep timings use wrapping_sub;
  no `now | 1` in c47gfx / c47hud; every [Window] / [Post] / [Render] / [Light] key build_mod.py writes is read under
  the same section; divisions guarded; c47hud Ctrl+= / Ctrl+- only in the game window.

### c47turn
- **F3 (possible, off by default): FootStance state survives a load.** The stance flags are not cleared when 47's
  address changes, so the first steps after a load can use the old stance. Fix: clear on the new-47 path. Test:
  test_foot_stance with F9 in the middle.
- **F4 (possible): steady turn's FROZEN survives a load** the same way (a frozen yaw from the old 47 for the first
  frames). Same fix, same place. Test: test_steady_turn with F9 while turning.

### rating / second_wind / badass
1. **Likely: a load where 47 comes back at the same address is not seen as a new 47.** rating.rs and second_wind.rs
   key "new run" on LAST_HERO / LEVEL_HERO changing. Fix: also reset them while load_running(). Test:
   test_rating_load_rider (it passes now: its loads get a new address), plus a load in the same level twice.
3. **Possible: badass KILL_MS uses wall time, not game time**, so a pause between two kills breaks a "quick kills"
   streak that the player saw as continuous, and slow-mo makes it easier. Design choice. Test: test_badass with a pause.

### items / playtest
5. **Possible: pad LB / RB item stepping skips the QI_SLOT check** (pad_game.rs:454) that the keyboard path has, so a
   pad step during a quick-item open can collide with it. Test: test_pad_mission with a quick key held (new case).
- items #3 and playtest #6 were fixed (07b5cbff, 9cf51c7b); playtest #4 is under "Sent to the owner".
