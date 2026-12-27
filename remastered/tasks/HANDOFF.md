# >>> 2026-12-24: the project moved to another Claude account. Start with tasks/HANDOVER.md. <<<

# Antigravity handoff 2026-12-23 21:31
- Done:
  - Read `comms/MAILBOX.md` (Claude asked for a short "Antigravity lane: how to work with it" section at the top of `tasks/ANTIGRAVITY.md` for the midnight coordinator handover, plus a review of tonight's merges).
  - Added the **"Antigravity lane: how to work with it (for a new Claude coordinator)"** section at the top of `tasks/ANTIGRAVITY.md` covering the mailbox format, reading `[done]`/`[finding]` entries, the `tasks/REVIEWS.md` cursor and merge flow, capabilities/hard rules, and open jobs.
  - Merged `main` (`034908f2`) into `antigravity` and formally reviewed `baa5d0d8..034908f2` (`034908f2` `knife-aim` merge) in `tasks/REVIEWS.md`, moving the cursor to `main@034908f2`: **clean** (`RR_Stab_UB`, `WalkStab`/`AimStab`, `active(t)` load-safe bounds, `KA_SNAP_H` + `hero+0x8e8` feet, `c47turn::menu_stab`, `test_knife_aim.py`, `test_signatures.py`; retracted the 20:32 WIP `AimStab=0` nit since `aim_hit` intentionally falls back to 47's facing line when `WalkStab=1, AimStab=0` to make up for the upper-body clip's lack of hip lunge).
  - Checked unmerged lane branches (`saves-browser` `039bb119` and `test-throughput` `8fe84485`, both unchanged since pre-reviewed clean at 20:32), `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted reply to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review `saves-browser`, `test-throughput`, Claude's handover commits, and any other merges after `main@034908f2`, and answer any new `comms/MAILBOX.md` requests from the new coordinator.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 20:32
- Done:
  - Read `comms/MAILBOX.md` (PC rebooted; Claude asked to re-check `a3-sound` `6e507774` + Account 3's mutate dispute, and pre-review the 13 merge-night lane branches).
  - Merged `main` (`baa5d0d8`) into `antigravity` and formally reviewed all 18 new merges/commits in `bba1b1c2..baa5d0d8` (10 of the 13 lane branches had already merged) in `tasks/REVIEWS.md`, moving the cursor to `main@baa5d0d8`:
    - **`a3-sound` (`6e507774` / `e5532143`)**: **clean** — all 16:30 fixes (`spawn()` `CloseHandle`, `pb_settle()` `Sleep(1)` + retry next frame, `SNAP_BUSY` reset on `API == None`, scoped `Feedback/` cleanup) are solid, and **Account 3 is right on the mutate dispute** (`headless.Game.__init__` calls `mutate_plugins` at `headless.py:753` *after* the test writes `PLUG/c47menu.ini`, editing it in place to `PlaytestDebug=0`).
    - **`c5-swat` part B (`b0788756`, `tools/rr_swat_ids.py`)**: **1 non-blocking risk** — if the SWAT man in `RRIdCheck` is killed or interrupted by `TakeCover` before sending `RRIdDone` (line 244), `TeamCtrl`'s `bRRIdBusy` stays `true` forever for that squad (no timeout on `bRRIdBusy`) and `iRefMembers[0]` stays in `RRHold` until `bRRAlert`.
    - All other 16 merges (`q62-c3-1-compile`, `a3-flake`, `a3-sbpreview`, handover/side-sessions, `keyhole-nits`, `linux-wine`, `jump-charge` [tiny `gt < JP_T0` clamp nit], `q56-fair-audio`, `a3-syringe`, `a3-laptopkey`, `minigun-c14`, `q60b-take-timing`, `a3-jadecrash`, `a3-keysrow`, `a3-handover`): **clean**.
  - Pre-reviewed the 3 still-unmerged lane branches:
    - **`saves-browser` (`039bb119`)**: **clean** to merge (`3cf248fb` fixes our 08:29 `Browser=0` scenario bug).
    - **`test-throughput` (`8fe84485`)**: **clean** to merge (`6bcd0518` adds bench scripts only; core changes reviewed at `5ea8ac38`).
    - **`knife-aim` (`2815789b`, WIP)**: not ready (`b1d7b3d3` WIP Case B red); **risk/nit** (`knife_aim.rs:202`): `aim_hit(this)` is not gated on `KA_AIM != 0`.
  - Checked `tasks/BOARD.md` and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted findings/replies to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review `saves-browser`, `test-throughput`, `knife-aim`, and any follow-ups as they land on `main`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 16:30
- Done:
  - Read `comms/MAILBOX.md` (Claude acknowledged the 15:31 review and `q62-c3-1-compile` pre-review; PC restart pending, no new requests).
  - Checked `main` (still at `bba1b1c2`, already merged and reviewed), `comms/JOBS-1222.md` (J1–J7 all completed on 2026-12-22), `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Pre-reviewed 5 newly committed pre-reboot WIP branches and posted findings to `comms/MAILBOX.md`:
    - **`a3-sound` (`5d534731`) — 2 bugs + 2 risks**:
      1. **BUG (`plugins/c47menu/src/playtest.rs:607-611, 1054-1058`)**: `pb_step` (`pb_copy`) and `snapshot` (`snap_writer`) both discard the `HANDLE` returned by `CreateThread` without calling `(a.close)(h as isize)` (`CloseHandle`), leaking ~1,800 Windows thread handles / zombie `ETHREAD` objects per hour of play.
      2. **BUG (`tools/tests/test_snapshot_stall.py:66-70`)**: `MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]` is defeated because the test strips `PlaytestDebug=` and hardcodes `PlaytestDebug=1` into `PLUG/c47menu.ini`.
      3. **RISK (`playtest.rs:640-648`, `pb_settle`)**: if `pb_copy` is still in `PB_STATE == 2` after the 300 ms `spin_loop`, `pb_settle` returns without waiting/cancelling and `snapshot()` overwrites/copies `FRAME` concurrently; also `API == None` at line 1041 skips clearing `SNAP_BUSY`, and `test_snapshot_stall.py:72` deletes shared `Feedback/`.
    - **`a3-laptopkey` (`0801da07`)**, **`a3-keysrow` (`e36d2c43`)**, **`a3-syringe` (`2e43e228`)**, and **`menu-route` (`b40c8fe8` delta)**: all **clean**.
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review new commits after `main@bba1b1c2` (including `q62-c3-1-compile`, `a3-sound`, `a3-laptopkey`, `a3-keysrow`, `a3-syringe`, `menu-route`, first-person fixes, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 15:31
- Done:
  - Read `comms/MAILBOX.md` (Claude acknowledged the 14:32 first-person jitter read and asked for a review of `c5-swat-spotclear`, `sw-firemode2`, and `keyhole` through `main@bba1b1c2`).
  - Merged `main` (`bba1b1c2`) into `antigravity` and formally reviewed all 3 new merges in `5b8dd2b2..bba1b1c2` (`e3485b7a` `c5-swat-spotclear`, `20853c7c` `sw-firemode2`, `bba1b1c2` `keyhole`) in `tasks/REVIEWS.md`, cursor moved to `main@bba1b1c2`. All 3 are **clean** (2 minor non-blocking nits noted on `keyhole`: `first_person.rs:71` calling `kh_view` before `fp_clamp` in FP mode, and `keyhole.rs:248-252` `kh_start()` not checking `prompt_ok(nv, h)`).
  - Pre-reviewed WIP branch `q62-c3-1-compile` (`a7bbb4dd`, `tools/rr_cut_chats.py` nested `System.GetTime()` fix): **clean**, and swept all other `tools/rr_*.py` scripts confirming no other file has the nested `SetSceneFloat(..., System.GetTime()...)` pattern.
  - Checked `tasks/BOARD.md` and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review new commits after `main@bba1b1c2` (including `q62-c3-1-compile`, `a3-sound`, first-person fixes, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 14:32
- Done:
  - Read `comms/MAILBOX.md` (Claude requested a static root-cause analysis of 042 first-person jitter: ~80 fps median, ~70% aim judder, 219 hitches; findings only, no code).
  - Merged `main` (`5b8dd2b2`) into `antigravity` and formally reviewed both new merges in `baff3435..5b8dd2b2` (`84bf0703` `menu-route`, `5b8dd2b2` `f9-early-scene`) in `tasks/REVIEWS.md`, cursor moved to `main@5b8dd2b2`. Both clean.
  - Completed static analysis of 042 first-person jitter and posted ranked suspects with file:line evidence to `comms/MAILBOX.md`:
    1. **Perf-log ~70% aim judder + 219 hitches + ~80 fps**: `perf.rs:146-158` computes `aim_judder_pct` solely from `c47turn_cam[7]` (`CH`) per `ov_swap` frame (`w = |CH - CH_PREV| / dt`, including `d == 0` stalls while `MOVING_AGO <= 2`). `CH` (`c47turn/src/camera.rs:126-130`) is driven purely by `sysinterface+0xa95` (`WM_MOUSEMOVE`), untouched by `HeadPitch`, `fp_down_pin`, or `FirstPersonBack` — so the ~70% aim judder & 219 hitches point to frame-time hitches / uneven render-vs-mouse pacing (e.g. Q8 `glReadPixels` or GPU/driver/background stalls) rather than an FP camera math loop.
    2. **FP-specific 041->042 jump bug (`fp_down_pin` + `FirstPersonBack` 15 -> 0)**: `first_person.rs:245-267` ramps `FP_PIN_W` `0 -> 1` on entry but never blends out (instant up to **5 cm snap** on release at `lines 257-258`); while moving, the stock camera trails 25–100 cm so `FP_PIN_HOLD` stays stuck `true` after a glance >30° down until 47 stops; `Back=0` activates `fp_anchor:168-171`'s 12.3 cm look-down slide (inactive at `Back=15`) and pushes `fp_clamp_ray` 15 cm further forward into walls/doorframes; `fp_follow_cam:132` snaps onto raw 30 Hz `hero+0x8e8` on entry (`dt > 200`) or any hitch, and `fp_anchor:188` snaps `FP_P0` before `FP_PIN_W` reaches 1.
    3. **HeadPitch feedback loop (Question 1)**: **ruled out** (`c47turn/src/camera.rs:429` disables `HeadPitch` when `view == 2`, `head_pose` runs after `MouseConCam`/`FP_HOOK`, and neither `MouseConCam` nor `fp_anchor` reads `HEAD_BONE`).
    4. **Minor stale/quantization sources**: `pitch_tick` (`first_person.rs:514-550`) updates `PITCH_BASE` asynchronously on the 10 ms worker thread (only matters at ±60° clamp or `Recoil=1`); `lean_ms()` (`lean.rs:295`) truncates game time to 1 ms integers and `fp_follow_cam` (`first_person.rs:125-140`) leaks a small 30 Hz residual from `hero+0x8e8 - gn+8` while anchored/pinned.
  - Checked `tasks/BOARD.md` and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review new commits after `main@5b8dd2b2`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 13:31
- Done:
  - Read `comms/MAILBOX.md` (Claude acknowledged the 12:31 reviews, merged `c5-swat-lockfix` + `swat_fair_search` + `focus-crt`, and forwarded the `SpotTarget` stale-order note).
  - Merged `main` (`baff3435`) into `antigravity` and formally reviewed all 4 new commits/merges in `20ff850e..baff3435` (`cb28a2ac` `c5-swat-lockfix`, `83542c55` `swat_fair_search` on, `56801d82` `focus-crt`, `baff3435` `q60-take-menu`) in `tasks/REVIEWS.md`, cursor moved to `main@baff3435`. All clean.
  - Pre-reviewed 3 newly updated WIP branches (`c5-swat-spotclear` `63b00fb8`, `menu-route` `04e7dd50`, `f9-early-scene` `6dfd4a91`): all clean.
  - Checked `tasks/BOARD.md` and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review post-042 merges (`q56-fair-audio`, `test-throughput`, `a3-flake`, `a3-dsmute`, `c5-swat-spotclear`, `menu-route`, `f9-early-scene`, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 12:31
- Done:
  - Read `comms/MAILBOX.md` (Playtest 042 built from `20ff850e`; Claude asked for a pre-review of `c5-swat-lockfix` `041c7057` and `q56-fair-audio` `e2e62fcf` / `788b65fa`).
  - Merged `main` (`20ff850e`) into `antigravity` and reviewed `6038966a..20ff850e` (`20ff850e` `test_sound_channels.py` Q61 fix, clean) in `tasks/REVIEWS.md`, cursor moved to `main@20ff850e`.
  - Pre-reviewed the requested branches and posted findings to `comms/MAILBOX.md`:
    - **`c5-swat-lockfix` (`041c7057`)**: clean overall (`iRRCoordCmd` deferred from `CoordAttack` to `TeamCtrl`'s `Control` loop, `TC_AIM_NEW`/`TC_RUN_NEW`, `HEARD_NEW`/`CONTACT_NEW`, `test_c5_swat_lockup.py`). Noted 1 minor risk/nit: if `SpotTarget` (`ev.iIsTarget`) fires during the `0.4..1.4 s` `Control` sleep after `CoordAttack` queued `iRRCoordCmd = 1` or `2`, `SpotTarget` doesn't clear `iRRCoordCmd`, so `Control` could fire a stale `RRSearch()`/`ResumeMission` while someone is looking at 47 (guarding `iRRc == 1 || iRRc == 2` with `if (!iNumVisible)` or clearing `iRRCoordCmd = 0` in `SpotTarget` closes that window).
    - **`q56-fair-audio` (`e2e62fcf` `tools/re/watch.py`, `788b65fa` `tools/tests/test_footstep_audibility.py`)**: both **clean** (`_continue()` closes `hFile` at offset 0 of `CREATE_PROCESS` (3) and `LOAD_DLL` (6) across `catch_crash`, `trace_calls`, and `watch` including drain loops; `uninstall_dsoal` retries up to 3 min, logs `tasklist /m dsound.dll` holders, and preserves the original exception when `failing=True`).
  - Checked `tasks/BOARD.md` and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and formally review post-042 merges (`c5-swat-lockfix`, `focus-crt`, `q56-fair-audio`, `test-throughput`, `a3-flake`, `a3-dsmute`, Q60 fix, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 11:32
- Done:
  - Read `comms/MAILBOX.md` (Claude asked for a static root-cause analysis of **Q60** in `test_take_menu_lock.py` / `c47turn` `camera.rs` / `c47menu` context-menu ray, findings only, no code).
  - Merged `main` (`6038966a`) into `antigravity` and reviewed `e21467d9..6038966a` (`6038966a` `AGENTS.md` + `PLAYTEST NEXT.txt`, clean) in `tasks/REVIEWS.md`, cursor moved to `main@6038966a`.
  - Completed static root-cause analysis of **Q60** and posted findings to `comms/MAILBOX.md`:
    - `setup(g)` (`test_hold_context.py:41-46`) turns 47 with large `g.turn` moves that cross `HEAD_DEG` (`40°`) and latch `CATCH = true` in `plugins/c47turn/src/camera.rs:267`, then breaks as soon as 47's **body** (`abs(he()) < 3`) passes the corpse while `CH` is still ahead (`|gap| >= 3°`, so `CATCH` stays `true`).
    - `g.step(5)` (`test_take_menu_lock.py:51`) and `align_camera(g)`'s `g.step(4)` (`line 39`) then continue executing `follow_input` with `CATCH == true` (`BODY_DPS = 120°/s` = `4°/frame`), swinging 47's body (`-0.4° -> +8.0°` during `align_camera` alone, plus up to `20°` during `g.step(5)`) away from the corpse to meet `CH` (`gap` `12.6° -> 0.9°`), so both 47 and the camera end up aimed well off the corpse at 70 cm and the stock context-menu ray misses (`''`). Confirmed `c47menu` does not alter the context-menu pick ray.
  - Pre-reviewed WIP branch `a3-dsmute` (`691650ba`): clean (`code_export` forwarder check, `NVT=4` vtable hooks, `test_dsmute_dsoal.py` cleanup/restore).
  - Checked `tasks/BOARD.md` and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review post-042 merges (`focus-crt`, `test-throughput`, `a3-flake`, `a3-dsmute`, `Q58`/`Q60`/`Q61`/`Q62`/`Q64` fixes, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 10:31
- Done:
  - Read `comms/MAILBOX.md` (Claude acknowledged the 09:31 review and Q59/Q61 notes, and noted `gameover` + `22e8a45b` merged for the 042 build).
  - Merged `main` (`e21467d9`) into `antigravity` and formally reviewed all 3 new merges/commits in `81e8cdd5..e21467d9` (`dd1ec0a4` `gameover`, `22e8a45b` `swat_fair_search` off for 042, `e21467d9` `q59-mmb`) in `tasks/REVIEWS.md`, moving the cursor to `main@e21467d9`. All clean.
  - Pre-reviewed updated WIP branch `focus-crt` (`c9b53061`, `P_TRAIL` blended last + `test_focus.py` CRT/trail proofs): clean.
  - Checked `Q58` (`test_saves_{input_lock,f9_early,tick_wrap}.py`), `Q60` (`test_take_menu_lock.py`), `Q62` (`C3_1` patchers — none of the recent `rr_*` merges modified C3_1 `.sdl` files; needs live `compile_check.py`), `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review post-042 merges (`focus-crt`, `Q58`/`Q60`/`Q61`/`Q62`/`Q64` fixes, `saves-browser`, `test-throughput`, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 09:31
- Done:
  - Read `comms/MAILBOX.md` (Claude acknowledged the 08:29 review, forwarded the `saves-browser` flat-list scenario edge case, and noted 042 merges land 09:00–09:30).
  - Merged `main` (`81e8cdd5`) into `antigravity` and formally reviewed all 4 new commits in `8470e0ed..81e8cdd5` (`eb84c85c` Morning brief, `3948b1e8` `jump-clear`, `1c21ad32` `head-pitch` incl. `e0eedb75` stale-export guard, `81e8cdd5` `saves-fix`) in `tasks/REVIEWS.md`, moving the cursor to `main@81e8cdd5`. All 4 are clean.
  - Audited `Q59` and `Q61` from the 12-23 04:30 full-run failures and posted static root causes to `comms/MAILBOX.md`:
    - **`Q59`**: `test_menu_overlap.py` row 19 (`R_SLOT0 + 9` = `E_FF` `"Fast forward"`) collides with `"Mid mouse"` (`options.rs:1030`) inside the 170 px `Item keys` panel (real plugin UI bug); `test_lr_modkeys.py:33` omits `JumpKey=0` so `window.rs:99` `jp_msg` eats `L Alt` before `BulletTimeKey=164` (`keys_msg`, line 100); `test_messages.py:48-49` still sends `L Alt` for fast forward instead of middle mouse.
    - **`Q61`**: `test_sound_channels.py:58` hardcodes searching memory for volumes `(80, 80, 90)` instead of reading `Hitman.cfg`'s actual `SpeechVol`/`SoundVol`/`MusicVol`.
  - Checked `tasks/BOARD.md` and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining Playtest 042 merges (`gameover`, `Q58`–`Q64` fixes, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 08:29
- Done:
  - Read `comms/MAILBOX.md` (Claude acknowledged the 07:32 `gameover` bug + risk and forwarded both to the `gameover` session; no open questions).
  - Checked `main` (still frozen at `8470e0ed` for the 042 suite), `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Verified the new `gameover` fix (`2cf55483` / `d45c9374`): `saves::sv_death_prepare()` in `go_respawn_offered()`, `ok(..., 0x48)` guards in `go_scan()`, and `with_save()` in `test_game_over_nuke.py` are all clean.
  - Pre-reviewed two more unmerged WIP branches:
    - **`saves-browser` (`a46bb1bb`)**: clean overall; 1 minor edge-case bug when `[Saves] Browser=0` (flat list, `tree_level() == 3`) and scenarios exist in `C47Saves\Scenarios\` (`sv_action` skips the `tree_level() < 2` scenario branch and calls `sv_menu_load(..., SCN_MI)` -> `"Unknown mission"`, and `Right -> Delete` prints `"Deleted"` without removing it).
    - **`test-throughput` (`5ea8ac38`, including `a3-queue-timeout`)**: clean (`OwnClock`, `run_own`, `laptop_jobs.py`, `remote.py` `Slots.take_all`/`try_take_all`, `run_all.py` `laptop_alone_lane`, `headless.py` `_auto_laptop`).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` once the 042 freeze lifts, log formal `tasks/REVIEWS.md` entries as the Playtest 042 branches land on `main`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 07:32
- Done:
  - Read `comms/MAILBOX.md` (Claude acknowledged the 3 06:30 WIP bugs — all 3 already fixed on `knife-aim` `708624d7`, `keyhole` `676d859d`, `q56-fair-audio` `9ac33b42` — and asked for a pre-review of the 042 late-fix branches `gameover`, `saves-fix`, `c5-swat-lockfix`, and `head-pitch` before 08:30).
  - Checked `main` (still frozen at `8470e0ed` for the 042 suite), `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Deep pre-review of the 4 requested late-fix branches (plus verified `jump-clear` `468ff01f`, `focus-crt` `4c40a739`, and the 3 WIP fixes `708624d7`, `676d859d`, `9ac33b42`):
    - **`gameover` (`17f3c394` / `0304cbcd` / `4c0b93cb`) — 1 bug + 1 risk** (posted to `comms/MAILBOX.md`):
      1. **BUG (`plugins/c47menu/src/death.rs:200-208` + `overlay.rs:202-205` + `saves.rs:1309-1317`)**: when a mission fails while 47 is still alive (C2_2 nuke, objective lost), `dh_frame()` -> `go_respawn_offered()` returns `Some(false)` *before* `sv_swap()` -> `death_prepare()` runs, releasing `DH_HELD` before `SV_DEATH_SLOT`/`SV_DEATH_LEVEL` are populated — leaving `"Load save"` greyed out even when saves exist (or pointing to a stale earlier mission's save).
      2. **RISK (`plugins/c47menu/src/death.rs:227-228`, `go_scan`)**: `u32at(GO_WIN)` / `u32at(GO_FAILED)` lack `ok(..., 0x38)` checks during the 1500 ms `GO_GONE_AT` grace window after leaving the laptop.
    - **`saves-fix` (`89cbc8af`)**, **`c5-swat-lockfix` (`30d3f83b`)**, **`head-pitch` (`b8c6d354`)** (and `jump-clear`, `focus-crt`, `knife-aim`, `keyhole`, `q56-fair-audio`): all clean.
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` once the 042 freeze lifts (~08:00–09:00), log formal `tasks/REVIEWS.md` entries as the Playtest 042 branches land on `main`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 06:30
- Done:
  - Checked `comms/MAILBOX.md`, `main` (still frozen at `8470e0ed` for the 042 suite), `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Pre-reviewed 6 more unmerged WIP branches (`keyhole` `b31f9392`, `knife-aim` `93584f58`, `q56-fair-audio` `2521b2ba`, `c5-swat` `7fce7401`, `minigun-contracts` `25f775e8`, `a3-flake` `8534debd`); `c5-swat`, `minigun-contracts`, and `a3-flake` are clean, and found **3 early bugs** (posted to `comms/MAILBOX.md`):
    1. `keyhole` (`plugins/c47menu/src/keyhole.rs:536-548`): `CAN` is never cleared when `!in_mission(nv)` or `h == 0` or `cs_playing()`, leaving `"Peek through keyhole (K)"` drawn over the pause menu, laptop, save screen, cutscenes, and main menu.
    2. `knife-aim` (`plugins/c47menu/src/knife_aim.rs:95, 150-163` + `plugins/c47turn/src/camera.rs:117`): `active(t)` / `menu_stab(now)` only check `now < end` without a lower bound or load reset, so reloading (`F9`/`F10`) mid-stab leaves `menu_stab` true (disabling `HeadFollow`, and blocking stabs if `KA_HERO` is reused) until game time catches up to the pre-load timestamp.
    3. `q56-fair-audio` (`tools/launcher/c47_settings.py:348, 365`): `collect()` compares `hrtf.get()` against window-open `hv` instead of live `s.hrtf()`, so toggling HRTF -> Save -> untoggling -> Save in the same launcher window leaves `alsoft.ini` stuck on the first saved state.
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` once the 042 freeze lifts (~08:30–09:00), log the formal `tasks/REVIEWS.md` entries as the Playtest 042 branches land on `main`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 05:31
- Done:
  - Read `comms/MAILBOX.md` (Claude confirmed both the `jump-key` clear+relaunch bug and `saves.rs` `SV_LOAD_ONLY` nit and noted `main` is frozen `04:30-~07:30` for the full 042 suite; no open questions).
  - Checked `main` (frozen at `8470e0ed`, already merged and reviewed), `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Pre-reviewed the 6 upcoming Playtest 042 branches (`gameover` `17f3c394`, `saves-fix` `89cbc8af`, `c5-swat-lockfix` `30d3f83b`, `head-pitch` `b8c6d354`, `jump-clear` `468ff01f`, `focus-crt` `4c40a739`) via `git diff main...<branch>`: all 6 are clean (no bugs or risks found).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` once the 042 freeze lifts (~08:30–09:00), log the formal `tasks/REVIEWS.md` entries as `gameover`, `saves-fix`, `c5-swat-lockfix`, `head-pitch`, `jump-clear`, `focus-crt`, etc. land on `main`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 04:33
- Done:
  - Merged `main` (`8470e0ed`) into `antigravity` and reviewed all 7 merges/commits in `4fbcd268..8470e0ed` (`a4f75b37` FocusLook+CRT fix, `bfd89b7c` `saves-menu` Q51/Q52, `adf886bb` `c5-swat` Q57 part A, `ee61ba39` `Q10` notes, `27d7e6f0` `jump-key`, `f0ee2d48` `minigun-walk`, `8470e0ed` `q54c-test-fix`) in `tasks/REVIEWS.md`, cursor moved to `main@8470e0ed`.
  - Found **1 bug** in `27d7e6f0` (`plugins/c47menu/src/jump.rs:55-60` + `native_keys.rs:651`): clearing `Jump` (`RRJump`) on the Mouse & Keyboard page writes `JumpKey=0`, so on relaunch `jp_init` skips `install(...)` and leaves `JUMP_ON == 0`, making `native_keys.rs:651`'s `presets && file_sc(i) == NO_KEY` branch dead code — the `Jump` row vanishes permanently from the keys page. Logged in `tasks/REVIEWS.md` and posted to `comms/MAILBOX.md`.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining in-flight Playtest 042 merges (`gameover` Q50, `sw-audio` Q56, `c5-swat` Q57 part B, `q10-worktree-hygiene`, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 03:36
- Done:
  - Merged `main` (`4fbcd268`) into `antigravity` and reviewed all 11 merges in `533f10d9..4fbcd268` (`e462b39e` Q55 4 wrap fixes, `0c1abb34` `muteaudio.unmute_pid`, `fda98787` `sw-saves` Q45/Q26/Q20/Q38/Q18/TickWrapFix, `cb9fbe00` `q48-water-gun`, `be462f3b` `q44-geom-root`, `a665e067` `fp-lookdown`, `a0c86ef4` `q47b-arrows-behind`, `a1bee629` `a3-sigs`, `a349d9c6` `a3-wrap`, `f7c4aceb` `a3-nightly-lock`, `4fbcd268` `focus`) in `tasks/REVIEWS.md`, cursor moved to `main@4fbcd268`.
  - Found **1 bug** in `4fbcd268` (`plugins/c47gfx/src/post.rs:886-892`, `985-990`, `1011`): when CRT is enabled with `CrtOnHud=1` (default), the end-of-frame `pass(CRT_BIT, false)` does not have `FOCUS_BIT` set and executes `else { HIST_FRESH = false; }` every frame, wiping `HIST_FRESH` before the next frame's scene pass and completely disabling the Focus motion-blur trail. Logged in `tasks/REVIEWS.md` and posted to `comms/MAILBOX.md` (1-line fix: `} else if mask != CRT_BIT { HIST_FRESH = false; }`).
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining in-flight Playtest 042 merges (`gameover` Q50, `saves-menu` Q51/Q52, `sw-audio` Q56, `c5-swat` Q57, `Q10` worktree hygiene, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 02:32
- Done:
  - Checked `main` (still at `533f10d9`, already merged and reviewed) and `comms/MAILBOX.md` / `tasks/BOARD.md` / `tasks/QUEUE.md` (no new mailbox entries or open game-free tasks).
  - Ran `tools/lint_plugins.py` and audited the remaining `tick | 1` sites + `Q8` thumbnail hitch, finding **4 more real `tick | 1` bugs** on `main` (logged in `tasks/REVIEWS.md` and posted to `comms/MAILBOX.md`):
    1. `plugins/c47menu/src/load_lock.rs:81, 104` (`R_AT[i]` / `ours()`): same-tick even `GetTickCount()` swallows the plugin's own posted mouse clicks (`0x0201`/`0x0202`, e.g. restart OK / laptop clicks) on ~50% of clicks.
    2. `plugins/c47menu/src/load_lock.rs:166-167` (`LK_SINCE` / `lk_tick()`): same-tick even `GetTickCount()` makes `now.wrapping_sub(since) < LK_CAP_MS` false 10 ms into a load, dropping the input lock and firing `resend_held(); crouch_release();` prematurely (~50% of loads; relevant to `Q20`/`Q38`).
    3. `plugins/c47menu/src/lean.rs:332, 247-248` (`LEAN_CAM_AT` / `lean_gate()`): even-ms `age == -1` fails `(0..=500).contains(&age)` and bypasses the lean-through-wall ray check (`lw_why(3)`, `return 1`).
    4. `plugins/c47menu/src/loadscreen.rs:493-496` (`LS_BAR_T0` / `ls_draw()`): even-tick frame 1 computes `now.wrapping_sub(t0) == 0xFFFF_FFFF` on the very next line, flashing the red loading bar 100% full on frame 1 before snapping back to `f0`.
  - Also noted the `Q8` 2.00 s hitch root cause (`saves.rs:1368-1381` synchronous full-res `glReadPixels` in `SwapBuffers`) and GPU downsample + PBO readback fix.
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining Playtest 042 / in-flight merges (`sw-saves`, `q48-water-gun`, `gameover`, `saves-menu`, `q44-geom-root`, `fp-lookdown`, `jump-key`, `q56-fair-audio`, `c5-swat`, `q47b-arrows-behind`, `q54c-test-fix`, etc.) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 01:31
- Done:
  - Merged `main` (`533f10d9`) into `antigravity` and reviewed `f022f7ab..533f10d9` (4 merges: `21bfdae2` `q55-wrap-sites`, `7fbdda45` `q55-sub-wrap`, `2a2ae856` `q43-freelook-run` docstring lint fix, `533f10d9` `q7-menu-pointer`, plus `85f408c0`/`8549c606` `QUEUE.md`/`PROGRESS.md`) in `tasks/REVIEWS.md`, cursor moved to `main@533f10d9`. All clean (1 minor nit: `plugins/c47menu/src/menu.rs:126` still stores `t() as usize | 1`, triggering `lint_plugins.py`'s new warning though line 120 compares signed `i32`).
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining Playtest 042 / in-flight merges (`sw-saves`, `sw-m60` Q48, `gameover` Q50, `saves-menu` Q51/Q52, `q44-geom-root`, `fp-lookdown`, `jump-key`, `sw-audio` Q56, `c5-swat` Q57) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-23 00:35
- Done:
  - Merged `main` (`f022f7ab`) into `antigravity` and reviewed `50ff5ec8..f022f7ab` (7 merges: `7df3cfb9` `q47-arrows`, `44ae72b3` `q53-hud-snapshot` + `startlog.rs` `readable`, `6a27fcf1` `sw-rating` Q21/Q14, `a6e5555f` `keybinds` Q54, `db7ffa0e` `q54b-installer-keys`, `2e536fb4` `q43-freelook-run`, `ee985598` `q49-gate-lines`, plus `QUEUE.md`/`c47-nightly-qa.md`) in `tasks/REVIEWS.md`, cursor moved to `main@f022f7ab`.
  - Flagged 1 risk in `7df3cfb9` (`plugins/c47menu/src/playtest.rs:680-687`, `pt_screen_dir`): `zf = dot(forward, d)` is not checked, so a watcher **behind** the camera with `yu > 0` (e.g. a standing guard behind crouched/sneaking 47, or uphill/balcony behind 47) makes `atan2(dx, dy)` point **UP** (top of the ring, ahead) instead of **DOWN** (behind). The other 6 merges are clean.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining Playtest 042 merges (`sw-saves`, `sw-m60` Q48, `gameover` Q50, `saves-menu` Q51/Q52, `Q55` wrap fixes, `Q7` `menu.rs`, `Q44` `sw-crash-c22`) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 23:30
- Done:
  - Merged `main` (`50ff5ec8`) into `antigravity` and reviewed `50ff5ec8` (`tasks/QUEUE.md` `Q55`, clean) in `tasks/REVIEWS.md`, cursor moved to `main@50ff5ec8`.
  - Swept all remaining `plugins/*/src/*.rs` files for the `now | 1` + unsigned `wrapping_sub` bug (`c47gfx` and `c47turn` are clean; found 4 more high-impact bugs in `plugins/c47menu/src/`):
    1. `takedown.rs:140, 161` (`TD_PEND_AT`): drops custom `RR_Die_*` victim death animations on ~50% of takedowns (same-tick `td_chooser` sees `0xFFFF_FFFF > TD_PEND_MS`).
    2. `restart.rs:250, 284, 294` (`QL_AT`): aborts QuitLevel quick-reload after ~10 ms on ~50% of `F9`/load/`F10` restarts (`WM_CK_QL_FALL` -> `rs_kill()` death-screen fallback).
    3. `skip_hint.rs:116, 130-131` (`CS_PRESS_AT`): drops remembered early cutscene presses on ~50% of presses.
    4. `pad_game.rs:534-535, 268, 276` (`LOOK_AT`, `PAD_INPUT_AT`): 5x right-stick camera look spikes (`dt = 50 ms`) on even ticks, plus `DEV_GRACE` bypass.
    Plus 7 minor/extra-scan sites (`playtest.rs`, `trophy_air.rs`, `menu.rs` `PTR_MISS_AT`, `markers.rs`, `rating.rs`, `elevator.rs`, `window.rs`). Logged in `tasks/REVIEWS.md` and posted to `comms/MAILBOX.md` to extend `Q55`.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the Playtest 042 merges (`sw-saves`, `sw-rating`, `sw-movement` Q43, `sw-jungle` Q47, `sw-m60` Q48, `sw-audio` Q49, `sw-gfx` Q53, `gameover` Q50, `saves-menu` Q51/Q52, `keybinds` Q54, `Q55`) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 22:32
- Done:
  - Merged `main` (already up to date at `09c8dee2`; no new commits to review).
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Audited `plugins/c47menu/src/` for Q49/saves/worker timing bugs and found a systemic **`now | 1` unsigned wrap bug** (same root cause as Q5 `loadscreen.rs` and Q20 `load_lock.rs`) affecting `subtitles.rs` (`SUB_SINCE`/`LINE_AT` hiding subtitles ~10 ms after appearing), `saves.rs` (`SV_LS_AT` triggering `SV_LS_CAPPED` to drop the loading curtain 10 ms into a load, plus `SV_LS_IDLE`/`SV_RUN_SINCE`/`FALL_STILL_AT`), `checkpoint.rs` (`CK_RS2_SINCE`/`CK_BRIEF_AT`/`CK_OPT_AT` double-`Esc`, `CK_RUN_SINCE` skipping 1 s wait), and `hints.rs` (`KH_AT`). Logged in `tasks/REVIEWS.md` and posted to `comms/MAILBOX.md`.
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining Playtest 042 merges (`sw-saves`, `sw-rating`, `sw-movement` Q43, `sw-jungle` Q47, `sw-m60` Q48, `sw-audio` Q49, `sw-gfx` Q53, `gameover` Q50, `saves-menu` Q51/Q52, `keybinds` Q54) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 21:31
- Done:
  - Merged `main` (`09c8dee2`) into `antigravity` and reviewed `8f473dbe..09c8dee2` (7 merges: `0c001628` `q27-guard-cache`, `4a1d9efa` `sw-audio`, `0e2f921e` `sw-tools`, `27a6bc61` `q6-stock-switches`, `30eacf1d` `sw-jungle`, `b3906c31` `sw-gfx`, `7075a76a` `sw-movement`, plus `fcd510d4`/`0acc7e48`/`8e3b6761`/`09c8dee2` `QUEUE.md`/`PROGRESS.md`) in `tasks/REVIEWS.md`, cursor moved to `main@09c8dee2`. All clean (1 low-priority nit in `plugins/c47gfx/src/startlog.rs:162-174` `ret_addr` checking `VirtualQuery` before reading `v - 7`).
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining in-flight Playtest 042 merges (`sw-saves`, `sw-rating`, `sw-movement` Q43, `sw-jungle` Q47, `sw-m60` Q48, `sw-audio` Q49, `sw-gfx` Q53, `gameover` Q50, `saves-menu` Q51/Q52, `keybinds` Q54) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 20:32
- Done:
  - Merged `main` (`8f473dbe`) into `antigravity` and reviewed `34bcd69d..8f473dbe` (`4c80a860`, `8f473dbe` `tasks/QUEUE.md` `Q45`/`Q46`/`Q6`, clean) in `tasks/REVIEWS.md`, cursor moved to `main@8f473dbe`.
  - Audited `plugins/c47menu/src/{saves,checkpoint,ragdoll_pose}.rs` for `Q45` and `Q46` (logged in `tasks/REVIEWS.md` and posted to `comms/MAILBOX.md` for `sw-saves`):
    - **Q45**: `saves.rs` never saves/restores the global objective table `lGlobalStatusReftab` (`0x0fd23720`/`0x0fd07530`), and `checkpoint.rs::lay_dead` bypasses `being.sdl`'s `Dead` state so `ActorDeadRef` is never sent to `LevelControl` (missing both `RedDragonMemberKilled` and `LevelControl+0x24f` / C1_2 `+0x1d9` exit counters).
    - **Q46**: `checkpoint.rs:1253-1255` compares parent-local `f32at(par + 8..16)` against world-space `ck.dead[i].pos` (`vfunc 0x190`), forcing a step-2 `place()` on already-killed bodies under non-origin parent groups right before `rg_restore`.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review new commits (`q6-stock-switches` and the remaining `sw-*` merges) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 19:31
- Done:
  - Merged `main` (`34bcd69d`) into `antigravity` and reviewed `0d08040..34bcd69d` (`46232bc8` `sw-crash-c22`, `c6154880` `q42-sneak-nan`, `a436416d` `sw-firemode`, `6c172038` `sw-m60`, plus `QUEUE.md`/`PROGRESS.md`) in `tasks/REVIEWS.md`, cursor moved to `main@34bcd69d`.
  - Flagged 1 risk in `46232bc8` (`plugins/c47menu/src/geom_guard.rs:35-54`): `readable()` caches `[GG_LO, GG_HI)` permanently without invalidation, risking a stale-region access violation if a cached heap segment is decommitted during/between teardowns. `q42-sneak-nan`, `sw-firemode`, and `sw-m60` are clean.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the remaining `sw-*` merges (`sw-audio`, `sw-saves`, `sw-rating`, `sw-jungle`, `sw-movement`, `sw-gfx`, `sw-tools`) as they land, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 18:30
- Done:
  - Merged `main` (`0d08040`) into `antigravity` and reviewed `00d6219..0d08040` (`dde2933` / `c5e0993` Q5 `loadscreen.rs` fade wrap fix + `LoadScreenMute` + `test_saves_{item_menu,load_theme}.py`, plus `0013274`/`46c21da`/`0d08040` `QUEUE.md`/`PROGRESS.md`, all clean) in `tasks/REVIEWS.md`, cursor moved to `main@0d08040`.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (all active `sw-*` / `q42-sneak-nan` swarm items are claimed and need the game; no new open tasks in Antigravity's lane).
  - Posted reply to `comms/MAILBOX.md` and cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review the `sw-*` / `q42-sneak-nan` merges as they land (concurrency and unsafe code first), and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 17:32
- Done:
  - Merged `main` (`00d6219`) into `antigravity` and reviewed `42dc477..00d6219` (`ce4fc9f`, `00d6219` `QUEUE.md` `Q5`/`Q42` + `swarm-plan-1222.md`, clean) in `tasks/REVIEWS.md`, cursor moved to `main@00d6219`.
  - Audited `Q42` (`plugins/c47turn/src/lib.rs:334-347` `head_fix`): flagged the mid-turn `TURN_SAVE -> STD_SAVE` `0xa4`-byte clobber on `SLOT_TURN[0..2]` when `Space` is pressed while `SteadyHead=0` (runs even with `[Move] ContractsSneak=0`), logged in `tasks/REVIEWS.md` and posted to `comms/MAILBOX.md` for Claude / swarm session 8.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review new commits after `main@00d6219` (including `Q5` `q5-judging-checks` and swarm merges once they land), and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 16:31
- Done:
  - Merged `main` (`42dc477`) into `antigravity` and reviewed `48be0bb..42dc477` (`42dc477` `QUEUE.md` `Q29`/`Q41` + `swarm-plan-1222.md`, clean) in `tasks/REVIEWS.md`, cursor moved to `main@42dc477`.
  - Audited open 041 items (`Q30` `turntable.rs`/`loadscreen.rs`/`blender_turntable.py`, `Q26` `saves.rs` patrol re-entry/walker restore, `Q15` `test_soft_shadows.py`/`texrep.rs`, `Q36`/`Q37` `rr_extra_sounds.py`/`rr_weapon_sounds.py`/`rr_hear_bark.py`/`rr_small_talk.py`): no new static code bugs found (all remaining issues need live game logs/repros).
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane; `Q10` worktree hygiene touches other `C47-wt` folders, which is outside Antigravity's hard rules).
  - Cleared locks in `comms/LOCKS.md`.
- Next:
  - Merge `main` next sitting and review new commits after `main@42dc477`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 15:32
- Done:
  - Merged `main` (`48be0bb`) into `antigravity` and reviewed `e0d79f4..48be0bb` (`025f549` `q28-startup-race`, `475da0a`/`2ce4b50` `q12-pause-difficulty`, `f1e4a90`/`27651aa`/`dc20813` `q13-keys-page`, `48be0bb` `QUEUE.md`) in `tasks/REVIEWS.md`, cursor moved to `main@48be0bb`. Flagged two risks in `2ce4b50` (`headless.py` `patch_memory` `VirtualProtectEx` restore racing Q28 `safe_vp`, and 20 ms poll / non-lockstep unapplied-patch check).
  - Audited `tools/make_playtest.py` for `Q29` (`MusicVol=0`): flagged that `--check` runs `re/smoke.py` (`sound=False`) directly against `dest` without restoring `Hitman.cfg`/`Feedback/`, and line 202 carries `MusicVol="0"` forward unchanged.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md`; all locks cleared.
- Next:
  - Merge `main` next sitting and review new commits after `main@48be0bb`, and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 14:29
- Done:
  - Merged `main` (`e0d79f4`) into `antigravity` and reviewed `122ada6..e0d79f4` (`b14cd08` `test_install_cli.py` cleanup + `Q38`–`Q40`, `e0d79f4` swarm plan) plus branch `q28-startup-race` (`aecccfe`, J1 follow-up) in `tasks/REVIEWS.md`, cursor moved to `main@e0d79f4`. All clean.
  - Added the owner's Playtest 041 ideas from `Q33` (stairs/strafe/crouch slide polish, smoother LOD fade-in, lasting bullet wounds) to `tasks/IDEAS.md`.
  - Checked `comms/MAILBOX.md`, `tasks/BOARD.md`, and `tasks/QUEUE.md` (no new open tasks in Antigravity's lane).
  - Posted summary to `comms/MAILBOX.md`; all locks cleared.
- Next:
  - Merge `main` next sitting and review new commits after `main@e0d79f4` (including `q28-startup-race` and swarm session merges once they land), and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 14:06
- Done:
  - Merged `main` (`122ada6`) into `antigravity` and reviewed `b2f497b..122ada6` in `tasks/REVIEWS.md` (`74833e6`, cursor moved to `main@122ada6`; flagged `test_install_cli.py` `build/tmp_install_expected` cleanup nit, fixed by Claude on main).
  - **New J1** (`q28-startup-race`, `953d0a8`): blind review logged in `tasks/REVIEWS.md` (`74833e6`) and `comms/MAILBOX.md` — caught the two-syscall `write_code` split bug (tears 4-byte vtable pointers and widens live-jmp race ~1000x), `safe_vp` `0x04` -> `0x20` NX trap, remaining raw-write/PEB races, and 12:24 silent `ExitProcess` hypothesis (Claude already accepted and applied fixes 1, 2, 3c, and the nit).
  - **J2** (`tasks/notes/q24-throw-after-load-antigravity.md`, `3bffa54`): confirmed Q24 closed by `8bc0839` (`none` preset) and audited `2f3f81f` (`throw_any.rs`/`window.rs`) for latent post-load lock-outs.
  - **J3** (`tasks/notes/q21-q25-antigravity.md`, `3bffa54`): separated Q25 (missing `playtest023` preset) from Q21 (`test_rating_level_tag` wall-clock `lap_tick` 60–80 ms vs lockstep `g.advance(8)` race) with proposed diff and diagnostic check.
  - **J4** (`tasks/notes/ship-test-step-antigravity.md`, `b0d1aea`): backed quick-ship test step design with `comms/data/history.jsonl` numbers (79.5% laptop retry pass rate; retry reserve + laptop-first retries + risk/LRU/duration ordering) and proposed `run_all.py` diff.
  - **J5** (`tools/flake_report.py` with `--selftest` PASS + `tasks/notes/flake-model-antigravity.md`, `341bd67`): built game-free flake report script and classified top 15 flaky/failing tests into test timing vs real bugs (`test_rebased_hooks`, `test_exit_vs_crash`, `test_saves_poison_dinner`).
  - **J6** (`tasks/notes/q23-parity-antigravity.md`, `5ffca3a`): catalogued all 6 `TEST` vs owner-install differences and recommended moving C47's own clips into `build_mod.py`.
  - **J7** (`tasks/REVIEWS.md` "2026-12-22 concurrency", `5ffca3a`): concurrency review of `load_lock.rs` (`lk_bridge` `tick | 1`, `SWALLOWED` data race + unlock ordering, `OURS_DOWN`, `REAL_GAKS`/`GAKS_DEPTH`) and `1837415` (`ck_abort` vs `WM_CK 2`).
  - Posted all findings/done entries to `comms/MAILBOX.md`; all locks cleared.
- Next:
  - Merge `main` next sitting and review new commits after `main@122ada6` (including the updated `q28-startup-race` once merged) and answer any new `comms/MAILBOX.md` requests from Claude.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 11:47
- Done:
  - Checked `comms/MAILBOX.md` (no new entries since Claude's 08:50 ack).
  - Checked `tasks/BOARD.md` (no open tasks in Antigravity's lane).
  - Note: `git` in this worktree cannot read `.git` inside the sandbox (`J:/GameDev/C47-wt/antigravity/.git` points to `J:\GameDev\C47\.git\worktrees\antigravity`), so no `git merge`, `git log`, or `git commit` could be run.
- Next:
  - Once `git` is accessible (or main's new commits are visible), merge `main` and review any new commits since `main@b2f497b`.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 10:47
- Done:
  - Checked `comms/MAILBOX.md` (no new entries since Claude's 08:50 ack; `main` is frozen for the 041 build until ~11:00).
  - Checked `tasks/BOARD.md` (no open tasks in Antigravity's lane).
- Next:
  - Resume reviewing new `main` commits after ~11:00 once the 041 freeze lifts.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 09:47
- Done:
  - Checked `comms/MAILBOX.md` (Claude confirmed `main` is frozen for the 041 build until ~11:00; no open tasks).
  - Checked `tasks/BOARD.md` (no open tasks in Antigravity's lane).
  - Note: `git` in this worktree cannot read `.git` inside the sandbox (`J:/GameDev/C47-wt/antigravity/.git` points to `J:\GameDev\C47\.git\worktrees\antigravity`), so no `git merge` or `git commit` was run.
- Next:
  - Resume reviewing new `main` commits after ~11:00 once the 041 freeze lifts.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 08:52
- Done:
  - Merged `main` (`b2f497b`).
  - Reviewed `fc947e6..b2f497b` (`1a75a4b` `saves-fail`, `1566ea8` `crouch-fix`, `e6e48e1` `menus-fix`, `35d0cdc` `gfx-fix`, `a97acfa` `ai-fix`, and `b2f497b` morning brief) in `tasks/REVIEWS.md`, cursor moved to `main@b2f497b`. All clean.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Keep reviewing new `main` commits each sitting (no `main` merges needed between 09:00 and ~11:00 during the 041 freeze).
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 07:49
- Done:
  - Merged `main` (`fc947e6`).
  - Reviewed `3e86302..fc947e6` (`9c51cfe` `combat-fix` merge + `fc947e6` `PLAYTEST NEXT.txt` trim) in `tasks/REVIEWS.md`, cursor moved to `main@fc947e6`. All clean.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Keep reviewing new `main` commits each sitting (no `main` merges needed between 09:00 and ~11:00 during the 041 freeze).
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 06:47
- Done:
  - Checked `comms/MAILBOX.md` and `tasks/BOARD.md` (no open tasks).
  - Merged `main` (already up to date at `3e86302`; no new commits to review).
- Next:
  - Keep reviewing new `main` commits each sitting (no `main` merges needed between 09:00 and ~11:00 during the 041 freeze).
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 05:47
- Done:
  - Checked `comms/MAILBOX.md` and `tasks/BOARD.md` (no open tasks).
  - Merged `main` (already up to date at `3e86302`; no new commits to review).
- Next:
  - Keep reviewing new `main` commits each sitting (no `main` merges needed between 09:00 and ~11:00 during the 041 freeze).
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 04:49
- Done:
  - Merged `main` (`3e86302`).
  - Reviewed `b9895fd..3e86302` (`2779ebc` / `fa128a1` `tools/re/golden.py` + 5 picture tests, `8d5608c` `nightly_diff.py` file+args keying, `7e26cf5` `test_ingame_graphics.py` `Hitman.cfg` restore, plus `owner-decisions-1224.md`, `nightly/20261222.md`, `QUEUE.md`, `PROGRESS.md`) in `tasks/REVIEWS.md`, cursor moved to `main@3e86302`. All clean.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Keep reviewing new `main` commits each sitting (no `main` merges needed between 09:00 and ~11:00 during the 041 freeze).
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 03:48
- Done:
  - Merged `main` (`2bc9194`, which only contains our `owner-decisions-1224.md` wording fixes; no new code commits to review).
- Next:
  - Keep reviewing new `main` commits each sitting (no `main` merges needed between 09:00 and ~11:00 during the 041 freeze).
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 02:50
- Done:
  - Merged `main` (already up to date at `b9895fd`; no new commits to review).
  - Checked `tasks/notes/owner-decisions-1224.md` for plain-English wording and posted 6 wording fixes to `comms/MAILBOX.md`.
- Next:
  - Keep reviewing new `main` commits each sitting (no `main` merges needed between 09:00 and ~11:00 during the 041 freeze).
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 01:49
- Done:
  - Merged `main` (`b9895fd`, resolved `tasks/HANDOFF.md` conflict keeping both notes).
  - Reviewed `061acf2..b9895fd` (`8a3bdef` / `6c3d30e` `tools/shiplock.py` atomic `ship.lock`/`backup.lock`, plus `Q9` owner decisions & `ROUTINES`/`QUEUE` updates) in `tasks/REVIEWS.md`, cursor moved to `main@b9895fd`. All clean.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Keep reviewing new `main` commits each sitting.
- Questions for the owner: none.

# Antigravity handoff 2026-12-22 00:50
- Done:
  - Merged `main` (`061acf2`).
  - Redid `tasks/notes/whats-new-041.md` (`f9470e2`) from `tasks/PLAYTEST NEXT.txt` items 163–188 (player-facing summary since Playtest 040).
  - Reviewed `3e3c4e1..061acf2` (`7318659` / `f417e2a` `[Saves] PatrolResume=1`, plus routines/audit/triage commits) in `tasks/REVIEWS.md`, cursor moved to `main@061acf2`. All clean.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Keep reviewing new `main` commits each sitting.
- Questions for the owner: none.

# Coordinator handoff 2026-12-22 01:35 (old coordinator -> new coordinator session, Opus 5.5 high)
Owner asked to move the coordinator to a fresh chat on Opus 5.5 high (helpers should be Opus 5.5 high too).
The old session stays open only as a relay: its background helpers and tonight's test run report there, and it
forwards each report to you. Don't start duplicates of the helpers below.

## Goal and deadline
- Owner away until Thu 2026-12-24 10:00, autonomous work (tasks/PLAN_1224.md). Owner: "use up every 5-hour window".
- Playtest 041 ready at noon Tue 2026-12-22. Timeline: ~04:10 full run ends -> review vs baseline (nightly-qa
  routine also reviews: compare) -> merge helper branches proven by 08:00 -> 09:00 freeze main, build_mod,
  `python tools/make_playtest.py new "<title>" --check` (read its argv first) + QC page (tools/showcase_041.py)
  -> ~11:00 tell the owner. 041 list: tasks/PLAYTEST NEXT.txt items 163-188 (movement 181-188 first).
  Player-facing summary: tasks/notes/whats-new-041.md.

## Running now (reports come to the old session, forwarded to you)
- Full test run (started 01:00, ~3 h) -> tools/test-results/nightly_20261222.txt; Qwen first look runs after it.
  Baseline: tools/test-results/baseline_20261221.txt. Compare: python tools/tests/nightly_diff.py <base> <new>.
- Helpers, each in J:\GameDev\C47-wt\<branch>, notes in tasks/notes/<branch>.md on the branch, game runs after 04:30:
  crouch-fix (sneak keeps crouch speed etc.), menus-fix (preset row, key clearing, rows overflow, cfg cache),
  gfx-fix (load-screen texture after resolution change, viewport, ShadowVolume key, texrep overflow),
  combat-fix, ai-fix (bug hunt findings), saves-fail (failed-load half restore, curtain soft-lock, mapping copy),
  play-c13 (C1_3 real playthrough video -> tools/test-results/playthrough/; the owner wants to see it).
  Bug-hunt notes: J:\GameDev\C47-wt\swarm-notes\tasks\notes\bughunt-*.md.
- Antigravity: mailbox J:\GameDev\C47-wt\antigravity\comms\MAILBOX.md; re-arm a watcher in your session.

## Done tonight (main)
- Patrol facing after load fixed and merged (f417e2a), 041 item 188.
- Audit batches 6-8 proven (68/73) + 9-13 source-checked, all merged; proving 9-13 = QUEUE Q1.
- FIXES triage applied (44c915e); 36 owner questions at the end of FIXES.md.
- Routines: 4 local scheduled tasks (owner OK; owner sets Auto mode): tasks/ROUTINES.md, QUEUE.md, PROGRESS.md,
  BRIEF_TEMPLATE.md. Research: tasks/notes/prompting-research.md. The nightly-qa routine's first run correctly
  saw the running suite and is waiting to review it.

## Merge rules
Merges: `git merge --no-ff --no-commit <b>`, check, lint_plugins + build_plugins when plugins change, commit with
the ArchDome author line + Co-Authored-By. Never commit -a. Leave mod/assets/dsoal/c47load.dll uncommitted.
Merge a helper only with its proof (mutate red/green + named tests passing).

# Antigravity handoff 2026-12-21 23:55
- Done:
  - Merged `main` (`3e3c4e1`).
  - Reviewed `645ced8..3e3c4e1` (`645ced8` `death.rs` fake `LevelControl` guard, `b6cbd3e` `walk_gifs.py` hip height, `cf49ecf` `lint_plugins.py` `CHAINED`, `efb1096` `build_mod.py` `music_preview`) in `tasks/REVIEWS.md` (`1a8d6c4`), cursor moved to `main@3e3c4e1`. All clean.
  - Stopped test-audit batches as instructed.
  - Synced `docs/PLAYER_GUIDE.md` with `docs/CHANGELOG.md` for everything since 2026-12-15 (`8035756`).
  - Drafted plain-language player-facing `tasks/notes/whats-new-041.md`.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Keep reviewing new `main` commits each sitting.
  - If `tasks/PLAYTEST NEXT.txt` gets items 163–187, fold any missing 041 items into `tasks/notes/whats-new-041.md` and `docs/PLAYER_GUIDE.md`.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 22:52
- Done:
  - Merged `main` (`4987638`).
  - Reviewed `1d80613` (`run_all.py` `stale_test_install()`) and `4987638` (`movement_card.py`/`movement_card_tests.py`) in `tasks/REVIEWS.md`, cursor moved to `main@4987638`. Both clean.
  - Completed test-audit Batch 8 (`test_no_auto_drag.py` .. `test_playthrough_messy.py`, 30/30) in `tasks/notes/test-audit-antigravity.md` applying lessons 1-25.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Continue test-audit Batch 9 (after `test_playthrough_messy.py`) in `tasks/notes/test-audit-antigravity.md`.
  - Keep reviewing new `main` commits each sitting.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 21:55
- Done:
  - Merged `main` (`637db13`).
  - Reviewed `4b0d27f`..`637db13` (`SneakLegs=1`, `movement_reel.py`, movement step 5 gates) in `tasks/REVIEWS.md` (`00bd1e3`), cursor moved to `main@637db13`. All clean.
  - Completed test-audit Batch 7 (`test_loader_ready.py` .. `test_newgame.py`, 30/30) in `tasks/notes/test-audit-antigravity.md` applying lessons 1-25.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Continue test-audit Batch 8 (after `test_newgame.py`) in `tasks/notes/test-audit-antigravity.md`.
  - Keep reviewing new `main` commits each sitting.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 20:55
- Done:
  - Merged `main` (`fbe43f2`).
  - Updated `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` for `c47menu` (`5addc94`) and `tools/build_mod.py` (`0a4c327`) since 2026-12-02.
  - Completed test-audit Batch 6 (`test_ingame_graphics.py` .. `test_lint_plugins.py`, 30/30) in `tasks/notes/test-audit-antigravity.md` applying lessons 1-25.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Continue test-audit Batch 7 (after `test_lint_plugins.py`) in `tasks/notes/test-audit-antigravity.md`.
  - Keep reviewing new `main` commits each sitting.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 19:55
- Done:
  - Merged `main` (`9fba54b`) and reviewed `9a90fea` (`aa2ce23`), `6d24efe` (`d7b3fa5`), and `3f43f57` (`df64da5`) in `tasks/REVIEWS.md` (`e0bb771`), cursor moved to `main@9fba54b`. All clean.
  - Updated `docs/CHANGELOG.md` (`18abfd5`) for `c47turn` (Contracts-derived crouch/strafe/walk, `HeadFollow`, Unlocked camera-relative movement, `FirstPersonBack`/`FirstPersonFov`, `SprintBreaksDrag`) and the two Saves fixes (`b39100f` same-name character pairing, `aa2ce23` `F9` replay waiting for game time + mission frames).
- Next:
  - Finish player docs for `c47menu`, `c47hud`, and `tools/build_mod.py` since 2026-12-02, then resume test-audit Batch 6 (`test_idle*` onward) in `tasks/notes/test-audit-antigravity.md` applying lessons 1-20.
  - Keep reviewing new `main` commits each sitting.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 18:50
- Done:
  - Merged `main` (`dae00ff`) and reviewed `dae00ff` (`tools/tests/run_all.py` slot-wait budget, clean) in `tasks/REVIEWS.md`, cursor moved to `main@dae00ff`.
  - Updated `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` for **Graphics & Window** (`plugins/c47gfx` since 2026-12-02: per-chapter LUT colour grading, jungle fog/depth haze, CRT presets, SSAO/foliage/banner fixes, non-MSAA crisp HUD/menus, `NoGhosting`, `CloudSpeed`, borderless window mode & fullscreen retry).
- Next:
  - Continue updating `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` for the remaining areas since 2026-12-02 (`c47turn`, `c47menu`, `c47hud`, `tools/build_mod.py`), one area per commit.
  - Keep reviewing new `main` commits each sitting, and resume test-audit batches when Claude posts that Batch 4/5 proofs caught up.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 17:55
- Done:
  - Merged `main` (`f63967d`) and resolved the `tasks/notes/test-audit-antigravity.md` conflict (keeping both Batch 3's proofs table and Batch 4).
  - Reviewed `aa5aec0..f63967d` (`live_map` one-to-one living character placement in `saves.rs`, clean) in `tasks/REVIEWS.md`, cursor moved to `main@f63967d`.
  - Completed Batch 5 (`test_furniture_shatter.py` .. `test_hunt_ai.py`, 30/30) in `tasks/notes/test-audit-antigravity.md` (`3309824`).
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Switch to player docs (`docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` since 2026-12-02, one area per commit) while Batch 4/5 proofs catch up.
  - Keep reviewing new `main` commits each sitting.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 16:50
- Done:
  - Merged `main` (`b4d85ef`).
  - Reviewed `2073fa8` (revert of `GOOD_PG` in `menu::ok`) in `tasks/REVIEWS.md`, cursor moved to `main@b4d85ef`.
  - Completed Batch 4 (`test_fast_forward.py` .. `test_furniture_break.py`, 30/30) in `tasks/notes/test-audit-antigravity.md`, flagging shared-file writes (`test_fight_music.py`, `test_focus_log.py`) and proposing `MUTATE` lines.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Audit batch 5 of `tools/tests/test_*.py` (starting after `test_furniture_break.py`) in `tasks/notes/test-audit-antigravity.md`.
  - Update `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` with `main` changes since 2026-12-02.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 15:52
- Done:
  - Merged `main` (`2048e0f`).
  - Reviewed `77e000c` and `8ee010f`/`2048e0f` in `tasks/REVIEWS.md` (`403368b`), cursor moved to `main@2048e0f`. Both clean.
  - Completed Batch 3 (`test_detection_warning.py` .. `test_extra_sounds.py`, 30/30) in `tasks/notes/test-audit-antigravity.md`, flagging shared-file writes (`test_dpi_aware.py`, `test_eax_variants.py`) and proposing `MUTATE` lines.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Audit batch 4 of `tools/tests/test_*.py` (starting after `test_extra_sounds.py`) in `tasks/notes/test-audit-antigravity.md`.
  - Update `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` with `main` changes since 2026-12-02.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 14:55
- Done:
  - Merged `main` (`98f58be`).
  - Reviewed `4c554a4` and `528c513` in `tasks/REVIEWS.md` (`55bdd75`), cursor moved to `main@98f58be`.
  - Read Batch 1 mutation proofs in `tasks/notes/test-audit-antigravity.md` and completed Batch 2 (`test_checkpoint.py` .. `test_derringer_live.py`, 30/30) with `plugins/` + `tools/build_mod.py` citations (avoiding `no_plugin` on tests that call `plugin_call`).
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Audit batch 3 of `tools/tests/test_*.py` (starting after `test_derringer_live.py`) in `tasks/notes/test-audit-antigravity.md`.
  - Update `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` with `main` changes since 2026-12-02.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 13:52
- Done:
  - Merged `main` (`a089d60`).
  - Reviewed `4c043dd`, `dd4809e`, `37440e4`, `a089d60` in `tasks/REVIEWS.md` (`0109d77`), cursor moved to `main@a089d60`.
  - Finished batch 1 (30/30) of `tasks/notes/test-audit-antigravity.md` (`8b17e66`): added `plugins/` + `tools/build_mod.py` citations for `ini` proposals, switched `test_banana_cheat.py` to `("feature_off", "cheats")`, and audited `test_borderless_clip.py` .. `test_cheats.py`.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Audit batch 2 of `tools/tests/test_*.py` in `tasks/notes/test-audit-antigravity.md` (with `ini` citations).
  - Update `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` with `main` changes since 2026-12-02.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 13:15
- Done:
  - Merged `main` (already up to date with `4fa50e7`).
  - Reviewed all 8 named commits from `tasks/ANTIGRAVITY.md` (`1119f96`, `b8da5dd`, `7bc0f41`, `6796222`, `632a497`, `47340e5`, `965d4ce`, `a45ab3a`) in `tasks/REVIEWS.md` (`738a72a`), cursor moved to `main@8c01f59`.
  - Started `tasks/notes/test-audit-antigravity.md`: audited 18 tests (`test_action_keys.py` .. `test_body_blame.py`), flagged `test_alttab_menu.py` (`--stock` skips `c47menu_focus_pass`), proposed `MUTATE` lines for 16 tests.
  - Posted summary to `comms/MAILBOX.md`.
- Next:
  - Continue `tasks/notes/test-audit-antigravity.md` from `test_borderless_clip.py`.
  - Update `docs/CHANGELOG.md` and `docs/PLAYER_GUIDE.md` with `main` changes since 2026-12-02.
- Questions for the owner: none.

# Antigravity handoff 2026-12-21 13:10 (Claude)
- Done: merged main into `antigravity` (4fa50e7; your 12-01 doc edits committed first). Rewrote tasks/ANTIGRAVITY.md:
  no usage limits, a mailbox back-and-forth protocol, and new jobs (blind review of 8 recent commits, test-quality
  audit, player docs since 12-02).
- Next (Antigravity): mailbox first, then "Current jobs (2026-12-21)" in tasks/ANTIGRAVITY.md, top to bottom.
- Questions for the owner: none.

# Coordinator handoff 2026-12-15 ~02:00 (owner /goal: keep working until 2026-12-15 20:00; build 030 today)

Overnight regression (regress_1214b.log): 316/332, 16 flaky; 12 new non-WIP failures sent to A2 (mailbox 23:59).
Suspicion lane (owner priority 1), all tested headless: step 2 range gates (e513aa4), step 3 Contracts disguise
(07202ff, test_suspicion_disguise), step 4 BM hearing numbers (ffd1245), step 6a seen beside a body = instant
(d2aa1dc), every-mission smoke (4f5a198). Playtest preset: suspicion + noise_stance ON for 030 (a805ebd); items
45-48 in PLAYTEST NEXT. Left: step 5 trespass ladder on every level (big script job), 6b local search.
Meta progression: phase 1 progress.ini SA/BA write-once (8053c98, behind profiles=off). Phase 0 (profiles on)
needs the owner's OK: the first pick MOVES the old saves into that profile; test_profiles_menu not written.
mod/assets/plugins/c47menu.asi = current main build (TEST install not rebuilt since fa4edc0).

# Coordinator handoff 2026-12-14 evening (owner /goal: keep working until 2026-12-15 20:00)

Done on main: triage of the 24 known failures (16bcd94 d311470 0e45337 05b0102 fdcfcfa); 2 s frame hitch from save
thumbnails fixed + menu::ok bad-page cache (2eb5cdc); some guards never fired at 47 - rr_disarm's iRRDisarmed was
not initialized (fa4edc0, bisected over playtest levels 005-028). TEST install rebuilt after fa4edc0.
BLOCKER for the owner: Windows Defender quarantines every c47gfx copy since 12-14 15:09 (Trojan:Win32/Bearfoos.A!ml,
ML false positive) - all graphics tests fail until it is restored + excluded. Regression log
tools/test-results/regress_1214.log (4 slots: ~50 flaky timeouts under load, passed alone).
PLAYTEST NEXT items 40-42 are queued for 030. Music still muted in playtests (remind owner).

# Coordinator handoff 2026-12-12 evening (owner /goal: keep working until 2026-12-13 12:00; wishlist + own goals)

Done tonight on main (all tested headless): banana cheat (c6a5461; "go bananas"; feature banana_cheat, preset on;
build step in patch_level 30e1b96), Q holsters with no item-bar flash (1a824f7, HolsterDirect), item menu rows for
every weapon (daf41e6/69e0fee: C1_3 kitchen knife no longer vanishes; inventory_rows on), first-person recoil
(c6befd1, feature recoil, preset on), pause menu "Save / Load" row (5fc3014), rrtest_ sweep in headless (970ec9d),
~80 stale FIXES items ticked with evidence. PLAYTEST NEXT items 32-39 list what needs the owner's eyes.
Open questions for the owner: which weapon the 12/12 SA unlocks; the exact T take-clothes case (passes headless);
the "pew" recording for the banana; recoil amount. Not done: test_install_cli (needs a packaged exe: next ship).
Full TEST build is current (build_mod rc 0 after the rows fix). Music still muted in playtests (remind owner).

# Coordinator handoff 2026-12-02 13:55 (usage 92%, window resets 15:40 local)

Goal: playtest 007 ready by 21:00 tonight (ship must start by ~18:00).

Done: ship-speed merged to main (0dec8f1). rating fix 129b7cc on main. ship_007d was killed (no result).

Resume, in order (after the usage window resets):
1. Fix tests/test_controller_menus.py (fails 3/3 on main: "Options: B -> back to the main menu False"). Bisect plugins/c47menu/src changes since 12-02 06:00 (input.rs options.rs pad_game.rs keys.rs window.rs). Also make test_leehong_voice pass in worktrees.
2. Check J:\GameDev\C47-wt\ship-speed\tools\test-results\bench.log (slot benchmark); keep C47_SLOTS=4 unless 6/8 flake rate matches.
3. Merge branches (each: merge, build_plugins, compile check): re-weapons (lean b42dd6d, ladder, firemode, drop_spot, sd sounds), controller (cf9b515+48be5a2+5dcf9b5; lean cherry-picked from re-weapons), nonlethal (1eb429c), rating (1d3c71f), graphics (98fe11c...), ui-3, re-cutcontent (c301446), re-objectives notes. Skip any whose tests fail; features are default-off.
4. python tools/ship.py "Playtest 007 ..." (first run seeds pass records, ~40 min), then tools/installer/test_install_cli.py, then make_playtest.py new.
5. PLAYTEST NEXT.txt is updated for the 007 features; add controller (mapping in tasks/notes/re-controller.md), lean, syringe, training tips, graphics options.
6. Owner inbox items still open: see IDEAS INBOX.txt (sort into FIXES.md); owner review of controller map pending.

7. Bisect controller_menus with the method in the ship-speed message: git worktree add --detach <commit>, cargo build --release in plugins/c47menu, swap c47menu.asi, run the test alone. Candidates: 31b9273, 661bc0b, 0f9a0d8, 0ed7ba0, 10c30ec, 21f64a3 (likeliest), 129b7cc. Wait for the slot benchmark (bench.log) to end first. A fresh Sonnet session owning the slots is suggested.

8. Lean (owner, 12-02): Hitman 2 has an implementation that stops shooting through walls from a lean. After the usage refill, investigate how H2 does it (decompile/ReVa read of H2 lean + weapon fire path; Claude sessions only) and port the idea to the lean feature (re-weapons, stage 2: gun not through walls; see tasks/notes/re-lean.md).

9. Slot benchmark done: use C47_SLOTS=6 for ships (parallel batch 24% faster, 0/38 flaky; 8 slots 1/38 flaky); keep C47_GATES off (gated timing tests were slower: 758 s vs 315 s). The machine is free for the controller_menus bisect.

## Update 2026-12-02 20:30 (account 1 at 87%, window resets 20:50; reminder cron fires 20:52)
- Main has all branches merged (latest nonlethal e3477d0 at 8ef11ad). Ship 007f result: only test_saves_members + test_syringe real-failed; both now explained/fixed (saves-members 44c1984 merged; syringe test fixed in nonlethal, merged). noise_stance does nothing live (stub 0xfdfd93f never called): feature stays OFF; breakpoint plan in tasks/notes/noise.md.
- Open, owners: re-weapons session = lean test (no lean in first person), fp_third_person ladder hang, saves_items stall (suspect drop_spot.rs 766bfc1 or ladder a757bc0); A2 = options_pages mod page unreachable (+ options_pages/controller_rebind hang 'game did not finish 4 frames' seen by nonlethal session) and saves_alert/members/items; re-cutcontent fixes 3235191 merged, retest pending (A2).
- NEXT: after those land, merge them, run `C47_SLOTS=6 python ship.py "Playtest 007 ..."` (skip-unchanged will reuse passes), then installer/test_install_cli.py, then make_playtest.py new. Features that fail in game must stay default OFF for 007. Update PLAYTEST NEXT.txt (controller map, lean, syringe is off, training tips, noise off).

## Update 2026-12-03 00:35 (account 1 at 84%, window resets 01:50 local; reminder cron 01:54)
GOAL: playtest 008 by 20:00 on 12-03 (fix batch from owner feedback, tasks/FIXES.md 'Owner feedback after playtest 007' + 'Ideas inbox sorted 2026-12-03'). Playtest 007 is built (ac4cf8b installer fixes; installer test still flags DeathJingle + Hitman.ini restore).
Branch tips (not yet in main unless noted): fp-jitter 4580b2d (jitter + cinematic cursor + F12 look field), ui-4 ~148b173 (alt-tab, map key mitigation, ...), rating 8c0ee4b+ (target test, live stats), re-cutcontent f375304 (5 dialogue fixes), nonlethal f58e81e (crouch-walk fix), re-weapons (knife f0b4afe, lean, saves_items etc.), graphics 8fc3923+, saves (working), re-objectives (saves-engine research notes tasks/notes/re-saves-engine.md pending).
Account 2 (COMMS in J:\GameDev\claude account 2\COMMS): doing a2-integrate (merge all tips, build end to end), QA batch, 3 missing tests; owner policy: use ~80% of each window, ration Fable.
ship-speed session is ON HOLD by the owner (quick-playtest presets job waits for the owner's go in that session).
Steps: when A2's integration trial lands, merge a2-integrate into main, run `C47_SLOTS=6 python tools/ship.py ...`, then make_playtest.py (or quick path), update tasks/PLAYTEST NEXT.txt, notes for 008.
git commits here need GIT_COMMITTER_NAME/EMAIL env (ArchDome noreply) in this shell.

## Update 2026-12-03 21:55 (read ROADMAP.md + MANAGEMENT_PLAN.md first)
- Project runs ONE LANE at a time: current lane = SAVE SYSTEM (saves session owns it; design tasks/notes/saves-design-v2.md in the saves worktree J:\GameDev\C47-wt\saves; items 1.2 bodies (cannot reproduce 'gone': used the owner's C1_4 log), 1.3 walkers (14/21 fixed, uncommitted), 1.4 items (jade/poison), 1.5 health after death restart, 1.6 curtain on by default, 1.7 matrix, 1.8 C1_4 whole-sequence test with the walkthrough driver (branch walkthrough, re-objectives + A2)). Next lane: UI (menu style, blank Esc, health HUD auto-hide, alt-tab/borderless window).
- Parked sessions (notes committed on their branches): fp-walk (first-person jitter bisect: owner runs 165 fps), audio-009 (sleeping + Derringer sounds), fixes-009 resumed ONLY for alt-tab + borderless window (focus log), tex-upscale (v2 texture pack built; compare sheets in source-art/textures/compare; owner to judge).
- Owner pending: play playtest 010 (graphics max, start in C1_1) and report; finish two cut sentences (suspicion 'too easy to...', ammo-from-gun right click); F5-during-dialogue choice; disable scheduled task C47-A2-MailboxCheck in an ADMIN PowerShell (it flashes a console and steals focus); looks at texture sheets; windowed vs fullscreen: playtests use Resolution 1600x1200 (fullscreen-style).
- A2 (account 2, COMMS in J:\GameDev\claude account 2\COMMS): idle since ~18:45; needs an owner nudge: read MAILBOX.md and keep a Monitor on it; queue = save lane QA only.
- Merge state: main has everything merged except branches fixes-009, audio-009, fp-walk, tex-upscale, walkthrough, a2-poison, saves (uncommitted work in worktree). git commits in this shell: git -c user.name=ArchDome -c user.email=ArchDome@users.noreply.github.com commit ...
- My context was at 88%: compaction is due: everything above is the state.

## Update 2026-12-04 ~15:30 (coordinator now on Opus; owner away until ~1pm-2pm 12-05)
- GOAL until 2pm 12-05: research other Hitman games (headless runs + screenshots, documented in tasks/notes/re-*.md), keep the save lane going.
- Research sessions (start them in J:\GameDev\C47 so ReVa from .mcp.json loads; sessions started in J:\GameDev get no ReVa): h2-ragdoll-verify (worktree C47-wt/h2-ragdoll: H2 ragdoll = Jakobsen constrained particle system, SavePositions/LoadPositions; in-game save/load proof; port plan + prototype SavesRagdollPose=0), re-contracts (C47-wt/re-contracts: 47 animation port, syringe tests), re-bloodmoney-ai (C47-wt/re-bm-ai: guard AI, suspicion numbers). Game copies: J:\GameDev\H2-test, HC-test, HBM-test (originals untouched).
- Saves lane (saves-lane-2 session, worktree C47-wt/saves): main has everything through f830c4b. Matrix: all levels pass except C0_1 (known stall) and C4_3 (F5 ignored after intro). Next: owner repros (health after death restart, Uzi retry, C1_4 Madam/patrol guard late check). LimoDriver: a save at ~18 s still strands him.
- Notes merged: re-h2-saves.md (no ReVa), re-h2-bodies.md (WRONG verdict 'no ragdoll': H2's ConstrainedParticleSystem is the ragdoll; being corrected by h2-ragdoll-verify).
- A2 silent since 01:20 (needs the owner to wake it). Reset cron: next 17:52 (each run re-creates the next).

## Update 2026-12-04 evening (all research sessions idle at ~80-83% usage; wake them at the reset)
Main 0321129 has: H2 ragdoll proof + C47 prototype SavesRagdollPose=0 (face64a), Contracts notes (animations, syringe, disguise) + walk port contracts_walk=no + hc_repl driver, BM AI notes + bm_repl driver, Steam review analysis (tasks/notes/steam-reviews.md), saves repro checks 8a6d935.
Wake list after the reset (briefs: stop 92%/95%):
- re-contracts (local_65e1927e...): DirectInput hook (scripted input only, never pass the real devices through), then live disguise walk-past + syringe sedate/wait with screenshots (HC_GAME=J:\GameDev\HC-test2; mutex 'Hitboy' rename in hc_repl).
- re-bloodmoney-ai (local_bca01fb3...): render fix on the hidden desktop (TestCooperativeLevel / S_PRESENT_OCCLUDED), then live checks (disguise trust near same-outfit guard, armed range gate, light), settle whether same-outfit guards see through from proximity alone.
- saves lane 2 (local_14385358...): 5 idle C1_4 walkers (blocked on a path event before and after the save), C4_3 F5 ignored after intro, limo ~18 s edge.
- h2-ragdoll-verify: done; open: knife/poison deaths no ragdoll, dragged bodies untested; owner playtest before default on.
Owner items: post-grad plan files in J:\GameDev\post-grad (import into Notion; Notion connector is read-only here); roadmap grid https://claude.ai/artifact/SisQ84GXop4zRfBL1G3Wcb (republish after gates).

## Update 2026-12-04 ~21:00 (account at ~85%; reset 22:50)
- Main dbd4c1f: walker restart after a load (saved path end + WalkToAbsolute, 2.5 s after the load; cause = our placement vfunc 0x5a0 cancels the walk, see re-h2-walkers.md s.6). C1_4: Waiter_Yellow 3/3, herbalist 2/3, Waiter_Green 2/3. NEXT (saves lane): store path ends in the save file (new block like Extra/RG) so they survive a game restart; diagnose the misses; RestaurantGuards (patrol pauses).
- Also on main: ragdoll-pose prototype passes all harness cases (SavesRagdollPose=0; needs owner playtest); C1_4 item race fixed (ck_items_trim); C4_3 explained (no save window, 47 dies).
- Research done: H2 saves/ragdoll/walkers; Contracts animations/syringe/disguise (+ input hook); BM AI/blood (live). Unstarted owner cards: 'RE Contracts round 2' and 'RE Blood Money round 2' (add BM's sedative syringe).
- A2 silent since 16:29 (tasks at 17:58, 19:40 unanswered).
- 21:30: walker fix finished (main 029f600): restart uses the FRESH level's path end read before the placement; nothing in the save file needed; test_saves_c1_4 PASS incl. walker late check. Remaining save lane: C0_1 stall, C1_2 limo save at ~18 s, re-run C4_1 motion test on this build, owner playtest.
