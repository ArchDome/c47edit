# Death, 2026-12-24 (branch worktree-agent-ab6d274424b36c755)

## What the owner saw in 042 (Feedback log, "Hitman died" -> "Terminatelevel")
| time | level | camera ran | ended by |
|---|---|---|---|
| 12:28:40 | C1_4 | 4.1 s | DeathCamSecs=4 ran out (then he said "the cutscene didn't get a chance to play out") |
| 12:31:41 | C1_4 | 0.2 s | a press (nothing else ends it that early): most likely the click he was shooting with |
| 12:36:13 | C1_4 | 4.0 s | DeathCamSecs=4 ran out |
| 13:10:51 | C4_2 | 0.3 s | a press, the same way |

**The grace period fixes the 0.2 / 0.3 s deaths. It does
not change the other two, and the first of those is the one he commented on: that is the 4 s limit** (the engine's own camera is ~19 s).

## 1. Death camera skipped by the shooting click (death.rs)
- Accept (Enter / Space / E / left click) cuts the camera only 1.5 s of game time after the death (CUT_GRACE_S), and only as a
  fresh press: a button down at the death, or pressed during the grace, counts again after its release (DH_DOWN, DH_STALE;
  cleared on focus loss).
- With a menu up over the camera the press goes to the menu (it used to be swallowed as a skip; with game time stopped the
  grace would never have run out).
- test_death_grace.py (new).

## 2. Garbage health in the log (playtest.rs)
- hero_live(): the cached 47 only while his first dword is still the player vtable. Every reader goes through it: health, the
  position line and the overlay. (The F12 snapshot was never at risk: it looks 47 up afresh first.)
- The subtitles window pointer (SUBS) is cached the same way: same check.
- Not affected: death.rs, rating.rs (both ask suspicion.rs sus_hero, which checks the vtable).
- test_death_log.py (new; test export c47menu_pt_test_hero). The garbage did not come up by itself in the headless death on
  the old build, so the red run plants a freed 47.

## 3. Frame-grab thread and the GL context (playtest.rs, plugin audit)
- RenderOpenGL.dll's wglDeleteContext import now waits for a running copy (at most 2 s), then forgets the pixel buffer (a new
  context can get the old handle value). test_snapshot_ctx.py (new) calls the import on the game thread; a real display mode
  change is not tested.
- For tests: remote.call / plugin_call suspends every other thread of the game while the call runs. Anything that waits for
  another thread must run through game_thread_call (the first version of this test failed on that, not on the plugin).

## 3b. Crash report prints the two Jade Figurine spots (playtest.rs cr_spots)
- HitmanDlc +0x22074c ("rItem") and +0x23c4a4 (the type table's "r" row): 16 bytes each as hex and text, then "as shipped" or
  "CHANGED". VirtualQuery before each read; only for the HitmanDlc with link time 0x3a27b1fa (GOG clean = test install = 042).
- test_crash_report.py blanks the row's "r", takes a report and puts it back.

## 4. test_respawns red on main: the check was stale, the game is right
- The run is Professional, where a death offers no respawn. Since Q50 (dd1ec0a4) such a death is not held on the body: the
  laptop's mission-failed page comes by itself. Three runs of the old test on main's plugin: default = laptop pushed, page up
  (c47menu_gameover state 2), "held" red; F5 first = the same (no save on Professional); GameOverScreen=0 = PASS.
- No recorded pass after Q50: the ledger's last one is 12-23 08:17 at 8470e0ed, before the merge (09:28). The 10:47 run at
  e21467d9 has no test_respawns row (last_run.txt: CUT, test budget used up).
- The test now asks for the laptop page. **test_death_cam, test_death_prompt and test_death_reload were red on main for the same
  reason**: they test the hold itself, so their plugin copies now have GameOverScreen=0 (as test_death_wait since Q50).
- test_death_cam part B and test_game_over part 2 pressed Enter 1 s after the death; now 2 s (the grace).

## Q50, point by point (merged into main 12-23 09:28, dd1ec0a4; QUEUE.md still says claimed)
| Owner's point | State |
|---|---|
| After the death camera, waited or skipped, go to the laptop's mission-failed screen | done, for a death with no respawn to offer |
| Same after the C2_2 nuke | done (test_game_over_nuke) |
| Failure text faster | done: 2.25-2.5 s instead of 8.0 s |
| No white "mission failed" text on the death screen | done; the respawn line still shows when a respawn is offered |
| "Load save" and "Restart mission" buttons | done; "Load save" loads the newest save of the mission, grey when there is none |

Open, not started:
- main has no golden picture for test_game_over (goldens are per machine): copy
  C47-wt/gameover/tools/test-results/goldens/PC47/game_over, or run the test once with --bless and look at it.
- probe_gameover_crash round 5 (6th death + Restart in one game): Restart mission did not start a mission within 60 s
  (notes/gameover.md). Not looked into.

## For the owner
1. How long should the death camera run when you press nothing? Now 4 s, then the laptop. The game's own is ~19 s
   ([Menu] DeathCamSecs, 0 = the game's own). 4 s was chosen when the wait before a respawn was the complaint.
2. On Easy / Normal with a save, a death still stops on the body with "Enter = respawn ... / Backspace = give up" instead of
   going to the laptop. Keep it, or always go to the laptop (whose "Load save" does nearly the same)?

## Test results
- Red on the unfixed code, green now: test_death_grace (red on main's build: camera over 0.27 s after the death); test_death_log
  ("47 died, health -4142893" on this build without the vtable check); test_snapshot_ctx (returned with the copy running, on this
  build without the hook); test_respawns, death_prompt, death_reload (red on main, see 4).
- test_death_cam: green after its new "held 2 s" bound was corrected (it demanded more than 2.00 s and measured 2.00).
- Green: game_over, game_over_nuke, death_wait, death_no_save, rating_screen, saves_respawn, snapshot_stall, crash_report.
- test_playtest_debug: red whenever an earlier test left a save in the test install, since fe734760 (F12 copies the newest save,
  and the test read <snapshot>_save.json as the snapshot). It now skips that file; green on the re-run.
  test_playtest_level_label.py globs the same way: not checked.
- The grace, game-over and hold tests ran before the last playtest.rs changes (crash report spots); death.rs is unchanged since.
- Not run on the fixed plugin: snapshot_hud, the other rating tests, death_music, c2_2_dog_death, mission_failed_text,
  quick_restart, playtest_level_label.

## Next step
Run those, then the golden for test_game_over, then round 5 of probe_gameover_crash.
