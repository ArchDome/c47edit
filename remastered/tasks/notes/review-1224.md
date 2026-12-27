# Review of the night's merged work (branch review-1224, 84 commits, +5044 / -372), 2026-12-24

Read as one change: `git diff main...review-1224`. "Read" = from the code; "run" = seen in a test game.

**Result:** no crash, hang or clash between two helpers' work found that should keep this off main. Two older door faults next to this
night's keyhole work are fixed here. The one open point an ordinary player will meet is older than this branch: in the hotel (C3_1)
a save keeps only 128 of 241 doors.

## Fixed here
| Commit | File | What went wrong in play |
|---|---|---|
| ad198cc2 | c47menu saves.rs `doors_scan` | Doors of a level freed by an earlier load could be saved as if they were real. The door then comes back wrong (an open one closed), and the engine's open / close could be called on the freed one. keyhole.rs got its live check last night (87b6a798), the same scan in saves.rs did not. |
| cbe1751a | c47menu keyhole.rs:52 | The list took 128 candidates and dropped the freed ones afterwards. C3_1 has 241 live doors, so 113 of them could never be peeked through; elsewhere freed doors could push live ones out. Now 1024 candidates. |

Proof for the first:
- C1_4, F5 + F9 twice, plugin before the fix: 88 doors, 88, then 90, 2 of them on freed geometry (their names were garbage, so nothing
  went wrong in that run). Same route with the fix: 88, 88, 88.
- test_saves_doors now plants a copy of door 1 on a copy of its geometry. `[Saves] LiveDoors=0` (the old scan): FAIL, "door 1 open"
  (it was closed after the load) and "a freed door is not counted". With the fix: PASS (laptop).
- Whether a freed door with a readable name ever happened to the owner is not known.

Proof for the second: C3_1 with the fix lists 241 live doors (keyhole's own counter); the old list ended at 128. Not tried: a peek at one
of the doors that were missing.

## Open, by harm to the player
1. **saves.rs `MAX_DOORS` = 128: C3_1 (hotel) has 241 doors.** Counted in a test game: saves.rs finds 128 and stops. After a load the other 113
   are as the fresh level has them: opened ones closed, unlocked ones locked again. Which ones: the last in memory order. The load itself
   was not played. Older than this branch. Not changed: the door block is part of the save file and `head_ok` compares its size,
   so a bigger one drops every existing save unless the old size is read too. Proposal: 384 doors with a new file version, old size
   still accepted; or save only the doors that differ from the fresh level.
2. **npc_collide.rs:182 (being edited by others): a scripted or loaded placement can be undone.** A move of up to 10 m within 4 s of a hold is
   now taken for the engine's catch-up. A script that sets a guard's position, or a load placing him (saves.rs `place`), looks the same.
   With a wall between, he is kept on the old side; without one he runs there at 7.5 m/s. Before: 60 frames, 4 m, and only into a wall.
   Run: one C1_4 load with the shipped ini, 110 of 110 characters right after the load within 1 m of their saved spot. So it is
   not a common fault. Proposal: `place` and the like clear that character's `held` / `seen`.
3. **npc_collide.rs:85 `seg_free`: no upper limit on samples any more.** The comment says callers stay under 75, but the teleport test looks at
   x / z only: a guard moved straight up or down by H cm gets H / 8 scene queries in one frame, and a floor between puts him back
   (the second half is old). `wpos` refuses NaN and anything over 1e7, so it can't loop for ever. Read only. Proposal: a height
   change over 250 cm is a teleport for everyone, not only for held guards; a drop off a ledge stays a move.
4. **npc_collide.rs:157: held guards creep while the game is paused.** `dt` is at least 1 ms a frame although the clock stands still, and a
   held guard goes on by himself: about 1.2 m/s at 165 fps behind the pause menu, a few metres at most. Read only. Proposal:
   nothing to do when the game clock has not moved.
5. **stungun.rs:106: a man whose script does not take the sleep hit** has still been given the hit (counter 4 only), so what happens to him is
   the stock effect of a syringe hit. No such man is known. The gun does not check ammunition either (their notes say so).
6. **load_lock.rs:215:** if Windows refuses the unlock marker (queue full), keys stay dead for up to 5 s after a load. Known to its author; rare.
7. **C4_1_IndianPairedGuard.sdl** has the same "waits for a dead man" fault as the one rr_pair_death.py fixes (their notes, by reading).

Test runner, not the player:
- run_all.py: this PC's RUN_ALONE tests now share the processor with up to four Linux lanes. Tests that judge wall-clock time may turn flaky.
- LINUX_OK.txt lists 353 tests after one pass each in a lane. A lane's PASS counts for a ship, though it is Wine with software
  rendering; a lane's failure is always judged again on Windows. Fine for logic, weak for pictures and timing.
- test_hunt_walls.py: `c47menu_npc_probe` answers 2 for "no scene", which the test reads as "no wall". Its sabotage run (13 and 44
  crossings on the old code) shows the probe works, but a check "never 2" would be cheap.

## Switches
- A missing key gives: [Stungun] Enabled 0, [Window] FullscreenFallback 0, [Saves] UnlockSwallowQueue 1, [Keyhole] LiveDoors 1, [Saves]
  LiveDoors 1 (new). C47_TEX_BOOST is off unless set. All as intended.
- On by default, new in play: stun_gun, pair_death, dodge_cooldown (features.ini). Off = patch not applied / hook not installed.
- [Hunt] ChaseDirect=1 now means "C4 levels only" (it meant everywhere). The scripts and hunt.rs agree on it.
- FullscreenFallback waits for the owner. The real fix (asking for the real size) is always on.

## Do the pieces fit together?
- The full build (`worktree_setup.py`, all levels) went through on the merged branch. C4_1's Guard.sdl holds the hunt and the dodge patch,
  C4_1_ColumbianPairedGuard.sdl the pair patch, being.sdl the sleep state. This was open in guards-1224.md.
- No address is hooked by two plugins that was not before. The stun gun's slot (player vtable +0x818) is touched by nothing else.
- pair_death: the dying, dead, strangled and sedated states swallow the partner's message, so no dead man walks.
- c47gfx `focus::early`: feared to run before the renderer's imports are filled in. The start-up records looked at (034, 035, 038) show the
  renderer already loaded at 0 ms, and a new thread can't start before Windows is done loading. Sound.
- first_person.rs: `fp_follow_cam` follows the drawn body, which moves evenly on every frame, so its limit (10 cm + 1 cm per ms)
  holds at any frame rate. Clock comparisons are signed or start over after a gap.
- death.rs grace, load_lock.rs marker, laptop.rs signed ages, hints.rs own-stack skip, the pointer audit's 14 fixes, playtest.rs
  wglDeleteContext hook, c47gfx PNG / LUT bounds: read, sound.
- run_all.py: a test handed back by a lane always gets its Windows run, also when this PC's chain has already finished.

## Were checks weakened?
No. The changed tests are stricter or follow a decided change:
- 11 tests take the pistol by name instead of the third row (the syringe took that row).
- death_cam, death_prompt, death_reload test the hold on the body, so they set GameOverScreen=0; that is not what ships. test_game_over part 3
  covers the shipped respawn offer. test_respawns follows Q50 (laptop page).
- death_cam and game_over press Enter at 2 s instead of 1 s (the 1.5 s grace; test_death_grace checks it).
- npc_collision gives the guard 3 s more for one leg: he runs the last 2 m now instead of jumping them. Reason in the test.
- fp_look_snap: limit 0.8 cm instead of a first draft's 0.5; the faults were 2.3 to 62 cm.
- cut_chats, inventory_key, armory_traces, crash_report, jump, saves_lock_bridge check more than before.

## Door counts
Real doors with live geometry, counted in test games: C1_2 3, C1_4 88, C2_2 61, C3_1 **241**, C5_1 121. Other levels not counted.
C5_1 is 7 under the limit of a save: before ad198cc2 eight freed doors would have pushed a real one out.

## Runs for this review
All headless; plugin = this branch unless it says otherwise.
- test_saves_doors: PASS (laptop); with the old scan FAIL (this PC). test_keyhole: PASS 16/16, with both fixes.
- C1_4, two F5 + F9 rounds: old plugin (2 freed doors found after the second) and new (none). Alive, both loads done.
- C1_4, one F5 + F9 with the shipped c47menu.ini (collision on): 110 of 110 characters at their saved spot.
- Static: test_linux_lanes, test_lint_plugins, test_plugin_units, test_run_all_why, test_run_all_queue_timeout, the static parts of
  test_pair_death, test_dodge_cooldown, test_cut_chats: PASS. lint_plugins.py: warnings only.
- test_guard_patch_stack C4_1: stopped by my 120 s limit, no result (it passed for its author; the full build covers the shipped switches).
- Not run after the two fixes: the other save tests, test_signatures (no new engine function is called).

## Coverage
- Read closely: all of the plugin diff; rr_dodge.py, rr_pair_death.py, rr_close_hunt.py, rr_water_walls.py; features.ini, the build_mod.py diff,
  build_launcher.py; run_all.py, lanes.py, headless.py, ship.py, remote.py diffs; the diffs of the existing tests; the new tests
  death_grace, death_log, snapshot_ctx, saves_guard_state, hunt_walls, pair_death, dodge_cooldown, stungun, fullscreen_start,
  geom_guard_log, fp_look_snap.
- Skimmed: rr_hunt_ai.py and rr_sleep.py outside the changed parts, test_fp_move_snap, the texture picture tools, tools/linux/*.sh,
  minigun-jade-1224.md, linux-wine.md.
- Not looked at: how any of it looks or sounds; the installer.

## Left open by the authors (from their notes)
test_jungle_chase stopped after 2 of 8 directions; test_signatures not finished on the walls-water build; `mutate.py fullscreen_start`;
both guard `--stock` runs in the game; the sewer drops in C1_2 / C1_3; what writes the byte behind the Jade Figurine crash.
