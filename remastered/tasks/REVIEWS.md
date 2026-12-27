Reviewed up to: main@034908f2

# Code & Commit Reviews (Antigravity)

Newest first. Each commit on `main` is reviewed once (with game files filtered out). Real bugs are also flagged in
`comms/MAILBOX.md`.

---

## 2026-12-23 (`baa5d0d8`..`034908f2`)
- **clean** — `034908f2` (`knife-aim` merge + `90f03e8c`/`a3d18db8`, `plugins/c47menu/src/{knife_aim,knives,lib,takedown,throw_any}.rs`, `plugins/c47turn/src/camera.rs`, `tools/{anm_crouch_port,build_mod}.py`, `tools/tests/{test_knife_aim,test_signatures}.py`, `tasks/notes/knife-aim.md`): upper-body `RR_Stab_UB` walking stab (`WalkStab=1`) and camera-aimed stab (`AimStab=1`, `ReachCm=30`). `active(t)` bounds `start <= t < end` (safe across reloads, proven by Case D); `ka_init` checks vtable/opcodes and chains cleanly after `td_init`; `aim_hit` intentionally runs when `WalkStab=1, AimStab=0` using 47's facing line to compensate for the upper-body clip's lack of hip lunge (retracting our 20:32 WIP nit); `KA_SNAP_H` + `hero+0x8e8` feet fix Case B cleanly; `c47turn::menu_stab` checks `[0]`, bit 2 of `[7]`, and `start <= now < end`; `test_knife_aim.py` and `test_signatures.py` are solid.

## 2026-12-23 (`bba1b1c2`..`baa5d0d8`) + unmerged lane pre-reviews
- **clean** — `baa5d0d8` (`a3-handover`, `tasks/notes/cli-worker.md`), `b202f4e6` (`a3-jadecrash`, `tasks/notes/a3-jadecrash.md`, `tools/scratch/probe_jade_crash.py`), `da1d690e` (`tasks/HANDOVER.md` + `tasks/notes/side-sessions/`), `d2f4d6f5` (`a3-sbpreview`, `tasks/notes/a3-sbpreview.md`): notes/handover/probe commits.
- **clean** — `f82ffde3` (`a3-keysrow`, `plugins/c47menu/src/native_keys.rs`, `tools/installer/c47rr_install.py`, `tools/tests/{test_key_presets,test_native_keys}.py`): hides `ShowStatus` (F2) when camera mode is on and drops F2 from `RECOMMENDED_KEYS` (pre-reviewed at `e36d2c43`, delta clean).
- **risk (1)** — `b0788756` (`c5-swat` part B, `plugins/c47menu/src/spotting.rs`, `tools/{build_mod,rr_swat_ids}.py`, `tools/tests/test_c5_swat_ids.py`): C5_1 SWAT ID checks by disguise, `RR_Blend` sync, cut yells, and dispatcher walkie-talkie.
  - **risk** (`tools/rr_swat_ids.py:269-280, 345-391`): if the SWAT man running `RRIdCheck` is killed or interrupted by `TakeCover` before reaching `RRIdDone` (line 244), `TeamCtrl` never receives `RRIdDone`, leaving `bRRIdBusy = true` permanently for that squad (no timeout on `bRRIdBusy`, unlike `RR_SwatIdUntil` which expires after 25 s) and leaving `iRefMembers[0]` in `RRHold` until `bRRAlert`. Easy follow-up: also allow a new check (and clear `bRRIdBusy`) once `fRRnow > Com.GetSceneFloat("RR_SwatIdUntil")`, or send `RRIdDone` on `TakeCover` / clear in `MemberDead`.
- **clean** — `5b096a7c` (`q60b-take-timing`, `tools/tests/test_take_menu_lock.py`): times `early`/`mid` from `c47turn_disguise[0]` start in game time (taking 47's position when the change starts and clamping `late = min(4.0, hold - 0.5)`).
- **clean** — `365c1cd1`, `6cc41b9b` (`minigun-c14`, `tools/rr_armory_groups.py`, `tools/tests/test_armory_traces.py`, `tasks/notes/minigun-c14.md`): `WHOLE_DEP_GROUPS = True` pulls missing parent groups (e.g. `WeaponBulletTrace_06`) for weapon deps so C1_4 minigun traces resolve, with `const FIX = False` mutate proof.
- **clean** — `d2ab7824` (`a3-laptopkey`, `plugins/c47menu/src/{camera,lappage}.rs`, `tools/tests/test_inventory_key.py`): `I` redirects to laptop/map key safely (pre-reviewed at `0801da07`).
- **clean** — `8d61930e` (`a3-syringe`, `tools/{build_mod,rr_armory_groups}.py`, `tools/tests/test_syringe_c1_4.py`): syringe restored in every mission and laptop shop (pre-reviewed at `2e43e228`).
- **clean** — `9fcb32c7` (`q56-fair-audio`, `tools/{procloop,step_waves,rr_steps}.py`, `tools/launcher/c47_settings.py`, `tools/re/watch.py`, `tools/tests/{test_footstep_audibility,test_hrtf_switch}.py`): HRTF switch, fairer footstep audibility, matched-filter step detector, `watch.py` `hFile` close fix, and `uninstall_dsoal` retry (pre-reviewed through `788b65fa`).
- **clean** (1 tiny nit) — `ba3056b3` (`jump-charge`, `plugins/c47menu/src/{camera,jump,window,lib}.rs`, `tools/tests/{test_jump,test_alt_beep}.py`): hold-to-charge jump with 60 fps game-time curve and `sys_menu_msg` swallowing `WM_SYSCHAR`/`SC_KEYMENU` (preserving `Alt+Space`, `Alt+F4`, `Alt+Enter`).
  - **nit** (`plugins/c47menu/src/jump.rs:147`): `((gt - JP_T0).max(0.0) * 60.0)` guards `expf` against a negative `gt - JP_T0` if `JP_CHARGING` were ever still `1` across a reload.
- **clean** — `016d78a5` (`linux-wine`, `tools/linux/*`, `tools/re/headless.py`): WSL/Wine lane scripts and opt-in `C47_GL_SHOT=1` (off by default; Windows behavior unchanged).
- **clean** — `80443287` (`keyhole-nits`, `plugins/c47menu/src/{first_person,keyhole}.rs`, `tools/tests/test_keyhole.py`): fixes both 15:31 keyhole nits (single `kh_view` per frame in FP + `prompt_ok` check in `kh_start`), with `FpTwice=1` mutate proof.
- **clean** — `40e2d8a0` (`a3-flake`, `tools/{remote.py,tests/QUARANTINE.txt,tests/run_all.py,tests/test_run_all_why.py}`): `run_all.why()` ledger reason, `LOCAL_ONLY` for `test_pixfmt`/`test_post_ao_bands`, quarantine `test_foot_stance`.
- **clean** — `b53fc07b` (`q62-c3-1-compile`, `tools/rr_cut_chats.py`): pre-reviewed at `a7bbb4dd`.
- **clean** — `e5532143` (`a3-sound`, incl. fix `6e507774`, `plugins/c47menu/src/playtest.rs`, `tools/tests/test_snapshot_stall.py`): `6e507774` fixes all 16:30 findings (`spawn()` closes thread handles, `pb_settle()` uses `Sleep(1)` up to 100 ms and defers `PT_REQ` if copy is still running, `SNAP_BUSY` cleared on `API == None`, `Feedback/` cleanup scoped to newly created files). Confirmed Account 3's dispute on `MUTATE`: `headless.Game.__init__` calls `mutate_plugins(plugins)` (`headless.py:673-753`) *after* the test writes `PlaytestDebug=1`, editing `PLUG/c47menu.ini` in place to `0`, so the mutate genuinely bites.
- **Unmerged lane pre-reviews**:
  - **`saves-browser` (`039bb119`)**: **clean** to merge (`3cf248fb` fixes the 08:29 `Browser=0` flat-list scenario bug).
  - **`test-throughput` (`8fe84485`)**: **clean** to merge (`6bcd0518` adds bench scripts `tp_before_after.py`/`tp_part3.py`; core changes already reviewed at `5ea8ac38`).
  - **`knife-aim` (`2815789b`, WIP)**: not ready yet (`b1d7b3d3` notes Case B red); **risk/nit** (`plugins/c47menu/src/knife_aim.rs:202`): `ka_hit` calls `aim_hit(this)` without checking `KA_AIM.load(SeqCst) != 0`, so `[Knife] AimStab=0` with `WalkStab=1` still fires synthetic `ProjectileHit` along 47's facing line out to `90 cm`.

## 2026-12-23 (`5b8dd2b2`..`bba1b1c2`)
- **clean** (2 minor nits) — `bba1b1c2` (`keyhole` merge, `plugins/c47menu/src/{keyhole,first_person,fov,overlay,window,lib}.rs`, `tools/build_mod.py`, `tools/tests/{test_keyhole,test_signatures}.py`, `tasks/notes/keyhole.md`): `[Keyhole]` peeking behind closed doors (door scan with empty-scan backoff and vtable re-check, panel normal with 45° diagonal gate, wall ray ignoring door panel `< 25 cm`, `Hitman.cfg` movement-key exit, mouse delta capture/restore, HUD hide/restore, quiet load/restart exit, prompt cleared over menus/cutscenes/loads, GL state push/pop).
  - **nit** (`plugins/c47menu/src/first_person.rs:71, 296`): in first-person mode, `fp_record` calls `kh_view(ebp)` before `fp_level` / `fp_clamp` run and then `fp_clamp` calls `kh_view(ebp)` again — gating `fp_record`'s `kh_view` on `FP_DATA.is_null() || *FP_DATA == 0` avoids running `fp_clamp` ray/anchor math on the keyhole camera position and double-counting `c47menu_keyhole[9]`/`[19]`.
  - **nit** (`plugins/c47menu/src/keyhole.rs:248-252`): `kh_start()` checks `in_mission(nv)` and `h != 0` rather than `prompt_ok(nv, h)`, so pressing `K` near a door during a cutscene or while dead starts a 1-frame peek before `kh_check` ends it.
- **clean** — `20853c7c` (`sw-firemode2` merge + `6527cb0e`/`401dc65d`/`0baa316d`/`87a88eb6`/`199886d2`, `plugins/c47menu/src/{firemode,dual_reload,lib}.rs`, `tools/build_mod.py`, `tools/tests/{test_fire_mode_toggle,test_dual_uneven,test_signatures}.py`, `tasks/notes/sw-firemode2.md`): `FireModeToggleFix=1` stub at `0xfdad40b` cleanly lets repeat `0xb` (`ToggleWeaponMode`) messages through to `0xfdad429`; `DualKeepFiring=1` drops dry-gun auto-reload requests in `dr_request` while the other gun still has rounds unless `ReloadWeapon` is pressed (`input_mgr` vfunc `0x24`, signature checked).
- **clean** — `e3485b7a` (`c5-swat-spotclear` merge + `63b00fb8`, `tools/rr_swat.py`, `tools/tests/test_c5_swat_lockup.py`, `tasks/notes/c5-swat.md`): `SpotTarget` clears queued `iRRCoordCmd` `1`/`2` (search/sweep) while keeping `3`/`4` (cover), with `--spotted` + `SPOTCLEAR` mutate proof.

## 2026-12-23 (`baff3435`..`5b8dd2b2`)
- **clean** — `5b8dd2b2` (`f9-early-scene` merge + `6dfd4a91`/`3888d77c`/`70062322`, `tools/tests/test_saves_f9_early.py`, `tasks/notes/f9-early-scene.md`): checks the briefing laptop via the engine log's `Execute Push Scene`/`Execute Pop Scene` stack (`c1_2_laptop` on top) instead of wall-clock `c47menu_laptop_up`, and splits `MSG_NOT_YET = 17` onto its own line so `mutate.py`'s `const` sabotage applies.
- **clean** — `84bf0703` (`menu-route` merge + `04e7dd50`/`b40c8fe8`/`5fec4d99`, `plugins/c47menu/src/checkpoint.rs`, `tools/tests/test_saves_main_menu_load*.py`, `tasks/{PROGRESS,QUEUE}.md`, `tasks/notes/{menu-route,saves-fix}.md`): `clicks_on(kind)` scopes click counts to the current menu screen so prior-screen clicks don't skip clicking the profile/level row; widens `is_row` y bound `395 -> 420` (with `x < 300`, keeping Credits/Cancel/Ok excluded) so C5_2's bottom row (`y ~401`) is clickable; main-menu load test wrappers now propagate `main()`'s boolean verdict into `sys.exit`.

## 2026-12-23 (`20ff850e`..`baff3435`)
- **clean** — `baff3435` (`q60-take-menu` merge + `4a1d712a`/`deaa39a0`, `tools/tests/test_hold_context.py`, `tools/tests/test_take_menu_lock.py`, `tasks/notes/q60-take-menu.md`): replaces `align_camera` with `aim_camera(g, body, off)` which waits for `HeadFollow`'s `CATCH` latch to settle (`settle()`), then aims the camera directly at the corpse bearing with adaptive gain (independent of desktop DPI), repeating if body-follow re-triggers. (Tiny nit: `moved = g2 - gap` at line 58 could use `wrap(g2 - gap)` for ±180° wrap safety.)
- **clean** — `56801d82` (`focus-crt` merge, `plugins/c47gfx/src/post.rs`, `plugins/c47menu/src/{respawn,saves}.rs`, `tools/tests/test_focus.py`, `tasks/notes/focus.md`): Focus trail blended last (`P_TRAIL`) so CRT/vignette don't feed back into the trail, plain difficulty read, and CRT test cases (pre-reviewed at `c9b53061`).
- **clean** — `83542c55` (`mod/features.ini`, not inspected per game-data filter): turns `swat_fair_search` back on after `cb28a2ac`.
- **clean** — `cb28a2ac` (`c5-swat-lockfix` merge, `tools/rr_swat.py`, `tools/tests/test_c5_swat_lockup.py`, `tasks/notes/c5-swat.md`): defers `CoordAttack` orders via `iRRCoordCmd` into `TeamCtrl`'s `Control` loop (pre-reviewed at `041c7057`; the `SpotTarget` stale-order window is addressed on WIP branch `c5-swat-spotclear`).

## 2026-12-23 (`6038966a`..`20ff850e`)
- **clean** — `20ff850e` (`tools/tests/test_sound_channels.py`): `cfg_block(text)` parses `SfxVol`, `MusicVol`, `SpeechVol`, and `MusicQuality` from `<Sound ...>` in the booted `Hitman.cfg` (failing clearly if any is missing) and scans memory for all permutations of the actual volumes + `MusicQuality` instead of hardcoded `(80, 80, 90, 1)`.

## 2026-12-23 (`e21467d9`..`6038966a`)
- **clean** — `6038966a` (`AGENTS.md`, `tasks/PLAYTEST NEXT.txt`): documents `nightly_run.py` / `ship.py` holding `ship.lock` and adds the Playtest 042 eyes-on list (items 198–240).

## 2026-12-23 (`81e8cdd5`..`e21467d9`)
- **clean** — `e21467d9` (`q59-mmb` merge + `6f03da24`/`ad58b113`, `plugins/c47menu/src/options.rs`, `tools/tests/test_{keys_page,lr_modkeys,messages}.py`): `vk_name(0x04)` -> `"MMB"` fits the 170 px `Item keys` panel at `640x480` without overlapping `"Fast forward"`; `test_keys_page.py`, `test_lr_modkeys.py` (`JumpKey=0`), and `test_messages.py` (`WM_MBUTTONDOWN`/`WM_MBUTTONUP`) all match the new `Jump=L Alt` / `FastForward=MMB` binds.
- **clean** — `22e8a45b` (`mod/features.ini`, not inspected per game-data filter): turns `swat_fair_search` off for Playtest 042 until the C5_1 lock-up fix is proven.
- **clean** — `dd1ec0a4` (`gameover` merge, `plugins/c47menu/src/{death,saves,overlay,lib}.rs`, `tools/build_mod.py`, `tools/tests/{test_game_over,test_game_over_nuke,test_death_no_save,test_death_wait,test_saves_respawn,probe_deepstack,probe_gameover_crash}.py`, `tasks/notes/gameover.md`): Q50 laptop mission-failed screen with `"Load save"` / `"Restart mission"` includes all pre-review fixes (`sv_death_prepare()` on alive-47 fail, `ok(..., 0x48)` in `go_scan()`, `max(1)` + clamped signed ticks, guarded blanked-id restore, and `test_game_over_nuke.py` waiting for `shown > shown0` across parts 1 and 2).

## 2026-12-23 (`8470e0ed`..`81e8cdd5`)
- **clean** — `81e8cdd5` (`saves-fix` merge, `plugins/c47menu/src/{checkpoint,saves,saves_menu}.rs`, `tools/tests/test_saves_main_menu_load*.py`, `tasks/notes/saves-fix.md`): removes the broken prefix-scan, guards main-menu loads by mission (`CK_MENU_LOAD` / `CK_END_LEVEL = 9` checked before `LoadDoneCheck=0`), learns `levels.ini` fingerprint -> mission on fresh mission start (`WM_SV 6`), restores `SV_DIFF`/`SV_USED`/`SV_RESP_USED` on any failed main-menu load (`sv_menu_undo`), and omits `"Right: delete"` on the load-only list (`SV_LOAD_ONLY`).
- **clean** — `1c21ad32` (`head-pitch` merge, `plugins/c47turn/src/{camera,lib}.rs`, `tools/build_mod.py`, `tools/tests/test_head_pitch.py`, `tasks/notes/head-pitch.md`): `[Camera] HeadPitch=1` (`HeadPitchUp=30`, `HeadPitchDown=40`) tilts only the head bone about the horizontal axis perpendicular to the face's post-yaw forward vector (`m[3..6]`), skips first-person/aiming/dragging/strangling/pickup/unlevel poses, and `cam_pitch(now)` checks `c47menu_fpview[12]` staleness (`VIEW_STALE = 0.25 s`, resetting `VIEW_SEEN` on reload `now < VIEW_SEEN`) so switching back to classic view eases the head level.
- **clean** — `3948b1e8` (`jump-clear` merge, `plugins/c47menu/src/jump.rs`, `tools/tests/test_jump_clear.py`, `tasks/notes/jump-key.md`): fixes the cleared-Jump-key relaunch bug by also installing the no-op stub when `cfg_scan(b"\"RRJump\"") == 0x1ff`.
- **clean** — `eb84c85c` (Morning brief 2026-12-23, `tasks/{PROGRESS,QUEUE,STATUS}.md`): adds `Q58`–`Q64` and closes merged saves/wrap items.

## 2026-12-23 (`4fbcd268`..`8470e0ed`)
- **clean** — `8470e0ed` (`q54c-test-fix` merge, `tools/tests/test_{bino_distance,key_presets,native_keys,scope_wheel_burst,scope_zoom}.py`, `tasks/notes/q54c-test-fix.md`): updates binocular tests to raise binoculars via `9` + clicks (`raise_binoculars`) on mod installs and restores `Binoculars=0x35` via `headless.cfg_keys` for `--stock`, verifying the view via corner brightness drop (`binoculars_up`).
- **clean** — `f0ee2d48` (`minigun-walk` merge, `plugins/c47turn/src/lib.rs`, `tools/build_mod.py`, `tools/tests/test_minigun_walk.py`, `tasks/notes/minigun-walk.md`): `[Move] HeavyWalk=1` / `HeavyDiagonal=1` safely detects `RifleMiniGun` via `hero` vfunc `0x78c` -> `item+0xb9` ref lookup in `ZSysMem` with `VT_WEAPON_GROUP` vtable check (no item vfunc call), restores any paced stock side slot while `HEAVY_NOW`, and keeps stock straight walk clips + diagonal walks at heavy pace.
- **bug** — `27d7e6f0` (`jump-key` merge, `plugins/c47menu/src/{jump,native_keys,window,keys_page,options,lib}.rs`, `tools/build_mod.py`, `tools/tests/test_{jump,fast_forward,key_presets,keys_page,native_keys}.py`):
  - **What's wrong (`plugins/c47menu/src/jump.rs:55-60` + `plugins/c47menu/src/native_keys.rs:651`)**: `native_keys.rs:651` tries to keep a cleared `RRJump` row (`SCode="511"`) visible on relaunch via `JUMP_ROW => crate::jump::JUMP_ON.load(SeqCst) != 0 && (nk_get(i) != 0 || presets && file_sc(i) == NO_KEY)`. However, clearing `RRJump` writes `JumpKey=0` to `c47menu.ini`, so on relaunch `jp_init` sees `k == 0`, skips `install(...)`, and leaves `JUMP_ON == 0` — making the `presets && file_sc(i) == NO_KEY` branch dead code.
  - **Why it matters**: if a player clears `Jump` (or another key takes its bind) on the Mouse & Keyboard page and restarts the game, the `Jump` row **vanishes permanently** from the keys page and cannot be rebound in-game again.
  - **Fix**: in `jump.rs:60`, also install the stub (a no-op while `JUMP_KEY == 0`) when `Hitman.cfg` has `RRJump` cleared (`cfg_scan(b"\"RRJump\"") == 511`), i.e. `if (k != 0 || cfg_scan(b"\"RRJump\"") == 511) && !mem.is_null() && install(...)`.
  - **nit** (`plugins/c47menu/src/jump.rs:120, 152`): `JP_REQ` / `JP_ARMED` store `now as usize | 1` (safe at runtime via signed `since()`, though `now.max(1)` avoids `lint_plugins.py`'s `| 1` warning).
  - The rest of `jump-key` (stub stack layout, `jp_note` guards, modifier tap-on-release + focus/combo cancellation, `Hitman.cfg` `FastForward` migration to `SC_MID`) is clean.
- **clean** — `ee61ba39` (`tasks/PROGRESS.md`, `tasks/QUEUE.md`): logs `Q10` worktree hygiene report.
- **clean** — `adf886bb` (`c5-swat` merge, `tools/rr_swat.py`, `tools/build_mod.py`, `tools/tests/test_c5_swat_search.py`, `tasks/notes/c5-swat.md`): `swat_fair_search` replaces all `GetObjectPos(iRefTarget)` through-wall reads in `SwatBase`/`SwatMember`/`TeamCtrl` with per-squad LKP (`RRLkp`/`RRSeen`/`RR_SwatSeen*`), fixes `BulletHit` impact position + stale `eMember` + `RRDragging`, and adds coin/impact investigation (`RRHold` 25 s recovery + `PMCommand(1)` resets `iRRInv = 0` even if an investigator dies).
- **clean** (1 minor nit) — `bfd89b7c` (`saves-menu` merge, `plugins/c47menu/src/{saves,saves_menu,checkpoint,native_ui,overlay,lib}.rs`, `tools/build_mod.py`, `tools/tests/test_saves_*.py`): Q51 (`QuickNewSlot=1`, `QUICK_TAG` masked with `& 0xffff` on load) and Q52 (native `ZBUTTON` `"Load game"` in `StateIntro`, `levels.ini` mission index, `ck_menu_start`, `sv_open_all`, mouse hover/click/wheel) are solid.
  - **nit** (`plugins/c47menu/src/saves.rs:1055, 1802`): when `SV_LOAD_ONLY != 0` (game-over screen, Q50), line 1802 shows `"Right: delete"` in the bottom hint even though line 1055 restricts `ops` to `&[0]` (no delete).
- **clean** — `a4f75b37` (`plugins/c47gfx/src/post.rs:892`): fixes the FocusLook + CRT trail bug (`} else if mask != CRT_BIT { HIST_FRESH = false; }`).

## 2026-12-23 (`533f10d9`..`4fbcd268`)
- **bug** — `4fbcd268` (`focus` merge, `plugins/c47gfx/src/post.rs`, `plugins/c47menu/src/{slowmo,cheats,keys_page,options}.rs`, `tools/{build_mod,rating_targets}.py`, `tools/tests/test_{focus,hud_bars,slowmo_meter,slowmo_cheat,keys_page}.py`):
  - **What's wrong (`plugins/c47gfx/src/post.rs:886-892`, `985-990`, `1011`)**: `pass()` sets `HIST_FRESH = true` when `focus` is true and clears `HIST_FRESH = false` in the `else` branch. When any CRT preset is enabled with `CrtOnHud=1` (default), `crt_split(m)` runs the scene pass `pass(mp, true)` (setting `HIST_FRESH = true`), and then at the end of the frame `c47gfx_post_crt_frame()` / `post_entry()` runs the CRT-only pass `pass(CRT_BIT, false)`. Because `mask == CRT_BIT` does not include `FOCUS_BIT`, `pass(CRT_BIT, false)` takes the `else` branch and resets `HIST_FRESH = false` on **every single frame**.
  - **Why it matters**: on the next frame, line 868 (`let trail = if HIST_FRESH { f[1] } else { 0.0 };`) always sees `HIST_FRESH == false`, **completely disabling the Focus motion-blur trail** in all 3 `FocusLook` variants whenever CRT is active.
  - **Fix**: in `plugins/c47gfx/src/post.rs:892`, only clear `HIST_FRESH` on non-CRT passes: `} else if mask != CRT_BIT { HIST_FRESH = false; }`.
  - The rest of `focus` (`slowmo.rs` 2x refills, difficulty-scaled game-time passive regen, `FOCUS` label, `gfx_focus` when `SM_ON == 0`, `post.rs` zoom blur / tint / vignette / fade) is clean.
- **clean** — `f7c4aceb` (`a3-nightly-lock` merge, `tools/nightly_run.py`, `tasks/routines/c47-nightly-qa.md`, `tools/README.md`): acquires `ship.lock` via `shiplock`, waits up to 15 min without killing any `hitman.exe`, skips if a non-test `hitman.exe` is still running, runs `build_plugins`/`build_mod`/`run_all` with `C47_SHIP_RUN=1` + `C47_LOW_PRIO=1`, and releases `ship.lock` in `finally:`.
- **clean** — `a349d9c6` (`a3-wrap` merge, `plugins/c47menu/src/{subtitles,menu}.rs`): `subtitles.rs::stamp()` uses `now.max(1)` (keeping `| 1` only under `SUB_OLD` for `mutate.py`) and `menu.rs` `PTR_MISS_AT` uses `t().max(1)`.
- **clean** — `a1bee629` (`a3-sigs` merge, `tools/tests/test_signatures.py`): adds static call-convention rows for `saves.rs` (`TLO +0x884`, `SetObjective 0x0fd07530`, objective serializer `0x0fd23720`, C1_3 `LevelControl` event slot `0x0feb23b4+0x2c`).
- **clean** — `a0c86ef4` (`q47b-arrows-behind` merge, `plugins/c47menu/src/{playtest,meter}.rs`, `tools/tests/test_{detection_arrows,suspicion}.py`): `pt_screen_dir` folds behind-camera watchers (`zf <= 0.0`) to `dy = -(yu.abs() - zf)` into the bottom half, with `DetectionArrows=3` mutate switch and updated `test_suspicion.py` full-watcher rule.
- **clean** — `a665e067` (`fp-lookdown` merge, `plugins/c47menu/src/{first_person,lib}.rs`, `tools/tests/test_fp_lookdown_yaw.py`): `FirstPersonDownPin=1` smoothly blends (`FP_PIN_MS = 150 ms`) the first-person eye onto `fp_anchor` when looking down `> 30°` (`down > 0.5`) and releases once the stock point agrees within 5 cm.
- **clean** — `be462f3b` (`q44-geom-root` merge, `plugins/c47menu/src/{items,wheel,lib}.rs`, `tools/tests/test_q44_bar_write.py`): `[Menu] BarViaEngine=1` stops raw writes to `QI_SELBAR + 0xc` (the root cause of the `041 C2_2` / `018 C1_4` level-end geom extension crashes) and validates cached `QI_LIST` against `checkpoint::obj_of`.
- **clean** — `cb9fbe00` (`q48-water-gun` merge, `tools/rr_water_walls.py`, `tools/build_mod.py`, `plugins/c47menu/src/disarm.rs`, `tools/tests/test_water_guns*.py`): `clear_water()` sets `BlockSight=0` on open water sheets (own DBL each) so dropped/disarmed guns sink, and `[Disarm] DeepCm=250` treats guns sunk > 2.5 m below the guard's feet as gone.
- **clean** (1 minor nit) — `fda98787` (`sw-saves` merge, `plugins/c47menu/src/{saves,checkpoint,load_lock}.rs`, `tools/tests/test_{saves_objectives,saves_waiters,saves_lock_bridge,saves_tick_wrap,saves_input_lock,playthrough_messy}.py`): Q45 saves/restores objectives (`K_OBJ` + `SetObjective`) and per-level `LevelControl` fields (`K_LC` + rebased `#LCVT` + C1_3 event hook), Q26 fixes `not_scene_state` (`"Waiter"` substring) and adds `walker_watch`, Q20 signs `LK_BRIDGE` diff, Q38 moves unlock `resend_held`/`crouch_release` to the game thread (`WM_LK_MARK 0x400`), and `saves::el` + `TickWrapFix` handles signed elapsed ticks across all 14 sites.
  - **nit** (`plugins/c47menu/src/load_lock.rs:166`, `checkpoint.rs:814`): `LK_SINCE` and `HP_AT` store `| 1` (safe at runtime via `saves::el`, and `LK_SINCE` exercises `TickWrapFix=0` in `mutate.py`, though `lint_plugins.py` warns on `| 1`).
- **clean** — `0c1abb34` (`q56` harness fix, `tools/re/muteaudio.py`, `AGENTS.md`): `unmute_pid()` clears per-program Windows session mute and documents the hidden-desktop DSOAL requirement.
- **clean** — `e462b39e` (Q55: `lean.rs`, `load_lock.rs`, `loadscreen.rs` `tick | 1` -> `now.max(1)`).

## 2026-12-23 (audit: 4 remaining `tick | 1` bugs in `load_lock`, `lean`, `loadscreen` + Q8 note)
- **bug** — `plugins/c47menu/src/load_lock.rs:81, 104` (`R_AT[i]` / `ours()`): `lk_post()` stores `R_AT[i] = tick() as usize | 1` for mouse clicks (`0x0201`/`0x0202`, e.g. restart dialog OK / laptop clicks), and `ours()` rejects any entry with `now.wrapping_sub(at as u32) > 5000`. When the game thread pumps the click in the same 15.6 ms `GetTickCount()` quantum on an even tick (~50% of clicks), `now.wrapping_sub(at) == 0xFFFF_FFFF > 5000`, so `ours()` returns `false` and `lk_msg` **swallows the plugin's own mouse click**. Fix: store `tick().max(1) as usize` (or compare signed).
- **bug** — `plugins/c47menu/src/load_lock.rs:166-167` (`LK_SINCE` / `lk_tick()`): `LK_SINCE` is stamped `now as usize | 1` when a load starts; on the next ~10 ms worker poll in the same 15.6 ms quantum on an even tick, `now.wrapping_sub(since as u32) < LK_CAP_MS` (`0xFFFF_FFFF < 60_000`) is `false`, so the input lock **drops 10 ms into the load**, prematurely firing `resend_held(); crouch_release();`, then re-locks on the next tick. Fix: store `now.max(1) as usize` (relevant to `Q20`/`Q38` in `sw-saves`).
- **bug** — `plugins/c47menu/src/lean.rs:332, 247-248` (`LEAN_CAM_AT` / `lean_gate()`): `lean_eye()` stamps `LEAN_CAM_AT = now | 1` (game-time ms), and `lean_gate()` checks `let age = now.wrapping_sub(LEAN_CAM_AT) as i32; if LEAN_CAM_AT == 0 || !(0..=500).contains(&age) { lw_why(3); return 1; }`. Whenever `lean_gate()` runs in the same millisecond as `lean_eye()` on an even `now`, `age == -1` fails `0..=500`, counting a false "camera row stale" (`lw_why(3)`) and **bypassing the lean-through-wall ray check** (`return 1`). Fix: `LEAN_CAM_AT = now.max(1)`.
- **bug** — `plugins/c47menu/src/loadscreen.rs:493-496` (`LS_BAR_T0` / `ls_draw()`): on the first frame of the loading bar when `now` is even (~50% of loads), `t0 = now as usize | 1` makes `now.wrapping_sub(t0 as u32) == 0xFFFF_FFFF` (`~4.29e9` ms) immediately on the next line, so `t / (t + BAR_MS) == 1.0` and the red loading bar **flashes 100% full on frame 1** before snapping back to `f0` on frame 2 (and records `LS_BAR_NOW = 1000`). Fix: `t0 = now.max(1) as usize`.
- **perf note (`Q8`)** — `plugins/c47menu/src/saves.rs:1368-1381` (`shoot_start`): even though `filter_slice()` spreads the CPU box-filter across frames, `shoot_start()` still performs a synchronous full-resolution `glReadPixels(0, 0, w, h, ...)` (up to `14.7 MB` at 1440p) inside `SwapBuffers` every `SV_THUMB_MS` (`2000 ms`), stalling the GPU pipeline on that frame. Downsampling on the GPU (FBO `glBlitFramebuffer` / `glCopyTexSubImage2D` to `384x216`) + async PBO readback 1–2 frames later (`248 KB`, no pipeline flush) removes both the 2.00 s hitch and the `14.7 MB` `FRAME` buffer.

## 2026-12-23 (`f022f7ab`..`533f10d9`)
- **clean** (1 minor nit) — `533f10d9` (`q7-menu-pointer` merge, `plugins/c47menu/src/{menu,lib}.rs`, `tools/re/frame_pacing.py`, `tools/tests/test_menu_pointer_scan.py`, `tasks/notes/q7-menu-pointer.md`): `[Menu] PointerSweep=1` replaces the 300 ms full object-table scan with `root_pointer` (ZWindows root `+0xd2` handle verified via `handle_obj` serial check against `[sysmem+9]`) + time-sliced `sweep_slice`. All shared state (`PTR_ROOTS`/`SWEEP_AT`/`SWEEP_I`/`PTR_CACHE`/`PTR_MISS_AT`) is `AtomicUsize` `SeqCst` and `good` is stack-local, so concurrent worker callers (`lib.rs:764`, `restart.rs:162`, `laptop.rs:86`) are race-safe; keeping `PTR_MISS_AT` non-zero on a `root_pointer` hit also avoids an unnecessary full scan when the menu closes.
  - **nit** (`plugins/c47menu/src/menu.rs:126`): `PTR_MISS_AT.store(t() as usize | 1, SeqCst)` still triggers `lint_plugins.py`'s new `tick | 1` warning (safe because line 120 compares as signed `i32`, though `t().max(1)` quiets the warning).
- **clean** — `2a2ae856` (`q43-freelook-run` merge, `tools/tests/test_freelook_run.py`): docstring wording fix for `lint_tests.py`.
- **clean** — `7fbdda45` (`q55-sub-wrap` merge, `plugins/c47menu/src/{subtitles,hints}.rs`, `tools/tests/test_subtitle_tick.py`): signed+clamped `el(now, at)` fixes all 3 subtitle wrap sites and `kh_tick`, and `test_subtitle_tick.py` deterministically freezes the worker clock on an even tick (`0x4000_0000`) to prove both start and hold paths.
- **clean** — `21bfdae2` (`q55-wrap-sites` merge, `plugins/c47menu/src/{elevator,markers,pad_game,rating,restart,skip_hint,takedown,trophy_air,window}.rs`, `tools/lint_plugins.py`, `tools/tests/{test_lint_plugins,test_quick_restart}.py`, `tasks/notes/sw-rating.md`): converts all 9 modules' tick stamps to `now.max(1)`, adds the same-tick `c47menu_ql_same_tick` / `C47_Q55_OLD_STAMP=1` mutate proof to `test_quick_restart.py`, and adds the warning-only `check_tick_stamps` lint rule.
- **clean** — `85f408c0`, `8549c606` (`tasks/QUEUE.md`, `tasks/PROGRESS.md`): logs `Q56`, `Q57`, and `Q7` work-shift entry.

## 2026-12-23 (`50ff5ec8`..`f022f7ab`)
- **clean** — `ee985598` (`q49-gate-lines` merge, `tools/rr_gate_lines.py`, `tools/rr_free_speech.py`, `tools/build_mod.py`, `tools/tests/test_gate_lines.py`, `tasks/notes/sw-audio.md`): `rr_gate_lines` uses its own `RR_GateLineAt` (4 s gap, initialized `-30.0`, with `|| fTime < fRRGate` for save/load clock safety) while still setting `DialogTimeStamp`, and runs before `rr_free_speech` (which adds `C2_2: Enemy.sdl`) in `build_mod.patch_level`.
- **clean** — `2e536fb4` (`q43-freelook-run` merge, `plugins/c47turn/src/{camera,lib}.rs`, `tools/tests/test_freelook_run.py`, `tasks/notes/q43-freelook-run.md`): `[Camera] FollowLive=1` takes the follow-turn gap from `live_heading(hero) - CH` instead of the 1-frame-stale `live_heading + HH_OFFS - CH`, eliminating the 30 fps follow-turn oscillation.
- **clean** — `db7ffa0e` (`q54b-installer-keys` merge, `tools/installer/{c47rr_install,test_install_cli}.py`, `tasks/notes/q54b-installer-keys.md`): `default_keys` only upgrades an untouched stock `<Controls>` set to `RECOMMENDED_KEYS`, preserves any `RR*` lines, backs up verbatim to `KEYS_NOTE`, and restores on uninstall only if the acting non-RR keys still match `RECOMMENDED_KEYS`.
- **clean** — `a6e5555f` (`keybinds` Q54 merge, `plugins/c47menu/src/{native_keys,lib}.rs`, `tools/tests/{test_key_presets,test_native_keys}.py`, `tasks/notes/keybinds.md`): `[Menu] KeyPresets=1` hides replaced stock actions (`Binoculars`, `ToggleMouseControl`, `ShowLaptop`), keeps hidden mappings out of `nk_dedup`, shows `"Mouse 4"`/`"Mouse 5"` when `TurnLeft`/`TurnRight` are covered by a mod key, wires `WASD (recommended)` / `IOI original` presets, and keeps `SCode="511"` cleared `RR*` rows visible on relaunch.
- **clean** — `6a27fcf1` (`sw-rating` merge, `plugins/c47menu/src/badass.rs`, `tools/tests/{test_rating_level_tag,test_take_menu_lock}.py`, `tasks/notes/sw-rating.md`): diagnostic counters `[10..13]` in `badass.rs`, real-time paced second after laptop `Esc` in `test_rating_level_tag.py`, and camera alignment in `test_take_menu_lock.py`.
- **clean** — `44ae72b3` (`q53-hud-snapshot` merge, `plugins/c47menu/src/{playtest,overlay}.rs`, `plugins/c47gfx/src/startlog.rs`, `tools/tests/{test_snapshot_hud,test_playtest_debug}.py`, `tasks/notes/sw-gfx.md`): `pt_grab` runs after HUD overlays and before `pt_draw`/`po_draw` (with `[Menu] SnapshotHud=1`, and `curtain=true` under load/checkpoint curtains); `startlog.rs::readable(v - 7, 7)` safely checks `MEM_COMMIT`, `prot & 0xee`, and `!PAGE_GUARD` across region boundaries before stack-scan dereference.
- **risk** — `7df3cfb9` (`q47-arrows` merge, `plugins/c47menu/src/{meter,playtest}.rs`, `tools/tests/{test_detection_arrows,test_jungle_spot_range}.py`, `tasks/notes/q47-arrows.md`):
  - `plugins/c47menu/src/playtest.rs:680-687` (`pt_screen_dir`): computes `(xr * pt_px_ratio, yu)` without checking `zf = dot(forward, d)`. For on-screen watchers (`zf > 0`) this is exact, **but for a watcher behind the camera (`zf < 0`) whose chest (`y + 120`) is above the camera plane (`yu > 0`) — e.g. whenever 47 is crouched/sneaking on flat ground (`cam_y < guard_y + 120`), or a guard is uphill/on a balcony behind 47, or the camera is pitched slightly up — `atan2(dx, dy)` points UP (top of the ring, ahead) instead of DOWN (behind)**, and crosses the top of the ring when turning past 180°. Fix: compute `zf = v[0]*d[0] + v[1]*d[1] + v[2]*d[2]`; when `zf <= 0.0`, clamp `yu` negative (e.g. `dy = -yu.abs()` or use `(xr * pt_px_ratio, zf)` for behind-camera bearing) so watchers behind the camera always point into the bottom half of the ring.
  - The `x.full && !old` hide check and `c47menu_arrows` export are clean.
- **clean** — `c6feec7a`, `c08c2da8`, `c7c7f591`, `4f4ce33e`, `1e584b23`, `7e39c81f`, `4029e945`, `f022f7ab` (`tasks/QUEUE.md`, `tasks/routines/c47-nightly-qa.md`).

## 2026-12-22 (`09c8dee2`..`50ff5ec8` + full `c47menu` `now | 1` sweep)
- **clean** — `50ff5ec8` (`tasks/QUEUE.md`): adds `Q55` for the `now | 1` wrap in `subtitles`, `hints`, `saves`, and `checkpoint`.
- **bug (full `plugins/` sweep for `now | 1` + unsigned `wrapping_sub`, extending Q55)** — `c47gfx` and `c47turn` are clean, but **4 more high-impact bugs** (and 7 minor/extra-scan sites) exist in `plugins/c47menu/src/`:
  1. **`takedown.rs:140, 161` (`TD_PEND_AT`)**: `with_takedown` stores `TD_PEND_AT = t() | 1` right before `call(this, item)`, and `td_chooser` runs microseconds later on the same `GetTickCount()` tick. On every even tick (~50% of all takedowns), `now.wrapping_sub(at) == 0xFFFF_FFFF > TD_PEND_MS` clears `TD_PEND_AT` and **drops the matching `RR_Die_*` victim death animation**, falling back to the stock death clip.
  2. **`restart.rs:250, 284, 294` (`QL_AT`)**: `ql_start` stores `QL_AT = now | 1`, and `ql_tick` polls ~10 ms later in the same 15.6 ms tick. On every even tick (~50% of all `F9` / load-save / `F10` quick-reloads), `el = now.wrapping_sub(at) == 0xFFFF_FFFF > QL_FALLBACK_MS` immediately posts `WM_CK_QL_FALL`, **killing 47 (`rs_kill()`) and falling back to the slow death-screen restart path**.
  3. **`skip_hint.rs:116, 130-131` (`CS_PRESS_AT`)**: `cs_press` stores `CS_PRESS_AT = now | 1`, and the next frame's `cs_text()` computes `age = t().wrapping_sub(pa)`. On even ticks (~50% of early cutscene presses), `age > 2000` immediately clears `CS_PRESS_AT = 0` and drops the remembered prompt.
  4. **`pad_game.rs:534-535, 268, 276` (`LOOK_AT`, `PAD_INPUT_AT`)**: `look_counts` stores `LOOK_AT = now | 1` and reads `now.wrapping_sub(LOOK_AT).min(50)` on the next 10 ms poll -> `0xFFFF_FFFF.min(50) == 50` ms (5x the real 10 ms tick!), causing periodic 5x right-stick camera look spikes (note: `VIEW_DOWN_AT` right above at line 465 already has a comment warning about this exact `now | 1` wrap!). `PAD_INPUT_AT` similarly drops `DEV_GRACE` on even ticks.
  5. **Minor / extra-scan sites** (all harmlessly fixed by the same `elapsed_ms` helper or `now.max(1)`): `playtest.rs:885, 971` (`PT_TOAST_AT` 1-frame flicker), `trophy_air.rs:113, 118, 128-129` (`rel`), `menu.rs:111, 115` (`PTR_MISS_AT` defeats `pointer()`'s 300 ms miss cache on even ticks — relevant to `Q7`), `markers.rs:54-55` (`READ_AT`), `rating.rs:101-102` (`TAG_TICK`), `elevator.rs:323, 337` (`SCAN_AT`), `window.rs:117, 125` (`RS_ARMED`).
  - **Fix**: shared `elapsed_ms(now, since) = (now.wrapping_sub(since) as i32).max(0) as u32` in `c47menu/src/lib.rs`, or store `now.max(1)` (as `fight_music.rs:98, 104` and `laptop.rs:324` already do) instead of `now | 1`.

## 2026-12-22 (audit: systemic `now | 1` unsigned wrap in `c47menu`)
- **bug** — `plugins/c47menu/src/{subtitles,saves,checkpoint,hints}.rs` (same root cause as Q5 `loadscreen.rs` `c5e0993` and Q20 `load_lock.rs`):
  - **What's wrong**: Windows `GetTickCount()` advances in **15.625 ms** quanta while `c47menu`'s worker thread polls every ~10 ms. Storing a sentinel timestamp as `now | 1` adds `+1` on every even tick (50% of ticks); whenever the next worker poll reads the same `GetTickCount()` value `now`, unsigned `now.wrapping_sub(at as u32)` evaluates to **`0xFFFF_FFFF` (~4.29 billion ms)**, immediately satisfying every `> LIMIT` / `>= LIMIT` check (and failing every `< LIMIT` check):
    1. `subtitles.rs:73, 75, 83-84` (`SUB_SINCE`, `LINE_AT`): `now.wrapping_sub(since) > STALE_MS` (`15_000`) immediately posts `sub_hide()` (`WM_CK 3`) ~10 ms after a subtitle appears on an even tick, and `HOLD == 1 && now.wrapping_sub(LINE_AT) >= LINE_MS` can immediately tear down a held subtitle too.
    2. `saves.rs:1172-1178, 1189-1190, 414-415` (`SV_LS_AT`, `SV_LS_IDLE`, `SV_RUN_SINCE`, `FALL_STILL_AT`): `SV_LS_AT` triggers `SV_LS_CAPPED` and drops the loading curtain via `ls_hide()` ~10 ms into a load; `SV_LS_IDLE` skips the 300 ms settle delay; `SV_RUN_SINCE` skips the 600 ms pre-restart delay; `FALL_STILL_AT` clears `SV_FALLING` in 10 ms instead of 200 ms.
    3. `checkpoint.rs:845-846, 866-868, 895-896, 915-918` (`CK_RS2_SINCE`, `CK_BRIEF_AT`, `CK_OPT_AT`, `CK_RUN_SINCE`): fires a double `Esc` ~10 ms after the first briefing/repower/options `Esc` (the extra `Esc` right as the laptop closes can open the Pause/Options menu mid-load — matching the soak C5_1 comment at line 887), and skips `CK_RUN_SINCE`'s 1 s wall-time stability check (`0xFFFF_FFFF` is not `< 1000`).
    4. `hints.rs:123-124` (`KH_AT`): skips the 300 ms wait before scanning the new CUI.
  - **Fix**: add a shared helper in `c47menu/src/lib.rs`, e.g. `pub(crate) fn elapsed_ms(now: u32, since: u32) -> u32 { (now.wrapping_sub(since) as i32).max(0) as u32 }` (same formula as `loadscreen.rs:235`), and/or store `if now == 0 { 1 } else { now }` instead of `now | 1` (only collides once per 49.7 days instead of 50% of ticks).

## 2026-12-22 (`8f473dbe`..`09c8dee2`)
- **clean** — `7075a76a` (`sw-movement` merge, `plugins/c47turn/src/{crouch_legs,lib}.rs`, `tools/tests/test_{walk_feet,stairs_walk}.py`): `[Move] CrouchKeepClip=1` keeps the active move clip across the engine's kerb/edge stall (`*slot_out == std_clip(hero)`) only within `KEEP_S = 0.25 s` of `MOVED_T` (`d > 0.001`), with `now >= MOVED_T` and `reset()` clearing `MOVED_T = -1.0`.
- **clean** (1 minor nit) — `b3906c31` (`sw-gfx` merge, `plugins/c47gfx/src/{lib,startlog}.rs`, `tools/blender_turntable.py`, `tools/tests/test_{exit_record,soft_shadows,turntable_zfight}.py`):
  - `startlog.rs` (Q40): hooks `kernel32!ExitProcess` -> `ntdll!RtlExitUserProcess` and `kernel32!TerminateProcess` -> `kernelbase!TerminateProcess` via `patch()` (`vprot::write_code` + `FlushInstructionCache`) only when `ON == 1` (`Feedback\` exists or `C47GFX_STARTLOG_DIR` is set) and the 5-byte prologue matches known Win10/11 SysWOW64 / hotpatch bytes; `DLL_PROCESS_DETACH` (`!_r.is_null()`) logs process exit safely under the loader lock.
  - **nit** (`plugins/c47gfx/src/startlog.rs:162-174`, `ret_addr`): `ret_addr(v)` checks `GetModuleHandleExA(6, v, &mut m)` and `v >= m + 0x1000` before reading `*((v - i) as *const u8)` (`i = 1..=7`); calling `VirtualQuery` (`XF[4]`) on `v - 7` would guard against the rare case of a non-readable page inside a module's image span during stack scanning.
  - `blender_turntable.py` (Q30 `--dedupe` lifting smaller overlapping coplanar same-facing faces) and `test_soft_shadows.py` (Q15 on-screen texture) are clean.
- **clean** — `30eacf1d` (`sw-jungle` merge, `plugins/c47menu/src/{spotting,suspicion}.rs`, `tools/{rr_close_hunt,build_mod,detection_rig}.py`, `tools/tests/test_jungle_{spot_range,root_guard}.py`): `[Spotting] JungleFarCm=2000` / `JungleLevels=C4_1` squeezes the spotting curve into 20 m and returns `HOLD_FAR` beyond it (`sp_secs_here`); `rr_close_hunt.py` falls back to `RRHuntGo(..., false, 8.0)` + `LockAimAtPos` in C4_1 `Guard.sdl` `SlowApproachAiming` when `WalkToAbsLocationWait` stops > 1.5 m short.
- **clean** — `27a6bc61` (`q6-stock-switches` merge, `plugins/c47menu/src/{lib,respawn}.rs`, `tools/tests/test_{profiles,rating_stats,respawns,sa_circle}.py`): `[Menu] EngineRespawnOff=1` (`RP_ZERO_ON`) cleanly gates only the `0 / 0` write while still populating `RP_LC` (`c47menu_lc`), and removes stale `--stock` copies of main's plugin.
- **clean** — `0e2f921e` (`sw-tools` merge, `tools/{make_playtest,build_mod,anm_crouch_port}.py`, `tools/re/headless.py`, `tools/installer/{c47rr_install,test_install_cli}.py`, `tools/tests/{run_all,gfx_common}.py` + 4 tests): Q29 (`music_on` + `check_copy` on `build/playtest_check`), Q41 (`patch_memory` leaves `0x40`, `LOAD_DLL` `patch_on_load` under `_patch_lock`, `_patches_done` on both lockstep and non-lockstep paths), Q23 (`OWN_CLIPS = True` cached in `build_mod.py`, `OWN_CLIPS = False` in installer, idempotent `anm_crouch_port.py`), Q39 (`budget_plan` retry reserve + laptop-first `retry_order` + risk/LRU/duration `run_order`), and Q22 wide-display `SKIP` are all clean.
- **clean** — `4a1d9efa` (`sw-audio` merge, `tools/{rr_extra_sounds,build_mod}.py`, `tools/tests/test_{pain_voice,no_swat_c1_2,hero_voice}.py`): `apply_hero` links `ZT1OBJ.SoundSet` to `HERO_SET` (both existing and newly copied); `no_swat_radio` clears `ZActionArbiter.BCSound` when matching `swat`/`walkie` outside `C5*`.
- **clean** — `0c001628` (`q27-guard-cache` merge, `plugins/c47menu/src/geom_guard.rs`): drops `GG_LO`/`GG_HI` region cache so `readable()` always queries `VirtualQuery`.
- **clean** — `fcd510d4`, `0acc7e48`, `8e3b6761`, `09c8dee2` (`tasks/QUEUE.md`, `tasks/PROGRESS.md`): Playtest 042 plan and owner's 041 evening feedback (`Q47`–`Q54`).

## 2026-12-22 (`34bcd69d`..`8f473dbe`)
- **clean** — `4c80a860`, `8f473dbe` (`tasks/QUEUE.md`): logs `Q45` (kill objective lost on load) and `Q46` (dead body restored floating at `y = 148..149`), confirms both reproduce with one build (`34bcd69d`), and marks `Q6` `[r]` (`q6-stock-switches` `4cb696f`).
- **audit (Q45 — kill objectives lost on load)** — `plugins/c47menu/src/saves.rs` + `plugins/c47menu/src/checkpoint.rs:992-1004` (`lay_dead`):
  - **Root cause**: `saves.rs` only saves/restores the per-scene store (`vfunc 0x30`, `SV_SCENE`), never the global objective table `lGlobalStatusReftab` (`vfunc 0x2c`, `0x0fd23720` `Serialize` / `0x0fd07530` `SetObjective`). Meanwhile `checkpoint.rs::lay_dead` re-kills saved dead characters via `BecomeRagDoll` (`0xfe009f0`) or `Die` (`0xfe009c0`) and immediately forces `Being.SleepForEver`, bypassing `being.sdl`'s `Dead` state — so `ActorDeadRef` is never sent to `LevelControl`.
  - **Why it breaks mission completion**: per `tasks/notes/re-objectives.md` §5, C1_3's `ActorDead` handler (`0x0fcf9470`) both completes `RedDragonMemberKilled` / `PoliceChiefKilled` **and** decrements `LevelControl+0x24f` (checked by `ExitBox` `0x0fcf9520`). Same pattern in C1_1 (`0x0fcf7500`), C1_2 (`0x0fcf8030`, `+0x1d9` bodyguard counter), and C3_1 (`0x0fcffe00`, `bFrantz Fuchs`); and script-driven objectives (`C1_4`, `C2_1`, `C2_2`, `C4_1`, `C4_3`, `RedDragonMemberHidden`) live in `lGlobalStatusReftab`.
  - **Fix direction (for `sw-saves`)**: (1) save/restore `lGlobalStatusReftab` (via `0x0fd23720`/`0x0fd07530` or `0x0fd238e0`), **and** (2) send `ActorDeadRef` (what `being.sdl:436` sends) for each re-killed saved body in step 1 (or restore `LevelControl`'s counters) so `ExitBox` counters (`C1_3 +0x24f`, `C1_2 +0x1d9`) stay in sync.
- **audit (Q46 — body restored floating)** — `plugins/c47menu/src/checkpoint.rs:1253-1255` (step 2 `far` check):
  - **Bug**: `p = ck.dead[i].pos` is in **world space** (captured via `vfunc 0x190` in `ck_capture:576`), but line `1254` compares it against `f32at(par + 8..16)` which is in **parent-local space** (`par = t + 0x44`). For any body whose parent group isn't at `(0, 0, 0)`, `far` is always true and step 2 calls `place(t, &ck.dead[i].mtx, &p)` on the already-killed ragdoll right before `rg_restore(nv)`. Fix: compare `own_spot(t)` (world space) against `p`, and skip `place()` for bodies that `rg_restore` will pose. (Also check `c47menu_rg_dbg()` on the Q46 repro to confirm whether `rg_capture`/`rg_restore` ran or skipped/undid the Red Dragon body.)

## 2026-12-22 (`0d08040`..`34bcd69d`)
- **risk** — `46232bc8` (`sw-crash-c22` merge, `6111d934`, `plugins/c47menu/src/geom_guard.rs:35-54`): `readable(p, n)` caches the last readable `VirtualQuery` region `[GG_LO, GG_HI)` permanently without invalidation. During `Execute Pop Scene` (and across mission transitions), `HeapFree`/`VirtualFree` decommits and unmaps scene heap segments; if a later stale `ext` or `ctrl` pointer falls inside a previously cached `[GG_LO, GG_HI)` range, `readable()` returns `true` without calling `VirtualQuery` and `gg_check` access-violates on `u32at(ext + 0xc)` / `u32at(ctrl)`. Fix: drop the 1-entry cache and call `VirtualQuery` directly (only geoms with `ext != 0` call `readable()`, so cost is < 1 ms per level teardown). Otherwise `gg_install` (`pushad`/`push esi`/`call stdcall`/`popad`, relocated `SYS_IAT` + `VT_CTRL`) and `gg_check` logging are clean.
- **clean** — `c6154880` (`q42-sneak-nan` merge, `120882c1`, `plugins/c47turn/src/lib.rs:334-355, 1628`, `tools/tests/test_sneak_stop.py`): writing `STD_SAVE` + `idle` handle into `SLOT_STD` keeps valid step metadata while preserving `StayDown` (`StayDownSlot=1` default, `0` for mutate); cleanly fixes the unanalyzed heap garbage in `SLOT_SNEAK_AMB+4..0xa4`.
- **clean** — `a436416d` (`sw-firemode` merge, `8bdc2366`, `efb3219b`, `plugins/c47menu/src/{firemode,bino_dist}.rs`, `tools/build_mod.py`): `firemode.rs` runs on the game thread (`ov_swap`), validates `VT_CHAROBJ` + `ActiveGroup`/`SHOWN` before `SetText`, strips/restores only its own `" (auto)"`/`" (semi-auto)"` suffix, and uses frame-based backoff (`FT_FRAME | 1`) for lockstep. `BinoDistance=0` default matches in both `bino_dist.rs` and `build_mod.py`.
- **clean** — `6c172038` (`sw-m60` merge, `d4a6ef88`..`d8cde058`, `tools/rr_m60_model.py`, `tools/build_mod.py`, `tools/tests/test_m60_model.py`): 35-part compose into `M60_Main_group`, tris-then-quads merge with `2*base` index shift and `0xFFFF` overflow check, idempotent `header[10]` check, and `try/finally` restoration of `M.mesh_raw`; installer backup includes `C1_1_Laptop.zip` and `C1_1.zip`.
- **clean** — `11b64d4a`, `97d9a286`, `75e2f795`, `34bcd69d` (`tasks/QUEUE.md`, `tasks/PROGRESS.md`).

## 2026-12-22 (`00d6219`..`0d08040`)
- **clean** — `dde2933` (`q5-judging-checks` merge, `c5e0993` across `plugins/c47menu/src/{lib,loadscreen}.rs`, `tools/tests/test_saves_{item_menu,load_theme}.py`, `tasks/notes/q5-judging-checks.md`):
  - `loadscreen.rs:235, 240`: signed + clamped `(now.wrapping_sub(fa as u32) as i32).max(0) as u32` fixes the even-tick `tick | 1` unsigned wrap that cut off the load theme fade-out on ~50% of loads; `[Menu] LoadScreenMute` (default 1) cleanly gates `al_find()`/`ds_mute(true/false)` for `MUTATE`.
  - `test_saves_item_menu.py` & `test_saves_load_theme.py`: giving `CloseCombatPianoWire` before the first save makes `SV_SKIP=128` go red, and checking `c47menu_ds_muted` before `c47menu_ls` avoids racing `ls_hide` clearing `LS_UP` before `ds_mute(false)`.
  - *(Pre-existing minor edge case noted in `loadscreen.rs:101-102, 196, 256-263`, not a regression: if `ls_show()` fires during the ~5 ms `rs(dev)`/`cl(dev)` teardown window right after `st_thread` breaks out of its loop and before `ST_RUN.store(0)`, `st_start()` sees `ST_RUN != 0` and returns `true`, leaving the new load without music until the next load.)*
- **clean** — `0013274`, `46c21da`, `0d08040` (`tasks/QUEUE.md`, `tasks/PROGRESS.md`): logs Q42 findings (`SteadyHead=1` ruled out — note `head_fix` still runs `STD_SWAP` and writes `RR_Sneak_Turn90_*` into `SLOT_TURN[k]` over `STD_SAVE`'s metadata even with `SteadyHead=1`), Q41(c) `mutate_plugins` shared-checkout check, and 10-session swarm claims.

## 2026-12-22 (`42dc477`..`00d6219`)
- **clean** — `ce4fc9f`, `00d6219` (`tasks/QUEUE.md`, `tasks/notes/swarm-plan-1222.md`): marks `Q5` `[r]` (`q5-judging-checks` `c5e0993`), logs `Q42` (47's position goes `NaN` in x/z on `Space` sneak right after a standing turn; `C47_WALK_DOOR_SNEAK=1` repro), and puts `Q42` first for swarm session 8.
- **audit (Q42)** — `plugins/c47turn/src/lib.rs:334-347` (`head_fix`, called every SetBox step): prime suspect for the mid-turn `Space` -> x/z `NaN` blow-up (and explains why `[Move] ContractsSneak=0` gave identical frames):
  - With `SteadyHead=0` (default since Playtest 020), `SLOT_TURN[0..2]` (`+0x20a9`, `+0x214d`) hold 47's real turn-in-place slots (`TURN_SAVE` / `ORIG_TURN[k]`).
  - Pressing `Space` flips `sneaking` `false -> true` regardless of `ContractsSneak`. Because `h == ORIG_TURN[k] != c.std`, line `343` overwrites **all `0xa4` bytes** of the actively playing turn slot with `STD_SAVE` (`Std_Pose`, an unmeasured static idle slot with zeroed step/root-motion metadata) and line `344` writes `RR_Sneak_Turn90_*` (or `Sneak_Ambient`) into `+0`. (Line `343` was originally a no-op when `SteadyHead=1` was default because `h == c.std`.)
  - Quick test for session 8: run the repro with `[Turn] SteadyHead=1` (avoids the mid-turn `TURN_SAVE -> STD_SAVE` clobber) or skip overwriting `SLOT_TURN[k]` with `STD_SAVE` (keep `TURN_SAVE`'s metadata / measure `RR_Sneak_Turn90_*` with `vfunc 0x80c` like `crouch.rs::measure_slots`).

## 2026-12-22 (`48be0bb`..`42dc477`)
- **clean** — `42dc477` (`tasks/QUEUE.md`, `tasks/notes/swarm-plan-1222.md`): records `Q29` (`make_playtest.py --check` muting/dirtying playtest) and `Q41` (`headless.py` `patch_memory`/`_apply_patches` timing) from the previous review and assigns `Q41` to swarm session 10.

## 2026-12-22 (`e0d79f4`..`48be0bb`)
- **risk** — `475da0a` / `2ce4b50` (`tools/re/headless.py:1116-1122, 1139-1142, 1312-1317`, Q12 `own_profile`): applying pending `self.patches` inside the lockstep frame-1 wait fixes the lost `"Hitman.sav" -> rrXXXX.sav` patch after `GATE_SITE`, but two subtle gaps remain:
  1. `patch_memory()` (`lines 1315-1317`) calls `VirtualProtectEx(..., 0x40)` and then restores `old.value` from outside the process *while* plugins (`c47menu`/`c47gfx`/`c47turn`) are concurrently patching `HitmanDlc.dlc` during engine init — bypassing Q28's `safe_vp` and risking a write-fault if a plugin writes the same 4 KB page. Skipping the restore (leaving `0x40`, matching `safe_vp`) eliminates that cross-process race.
  2. Polling every 20 ms (`time.time() - tp > 0.02`) leaves up to a 20 ms window after `HitmanDlc.dlc` maps for the game to open the shared `Hitman.sav` on initial load before `_apply_patches` runs (polling every 2 ms while `self.patches` is non-empty shrinks the window 10x). Also, the non-lockstep branch (`lines 1161-1172`) sleeps 250 ms and never raises if `self.patches` is still non-empty on `return`.
- **clean** — `025f549` (`q28-startup-race` merge: `953d0a8`, `aecccfe`): already reviewed in full above.
- **clean** — `f1e4a90` (`q13-keys-page` merge: `27651aa`, `dc20813` in `tools/tests/test_keys_page.py`): clicks `"Camera distance"` at its actual drawn rect from `c47menu_op_rows` (`200 + i`), and skips clicking (FAIL verdict, not crash) when no rect is drawn.
- **clean** — `48be0bb` (`tasks/QUEUE.md`): marks `Q12`/`Q13` `[x]` and `Q5` `[>]`.
- **audit (Q29)** — `tools/make_playtest.py:202-211, 270-274`: `make_playtest.py new ... --check` runs `re/smoke.py` (which uses `headless.Game(..., sound=False)`, stripping `SoundDll`) directly against the brand-new playtest folder (`C47_GAME=dest`), mutating `dest/Hitman.cfg` (e.g. `MusicVol="0"`) and leaving `Feedback/startup_*.txt` inside the owner's playtest; and line 202 copies the previous playtest's `Hitman.cfg` verbatim without checking for `MusicVol="0"`. Fix: snapshot/restore `Hitman.cfg` (and clean `Feedback/`) around `--check`, and clamp `MusicVol="0"` -> `MusicVol="90"` when carrying `Hitman.cfg` forward.

## 2026-12-22 (`122ada6`..`e0d79f4`)
- **clean** — `b14cd08` (`tools/installer/test_install_cli.py`, `tasks/QUEUE.md`): removes `build/tmp_install_expected` in `finally:` (fixes the `d21a6d7` cleanup nit) and adds `Q38`–`Q40` from J1/J4/J7.
- **clean** — `e0d79f4` (`tasks/notes/swarm-plan-1222.md`): assigns `Q38`–`Q40` to swarm sessions 4, 9, and 10.
- **clean (branch `q28-startup-race`, `aecccfe`)** — verified Claude's J1 follow-up (`plugins/common/vprot.rs` + `c47gfx`/`c47menu`/`c47turn` `vprot::init` callers): `safe_vp` upgrades `0x04 -> 0x40` and `0x08 -> 0x80` while preserving modifier flags; `writable()` checks every page in `[p, p+n)` for `WRITABLE` and no `PAGE_GUARD`; `write_code` uses a single aligned `write_volatile::<u32>` for 4-byte writes, tail-first plain writes otherwise, and single-call `WriteProcessMemory` only on the last retry (`k == 49`).

## 2026-12-22 concurrency (J7 — `load_lock.rs` & `1837415` failed loads)
Threads: **W** (c47menu worker: `lk_tick`, `press_release`, `resend_held`, `crouch_release`, `lk_install`, `sv_tick`, `ck_tick`), **G** (game/window thread: `menu_proc` -> `lk_msg`, `lk_gaks`, `lk_gks`, `sv_msg`, `ck_msg`), **E** (test exports via `plugin_call`).

- **bug** — `plugins/c47menu/src/load_lock.rs:116, 148-149` (`lk_bridge` `tick | 1`, Q20): `lk_bridge(true)` stores `tick() | 1`. Whenever `GetTickCount()` is even (50% of ms), `br == now + 1`; if W calls `load_running()` in the same ms, `tick().wrapping_sub(br as u32)` wraps to `0xFFFF_FFFF >= 3000`, so `bridged` reads `false` and `LK_LOCKED` drops for a tick (running `resend_held(); crouch_release();` mid-handover). Fix: store `tick().wrapping_sub(1) | 1` (or signed `(tick().wrapping_sub(br as u32) as i32) < 3000`). Note for Q20: check that `saves.rs` clears `lk_bridge(false)` once `SV_LOADING` ends, otherwise fixing the wrap keeps the lock up for the full 3 s bridge window after a fast load.
- **bug** — `plugins/c47menu/src/load_lock.rs:34, 169-171, 190-192, 221-243, 258-263` (`SWALLOWED` data race + unlock ordering): `SWALLOWED: [isize; 256]` is a non-atomic `static mut` read/written by both G (`lk_msg`) and W (`resend_held`, `crouch_release`). Worse, `lk_tick` clears `LK_LOCKED` (`line 169`) *before* calling `resend_held()` and `crouch_release()` (`line 171`):
  - *Interleaving*: W clears `LK_LOCKED = 0` -> player presses Crouch on G (`CROUCH_ON = 1`) -> W runs `crouch_release()`, clears `SWALLOWED[ck] = 0`, and posts a synthetic `WM_KEYUP(ck)` -> G immediately cancels the player's new crouch. Similarly, if the player presses a key anew on G while W is mid-loop in `resend_held()`, W posts a duplicate `WM_KEYDOWN` and races `SWALLOWED[vk]`.
  - *Fix*: make `SWALLOWED` atomic (or run `resend_held`/`crouch_release` on G via a posted `WM_LK_MARK` unlock message) and drain/clear `SWALLOWED` *before* releasing `LK_LOCKED`.
- **risk** — `plugins/c47menu/src/load_lock.rs:35, 77, 130, 142, 255, 337, 346` (`OURS_DOWN: [u8; 256]`): non-atomic `static mut` written by W (`lk_post`, `lk_press`, `press_release`) and G (`lk_msg` `WM_LK_MARK`), read by G (`gaks_via`, `lk_gks`). *Interleaving*: W posts a second click (`OURS_DOWN[1] = 1`) before G pumps the first click's `WM_LK_MARK (0x101)` -> G clears `OURS_DOWN[1] = 0` while the second click is still in flight, so the game's poll misses it. Fix: per-key `AtomicUsize` refcount (`fetch_add`/`saturating_sub`).
- **risk** — `plugins/c47menu/src/load_lock.rs:311-328, 363-366` (`REAL_GAKS` + `GAKS_DEPTH`): `REAL_GAKS`/`REAL_GAKS_RGL`/`REAL_GKS` are non-atomic `static mut` written by W every 0.5 s in `lk_install` (`hook()` also uses `vprot(0x04)` + raw `p.write(new)`) while G reads them on every poll. `GAKS_DEPTH` is a process-wide `AtomicUsize`, so a concurrent `GetAsyncKeyState` call from any other thread while G is inside `lk_gaks` sees `GAKS_DEPTH != 0` and bypasses the lock straight to `ORIG_GAKS`.
- **risk** — `1837415` (`plugins/c47menu/src/checkpoint.rs:116-120` & `saves.rs` `sv_tick` state 2): `ck_give_up()` correctly stores `CK_END` *before* `CK_PHASE = 0`, so `sv_tick` state 2 never sees stale `CK_END == 0` on a give-up. However, on the 240 s load-budget abort (`sv_tick` -> `ck_abort()` on W), if G already popped `WM_CK 2` and passed its `CK_STEP1 != 0` check before `ck_abort()` zeroed `CK_STEP1`, G still executes step 2's restore *after* W already posted `MSG_FAILED`, dropped the curtain, and unlocked input. Fix: have `WM_CK 2` atomically claim step 2 via `CK_STEP1.swap(0, SeqCst) != 0` (or CAS `CK_PHASE` `4 -> 0`) so only one of `ck_abort` or `WM_CK 2` can win.

## 2026-12-22 — `q28-startup-race` (`953d0a8`, blind review — New J1)
- **bug** — `plugins/common/vprot.rs:295-296` (`write_code` called from `c47menu::write` and `c47gfx::patch`): splitting every multi-byte write into two separate `WriteProcessMemory` syscalls — `put(site.add(1), &bytes[1..])` then `put(site, &bytes[..1])` — is unsafe for both **4-byte vtable/pointer hooks** and **live `jmp` patches**:
  1. **Torn 4-byte pointers**: `c47menu::write` is used for 4-byte aligned vtable slots (`airport.rs`, `ammo_fill.rs`, `armory.rs`, `death.rs`, etc.). On x86 a 4-byte aligned store is hardware-atomic, whereas `WPM(slot+1, 3)` followed by `WPM(slot, 1)` leaves `(new_ptr & 0xFFFFFF00) | (old_ptr & 0xFF)` in the vtable across a syscall boundary; any call through that slot in the window jumps to a wild address.
  2. **Corrupted live instructions**: writing `bytes[1..]` first while leaving `bytes[0]` as the old opcode corrupts the original instruction's operands (e.g. a 1-byte `0x55` `push ebp` followed by `rel32` executes `rel32` as machine code; an `0xE8` `call` with the new `rel32` executes `call stub` instead of `jmp stub`). Doing this across two kernel syscalls widens the race window ~1000x over the old byte loop.
  - **Fix**: use a single `WriteProcessMemory(site, bytes)` for 4-byte aligned pointers/immediates (or an atomic `u32` store after `safe_vp`), and for 5–8 byte live code patches use `lock cmpxchg8b` (preserving trailing bytes) or a single `WriteProcessMemory` (or 2-byte `EB FE` spin-lock), never a two-syscall `site+1` then `site` split.
- **risk** — `plugins/common/vprot.rs:251-261` (`safe_vp`): skipping `prot & WRITABLE == 0 && prot & 0x701 == 0` is safe for all *current* callers (all `VirtualAlloc` stubs allocate `0x40` RWX directly, none need a page read-only again, and `NOACCESS`/`GUARD`/`NOCACHE`/`WRITECOMBINE` pass through via `0x701`). However, `c47turn/src/{crouch_legs,feet}.rs` and `c47menu/src/cursor_aim.rs` pass `0x04` (`PAGE_READWRITE`, non-executable), which passes through `safe_vp`. If any caller ever passes `0x04` on a code/mixed page and then restores `0x20` (`PAGE_EXECUTE_READ`), `safe_vp` strips `EXECUTE` and skips the restore -> permanent NX crash. Promoting `0x10`/`0x20` to `0x40` (or using `0x40` at those 3 sites) closes the trap.
- **risk** — `plugins/c47turn/src/lib.rs` (plus `c47gfx` `repoint`/`hook_slot`/`focus`/`post`/`rast`/`cloud`/`sway`/`glcount`/`trace` and `c47menu` `cursor_aim`/`saves::gaks_install`/`dsmute`): these sites use `safe_vp` (so our 3 plugins no longer race *each other* on re-protect), but still perform raw `*p = ...` writes instead of `write_code`. If `h1w.asi` (third-party, does not use `safe_vp`) or the Windows loader re-protects a shared page concurrently, raw writes can still fault.
- **risk** — **Remaining start-up races & the 12:24:38 silent exit at 9 s (no Event 1000)**:
  1. `c47load/src/lib.rs:126` loads every `*.asi` and calls `InitializeASI` inside `dsound.dll`'s `DllMain` (holding the Windows loader lock) while plugin workers walk `PEB->Ldr->InLoadOrderModuleList` lock-free in 1 ms loops (`module()` in all 4 plugins).
  2. In the 12:24:38 launch (`172 game window in front`, no `hitmandlc.dlc` line, process gone at 9 s, no Event 1000), `hitman.exe` exited cleanly (`ExitProcess`) or was terminated *before* `HitmanDlc.dlc` finished loading — most likely a `RenderOpenGL` / `ChangeDisplaySettingsA` (after `g_cds`'s 3 s retry) or `DirectSound`/`dsoal` init failure while the prior crash was still tearing down display/audio state, or a race with `c47gfx`'s `pixfmt`/`texrep`/`focus` patching `RenderOpenGL` during window creation. Logging `GetExitCodeProcess` (or hooking `ExitProcess` in `startlog`) would immediately separate a clean init failure from an unhandled kill.
- **nit** — `plugins/c47gfx/src/lib.rs` (`c47gfx_vp_race`): leaks the 4 KB `VirtualAlloc` page and `CreateThread` handle (test-only export).

## 2026-12-22 (`b2f497b`..`122ada6`)
- **nit** — `d21a6d7` (`tools/installer/test_install_cli.py:50, 88`): `own_clips_level()` writes rebuilt expected zips to `build/tmp_install_expected/<f>`, which `finally:` never removes (only `TMP` is cleaned up). Otherwise clean.
- **clean** — `8bc0839` (`tools/make_playtest.py`, `tools/tests/test_make_playtest_preset.py`): `last_preset()` reads the newest playtest's `playtest-preset.txt` (falling back to `"none"`) so `new` and `quick` keep the previous playtest's preset unless `--preset` is passed.
- **clean** — `b24e9ac`, `4be0127`, `0bd504c`, `6d073f9`, `122ada6` (`tasks/QUEUE.md`, `tasks/PROGRESS.md`, `tasks/PLAYTEST NEXT.txt`, `tasks/notes/swarm-plan-1222.md`): playtest 041 records, `Q21`–`Q37` queue items, and swarm plan.

## 2026-12-22 (`fc947e6`..`b2f497b`)
- **clean** — `1a75a4b` (`saves-fail` merge: `1837415`, `eb6855c` across `plugins/c47menu/src/{checkpoint,saves}.rs` and `tools/tests/test_saves_{load_fail,quicksave_after_load}.py`): `CK_END` distinguishes completed replays (`CK_END_DONE`) from give-ups/aborts (`CK_END_*`), `saves.rs` only restores over the mission when `CK_END == CK_END_DONE`, step 2 is capped at `[Saves] ReplayCapMs` (30 s), and `pw_map()` keeps the load's own `PW_TLO`/`PW_NL` copy so a quicksave after a load doesn't overwrite it.
- **clean** — `1566ea8` (`crouch-fix` merge: `ce765d6`, `6a9470d`, `87d74bc` across `plugins/c47menu/src/{crouch,load_lock}.rs`, `plugins/c47turn/src/{crouch_legs,lib}.rs`, and `tools/tests/test_crouch.py`): `crouch.rs` keys handles on `(HERO, setup_key(h))`, `load_lock.rs` releases `CROUCH_ON` when a hold-to-crouch key-up was swallowed during a load lock, and `c47turn` resets `CROUCH_FIXED`/`crouch_legs` per set-up and swaps the sneak clip's own data back on Ctrl release (`CrouchReleaseSwap=1`).
- **clean** — `e6e48e1` (`menus-fix` merge: `5f8ffc3`, `51eb76a`, `c72ba19` across `plugins/c47menu/src/{caps_run,ctx_hold,items,keys_page,lappage,menu,mouse_turn,native_keys,options,skip_hint}.rs`, `tools/lint_plugins.py`, and `tools/tests/`): `OP_ROWS` / `KP_MAX = 40` prevent All Mod Keys row overflow, cleared native keys stay cleared (`NativeKeys=0` -> no rows), `Hitman.cfg` is re-read on Ok, graphics presets apply live, and `[Saves] SaveMenuKey` is wired.
- **clean** — `35d0cdc` (`gfx-fix` merge: `6deaba8`, `37fc566`, `59a273a` across `plugins/c47gfx/src/{post,rast,texpath,texrep}.rs`, `plugins/c47menu/src/{tt_format,turntable}.rs`, and `tools/tests/`): `post.rs` notes `GL_VIEWPORT` every frame (`VPFIX=1`) regardless of AO/haze, `rast.rs` reads `[Light] ShadowVolume`, `texpath.rs`/`tt_format.rs` bound `TextureFolder`/`.c47tt`, and `turntable.rs` guards `TT_TEX` per GL context with `wglGetCurrentContext`/`glIsTexture`/priority mark.
- **clean** — `a97acfa` (`ai-fix` merge: `46fb19e`, `caaad5a`, `492562d`, `6f2193a` across `plugins/c47menu/src/{alert,noise,notoriety,radio,rating,suspicion}.rs` and `tools/tests/`): `noise.rs` counts `RR_StShotsHeard` once per shot, `suspicion.rs` drops stale dead `SUS_HERO` and reads `[obj+0x76e]` as a `u8`, `rating.rs` keeps target lists with `Rating=0` and re-scans level tags after a stretch with no 47, `notoriety.rs` clamps ini values, and `radio.rs` re-finds radio men after a load.
- **clean** — `b2f497b` (`tasks/STATUS.md`, `tasks/QUEUE.md`, `tasks/PLAYTEST NEXT.txt`, `tasks/PROGRESS.md`): morning brief 2026-12-22, `QUEUE` `Q13`/`Q19`/`Q20`, and Playtest 041 items 192–198.

## 2026-12-22 (`3e86302`..`fc947e6`)
- **clean** — `9c51cfe` (`combat-fix` merge: `2f3f81f`, `f455d2a`, `2b6963a`, `16494e8` across `plugins/c47menu/src/{disarm,knives,secure_gun,sedative,throw_any,window}.rs` and `tools/tests/test_{syringe_sleep_saves,throw_g,throw_hits}.py`): `ok(t, 0xa48)` moved before `u32at(t)` in `alive`/`alive_char`/`check_kill`, `disarm.rs` `drop_gun` checks for a free `RECS` slot before modifying the item, `stale_or_wait` (`[Throw] DropStale=1`) drops pending hit/die/retry/kill events when game time rewinds on load, `ta_focus_lost` (`[Throw] FocusReset=1`) releases held `G` and raised state on `WM_KILLFOCUS`/`WM_ACTIVATEAPP(0)`, and `sedative.rs` keeps syringe uses across load.
- **clean** — `fc947e6` (`tasks/PLAYTEST NEXT.txt`, `tasks/notes/playtest-next-history.txt`): trims `PLAYTEST NEXT.txt` to the 041 list (items 189–191 from `combat-fix` + known-in-this-build list) and archives older lists to `tasks/notes/playtest-next-history.txt`.

## 2026-12-22 (`b9895fd`..`3e86302`)
- **clean** — `2779ebc` / `fa128a1` (`tools/re/golden.py`, `tools/tests/test_golden.py`, `tools/tests/test_{post_bloom,post_fxaa,post_ssao,fog_grade,hud_bars}.py`, `tools/remote.py`, `tools/re/HEADLESS.md`): per-tile SSIM + colour golden-picture regression check (`C47_BLESS=1`/`--bless` only, never under `mutate.py`, `float64` box means), 5 picture tests converted (and `test_fog_grade.py` chapter-feed race fixed), `remote.local_only` keeps golden tests on the PC.
- **clean** — `8d5608c` (`tools/tests/nightly_diff.py`): keys rows by file + arguments so multi-run tests (`--levels C1_4` vs `C5_1`) don't overwrite each other, counts `FAIL(log)` as `FAIL`, and exits 2 on console-only logs with no `PASS` rows.
- **clean** — `7e26cf5` (`tools/tests/test_ingame_graphics.py`): snapshots and restores `Hitman.cfg` in `finally:` so `ShadowDetail` changes don't leak to later tests.
- **clean** — Remaining commits in `b9895fd..3e86302` (`2bc9194`, `397fc24`, `1b99c27`, `d8208c0`, `1368a0e`, `3e86302`): `owner-decisions-1224.md` wording fixes, `nightly/20261222.md`, `QUEUE.md` (`Q12`–`Q18`), and `PROGRESS.md`.

## 2026-12-22 (`061acf2`..`b9895fd`)
- **clean** — `8a3bdef` / `6c3d30e` (`tools/shiplock.py`, `tools/ship.py`, `tools/scheduled_backup.py`, `tools/tests/test_ship_lock.py`): atomic `O_CREAT | O_EXCL` `ship.lock` and `backup.lock` with Windows PID+start-time liveness (`OpenProcess`/`GetExitCodeProcess`/`GetProcessTimes`), `.takeover` guard, owner-only `release`, and symmetric lock-before-check protocol (`ship.py` acquires `ship.lock` then waits on `backup.lock`; `scheduled_backup.py` acquires `backup.lock` then checks `ship.lock` before each step).
- **clean** — Remaining commits in `061acf2..b9895fd` (`a9d0235`, `c5c871f`, `0f354a4`, `a4330e9`, `63a1776`, `f5bd8b3`, `b9895fd`): `Q9` owner decisions page, `QUEUE`/`PROGRESS`/`ROUTINES`/`HANDOFF` updates.

## 2026-12-22 (`3e3c4e1`..`061acf2`)
- **clean** — `7318659` / `f417e2a` (`plugins/c47menu/src/saves.rs`, `tools/build_mod.py`, `tools/tests/test_saves_patrol_dir.py`): `[Saves] PatrolResume=1` steps back the `0x01`-incremented member word before re-entering a patrol state when `mem` was restored from the save, with `ok(...)` bounds checks on VM tables/bytecode and a mutate-proven C2_2 test.
- **clean** — Remaining commits in `3e3c4e1..061acf2` (`522e112`, `3a560fc`, `9268717`, `f8ab45d`, `830f8ad`, `72898df`, `5b8fba3`, `cc72042`, `7c691f1`, `b4aaf0b`, `41d585c`, `6adda05`, `061acf2`): routines, `FIXES.md` triage, test-audit batches 9–13 + proofs, and `PLAYTEST NEXT.txt` item 188.

## 2026-12-22 (`645ced8`..`3e3c4e1`)
- **clean** — `645ced8` (`plugins/c47menu/src/death.rs`): `dh_terminate` skips `orig(this)` when `this == fake_lc() || DH_ORIG == 0`, preventing `c47menu_rating_end_test` from calling the engine's `TerminateLevel` on a zeroed fake `LevelControl` when `Rating=0` / `RatingScreen=0` / `NoRating` / `WaitAfterDeath=0`.
- **clean** — `b6cbd3e` (`tools/walk_gifs.py`, `tools/movement_card.py`): `hh` averages hip height over each frame's own lowest toe/foot rather than the whole cycle's minimum, fixing the 9–12 cm kerb-step bias in `crouch_r` / `crouch_dl`.
- **clean** — `cf49ecf` (`tools/lint_plugins.py`): `CHAINED` now maps each known-safe address to its allowed file set (with reasons for `0x0fde817b`/`0x0fde8198`/`0x0fde7d33` strangle immediates and comment-only mentions), bringing lint to 0 warnings.
- **clean** — `efb1096` (`tools/build_mod.py`): `music_preview()` resolves `music-preview/` via `git rev-parse --path-format=absolute --git-common-dir` so any worktree (`.claude/worktrees/`, etc.) finds the main checkout's renders.

## 2026-12-21 night (`1d80613`..`4987638`)
- **clean** — `1d80613` (`tools/tests/run_all.py`): `stale_test_install()` checks `build_mod.py`, `mod/features.ini`, `mod/assets/plugins/*.asi`, `mod/handmade/**`, and `mod/test-setup/**` mtimes against `build/Hitman Codename 47 TEST/_c47_build_manifest.json` (overridable via `--stale-ok`).
- **clean** — `4987638` (`tools/movement_card.py`, `tools/movement_card_tests.py`): movement card verdicts and test write-ups after movement steps 2-5.

## 2026-12-21 night (`4b0d27f`..`637db13`)
- `4b0d27f` (`637db13`) **SneakLegs=1 (`plugins/c47turn/src/crouch_legs.rs`, `lib.rs`, `tools/build_mod.py`)**: Clean. `sneak_walking` checks `SNEAK_ON`, hero vtable, `!crouching` (`SLOT_SNEAK_AMB != crouch[0]`), move bits, and `sneak_clip_slot` (`RR_Sneak_*` in `CLIPS.sneak`); `ik()` and `phase()` share the crouch/sneak path cleanly and `lib.rs` installs `crouch_legs` when `ON || SNEAK_ON`. `build_mod.py` documents and writes `SneakLegs=1`.
- `84f0482`, `7f99b19`, `e9dd110`, `c0a8b8b`, `dae8607`: Clean (`tools/movement_reel.py` + movement step 5 test gates and `PLAN_1224.md` log).

## 2026-12-21 evening (`9a90fea`..`9fba54b`)

- **clean** — `9a90fea` / `aa2ce23` (`plugins/c47menu/src/checkpoint.rs`, `tools/tests/test_playthrough_messy.py`): `checkpoint.rs` phase-2 steady window now requires `CK_RUN_GAME_MS` (1 s of engine game time) and `CK_RUN_FRAMES` (10 mission frames via `CUI_FRAMES`) in addition to 1 s of wall time, preventing early replay before the fresh level's start; `held()` in `test_playthrough_messy.py` checks the `Item` wrapper vtable (`HELD_VT`).
- **clean** — `6d24efe` / `d7b3fa5` (`plugins/c47menu/src/suspicion.rs`, `plugins/c47menu/src/spotting.rs`, `tools/tests/test_detection_warning.py`): `rate()` stores per-watcher `dist`, `deg`, `rate`, `sp_rate`, `sp_why`, `sp_secs` and `export_top()` writes `c47menu_sus[7..9]` / `c47menu_spot[9..11]` from the watcher driving the meter (highest fill, ties to higher rate) rather than whichever watcher was checked last.
- **clean** — `3f43f57` / `df64da5` (`tools/tests/test_alpha_coverage.py`, `tools/tests/test_graphics_resolution.py`): `test_alpha_coverage.py` maps `TREE_BOX` through the live 3D projection (`c47gfx_post_count(6/7)`); `test_graphics_resolution.py` snapshots and restores `Hitman.cfg` around each run.

## 2026-12-21 evening (`dae00ff`)

- **clean** — `dae00ff` (`tools/tests/run_all.py`): `run_local` pumps `p.stdout` in a daemon thread, adds `"waited N s for a game slot"` to the test's timeout budget (capped at `3 * TIMEOUT`), and kills/joins cleanly on timeout.

## 2026-12-21 evening (`aa5aec0`..`f63967d`)

- **clean** — `aa5aec0` / `b39100f` (`plugins/c47menu/src/saves.rs`, `tools/tests/test_playthrough_messy.py`, `tasks/notes/saves-c5_1-soak-checks.md`): `live_map` in `saves.rs` pairs each saved living entry one-to-one with a character (same name + script class, then same name alive, then any, in table order) instead of placing all same-name characters on the first saved entry's spot. (`9f60074`, `484c69d`, `f63967d` are audit batch 3 proofs and merges.)

## 2026-12-21 evening (`2073fa8`..`b4d85ef`)

- **clean** — `2073fa8` (`plugins/c47menu/src/menu.rs`): reverts `4c554a4`'s `GOOD_PG` `VirtualQuery`-first cache in `menu::ok` (which caused `test_checkpoint` to crash after the first F9 load), while keeping the `catch_crash`/`crash_verdict` improvements. (`74562e2`, `c2dadd0`, `5adbd2e`, `b4d85ef` are audit batch 2 proofs and merges.)

## 2026-12-21 afternoon (`77e000c`..`2048e0f`)

### `8ee010f` / `2048e0f` — `test_ao_shimmer` projection + `headless.py` startup exit error
Clean. Maps `FAR_BOX`/`STEPS_BOX`/`WALL_BOX` through the live 3D projection (`box(b, pr)`), waits for `c47gfx_post_count(13) == 0` in `level_on()`, fails explicitly if the ini effect mask lacks AO (`m & 16 == 0`), and reports exit code if the game exits during `_startup`.

### `77e000c` — `test_menu_keys`: restore `Hitman.cfg` after each game
Clean. Snapshots `Hitman.cfg` before each game and restores it in `finally:`.

## 2026-12-21 late afternoon (`4c554a4`..`98f58be`)

- **clean** — `528c513` (`tools/tests/test_playthrough_messy.py`, `tools/tests/test_saves_c5_1_load.py`): `enter_level` now fails/skips when the requested level didn't start instead of judging `C1_1`, and `test_saves_c5_1_load` isolates the real `C5_1` F5/F9/respawn path.
- **clean** — `4c554a4` (`plugins/c47menu/src/menu.rs`, `tools/re/headless.py`, `tools/re/watch.py`): `menu::ok` checks `VirtualQuery` (`GOOD_PG` cache) before `IsBadReadPtr` (eliminating ~470 first-chance AVs per `C1_4` start), `catch_crash` records `first_chance`/`t`/`exit_code`, and `crash_verdict` only flags unhandled/NTSTATUS/late non-`IsBad*Ptr` faults.

## 2026-12-21 afternoon (`4c043dd`..`a089d60`)

- **clean** — `a089d60` (`tools/worktree_setup.py`): adds main checkout's `mind palace/tools` to `PYTHONPATH` for `build_mod.py` when run from `.claude/worktrees`.
- **clean** — `37440e4` (`tools/remote.py`, `tools/re/headless.py`, `tools/re/inject.py`): `remote.sync` preserves `MADE_BY_TESTS` (`rrtest_*.zip`, `rr????.sav`), `private_level` sweeps by creation time (`st_birthtime`/`st_ctime`), and `_startup` fails fast on modal message boxes.
- **clean** — `dd4809e` (`tools/re/headless.py`, `tools/re/inject.py`): first window activation at frame 1 for gated games, and `test_desktop`/slot handles/job created under one lock with no fallback off the hidden desktop.
- **clean** — `4c043dd` (`tools/tests/run_all.py:322-326`): `stale_plugins` now also flags `plugins/c47*` with `Cargo.toml` and no built `.asi` (addressing the `1119f96` nit).

## 2026-12-21 batch (`1119f96`, `b8da5dd`, `7bc0f41`, `6796222`, `632a497`, `47340e5`, `965d4ce`, `a45ab3a`)

- **nit** — `1119f96` (`tools/tests/run_all.py:307-328`, `stale_plugins`): only checks `mod/assets/plugins/*.asi` that already exist, so a brand-new plugin under `plugins/<name>` with no built `.asi` yet wouldn't be flagged. Otherwise clean.
- **clean** — `b8da5dd` (`plugins/c47turn/src/camera.rs`, `tools/tests/test_walk_feet.py`): `HH_OFFS.abs() > JUMP` skips `follow_input` on the 2-frame spawn mismatch, and `MIN_STANCE` turns the empty-stance-frame `IndexError` into a clear `FAIL`.
- **clean** — `7bc0f41` (`plugins/c47turn/src/lib.rs`, `tools/anm_crouch_port.py`, `tools/build_mod.py`, `tools/tests/test_strafe_pose.py`): `RR_Walk_Right_Shift` (`StrafeRightClip=3`) cleanly wired.
- **risk** — `6796222` (`tools/re/headless.py:938-940`, `GATE_SITE`): `self._gate` is only released when `focus and self._gate and ("system!" in self._iat_done or self.visible)`. If `focus` stays false or `system.dll` fails to patch into `_iat_done` while `not self.visible`, the game thread spins in `GATE_SITE` until `_startup` times out (won't hang forever, but burns the full startup timeout). `SetWindowPos` correctly uses `SWP_ASYNCWINDOWPOS` (`0x4000`).
- **clean** — `632a497` (`tools/tests/run_all.py:178-231`, `state_guard`): snapshots `Hitman.cfg` + `scripts/*.ini` at start and restores on leak when no game is running; only appends `LEAK:` to a test's `out` when `len(suspects) == 1` so parallel runs don't falsely blame a single test.
- **clean** — `47340e5` (`tools/rr_body_blame.py`, `tools/tests/test_body_blame.py`): engaged guards (`iStatus == 1`) forget only out of sight and keep `iRefTarget` (preventing object-0 spam); non-engaged guards forget even on sight.
- **clean** — `965d4ce` (`plugins/c47turn/src/crouch_legs.rs`, `tools/build_mod.py`, `tools/tests/test_signatures.py`, `tools/tests/test_walk_feet.py`): `CrouchLegs=1` + `CrouchLegPhase=1` cleanly hooked and signature-checked.
- **clean** — `a45ab3a` (`tools/re/headless.py:1323-1494`, `tools/re/HEADLESS.md`): `_menu_calibrate` measures `MENU_SCALE` per game from `_menu_roots`, falling back to `0.4 * 96 / GetDpiForSystem()`.

---

## Codebase Audit (Round 2) — 2026-12-01 (`pad_game.rs`, `c47rr_install.py`, `playtest.rs` + `saves.rs` cross-wiring)

- **bug** — `plugins/c47menu/src/pad_game.rs:148-153` + `keys.rs:41-51` (Controller `D-pad Down` Map broken by `DualKey`, `Back` Laptop broken with custom binds, and 0-frame tap pairs):
  - **What's wrong (three controller gameplay issues):**
    1. `taps` line `150` maps `PG_MAP` (**D-pad Down** = `ShowMap`) to `(PG_MAP, SCAN[MAP], 0x09)` (`vk = 0x09` = `VK_TAB`). In `keys_msg` (`keys.rs:41-44`), `DUAL_KEY` defaults to `0x09` (`Tab`) and intercepts *every* `wp == 0x09` when `!laptop_up()`, rewriting it to `pass(0x11, 0x1d)` (`VK_CONTROL`) — so **pressing D-pad Down on a controller never opens the map; it taps Ctrl (`MultipleSelection`) instead**.
    2. `PG_LAPTOP` (Controller **View/Back** button, line `150`) hardcodes `vk = 0x42` (`'B'`, which is `DRAG_KEY`), and `keys.rs:49` only exempts it when `(lp >> 16) & 0xff == 0x3b` (`F1`'s scan code). If the player rebound `ShowLaptop` in `Hitman.cfg` (which `read_cfg` loads into `SCAN[LAPTOP]`), `View/Back` drags a dead body instead of opening the laptop.
    3. Line `152` posts `key(*scan, *vk, true); key(*scan, *vk, false);` back-to-back in the **same tick** for all 10 tap actions (`A` Action, `X` Reload, `Y` Holster, `B` Drop, etc.). As measured in `ctx_hold.rs:90`, `WM_KEYDOWN` + `WM_KEYUP` arriving in the same engine frame is ignored by C47's input polling whenever `hc_key` doesn't stretch it (e.g. `Reload`, `Holster`, `Drop`, or `Action` on non-context-menu doors/switches).
  - **Suggested fix:** Tag controller-originated `PostMessageA` game actions with a reserved `lParam` bit (like `ctx_hold.rs`'s `HC_TAG = 1 << 25` or `1 << 26`) so `keys_msg` passes `PG_MAP` and `PG_LAPTOP` straight to `OLD_PROC`, and hold tap `WM_KEYUP` for 2 ticks (~20–30 ms) before releasing.

- **risk** — `tools/installer/c47rr_install.py:224, 228` (`C:` `%TEMP%` usage + leftover `c47campaign.ini` on uninstall):
  - **What's wrong:**
    1. Line `228` calls `tempfile.mkdtemp(prefix="c47rr_")` without `dir=...`, extracting and rebuilding hundreds of MB of level `.zip` files in `%TEMP%` on `C:` during every `make_playtest.py` and `test_install_cli.py` run (violating `AGENTS.md` Rule #1 *"Nothing on C:"* on this machine and forcing cross-drive file copies instead of fast same-volume writes).
    2. Line `224` (`--uninstall`) removes `ADDED_NAME`, `RemasteredRestored_install_log.txt`, and `c47_checkpoint.bin`, but leaves `scripts\c47campaign.ini` (created at runtime by `newgame.rs:43`) orphaned inside `<game>\scripts\`.
  - **Suggested fix:** Pass `dir=game` (e.g. `tempfile.mkdtemp(prefix="_c47rr_tmp_", dir=game)`) and add `"scripts/c47campaign.ini"` to the `uninstall` cleanup tuple on line `224`.

- **note (cross-branch opportunity)** — `plugins/c47menu/src/playtest.rs:17` vs `saves.rs:883, 1235`: `playtest.rs` notes per-NPC script state / alertness and alarms as *"offsets unknown"*, because `graphics` and `saves` ran in parallel — `saves.rs` already has `script_state(tlo)` (`tlo+0xa43` -> `vm+0xb9`) and `scene_walk()` in the same crate! Logged in `tasks/IDEAS.md`.

---

## `b427df3..3af0b7f` — Options screens & pages, HUD auto-hide, Full saves steps 2–5, Playtest 006 UI & review fixes, Playtest debug (`F12`), Ragdoll LRU

- **bug** — `plugins/c47menu/src/options.rs:473` + `window.rs:84, 115, 160` + `keys.rs:31, 38` (`261c85e`, `548855f`):
  - **What's wrong:** `op_msg` captures keys via `set_slot_key(cap - 1, norm_vk(wp, _lp) & 0xff)`, which stores left/right modifier VKs **`0xa0..0xa5`** (`VK_LSHIFT`/`RSHIFT`, `VK_LCONTROL`/`RCONTROL`, `VK_LMENU`/`RMENU`) whenever the player presses Shift, Ctrl, or Alt. However, in `menu_proc`, **only `FF_KEY`** (`window.rs:126`) checks `wp == k || norm_vk(wp, lp) == k` and listens to `0x0104`/`0x0105` (`WM_SYSKEYDOWN`/`UP` for Alt). `QI_KEY[0..7]` (`window.rs:160`), `TAKE_KEY` (`window.rs:115`), `DRAG_KEY` (`keys.rs:31, 38`), and `RS_KEY` (`window.rs:84`) compare raw `wp` (`0x10`/`0x11`/`0x12`) directly against the stored key (and `QI_KEY`/`TAKE_KEY`/`DRAG_KEY` ignore `0x0104`/`0x0105`).
  - **Why it matters:** Binding *any* of the 10 other rows in `Options > Mouse & Keyboard > Item keys` (or swapping `Fast forward`'s default `L Alt` `0xa4` onto `Take clothes` / `Drag body` / an item slot) shows `"L Alt"` / `"L Shift"` / `"L Ctrl"` in the menu, **but pressing that key in-game does nothing at all**.
  - **Suggested fix:** Normalize `let vkn = norm_vk(wp, lp);` once near the top of `menu_proc` (and `keys_msg`), match `(wp == k || vkn == k)` across `RS_KEY`, `TAKE_KEY`, `QI_KEY`, `DRAG_KEY`, `BT_KEY`, and `DUAL_KEY`, and accept `0x0104`/`0x0105` (`WM_SYSKEYDOWN`/`UP`, eating `0x0105` so Alt never activates the window menu bar) whenever the bound key is `0x12`/`0xa4`/`0xa5` or `0x79` (`F10`).

- **bug** — `plugins/c47menu/src/keys.rs:37` + `plugins/c47hud/src/lib.rs:153-164` (`a96f2da`):
  - **What's wrong:** `c47hud` subclasses `GWL_WNDPROC` within ~1 ms of window creation (`c47hud/src/lib.rs:222`), while `c47menu` waits for `HitmanDlc.dlc` and subclasses afterward (`OLD_PROC = hud_proc`). `a96f2da` added `if wp == 0x11 && wk != 0 && wk != 0x11 { return Some(0); }` in `c47menu` `keys_msg`, returning `0` *before* `OLD_PROC` (`hud_proc`) runs.
  - **Why it matters:** `hud_proc` tracks `Ctrl` exclusively via `wp == 0x11` messages (`CTRL.store(1)`), so `CTRL` in `c47hud` stays `0` forever — **`Ctrl + =` and `Ctrl + -` HUD scaling no longer work**, while holding `Tab` (`DualKey`, which passes `0x11` to `OLD_PROC` on line `44`) causes **`Tab + =` / `Tab + -`** to scale the HUD instead!
  - **Suggested fix:** Handle `Ctrl + =` / `Ctrl + -` before eating `0x11` (e.g. call an exported `c47hud` helper or handle `0xBB`/`0xBD` when `Ctrl` is down, or in `c47hud` check `GetKeyState(0x11) < 0` alongside `CTRL` while ignoring synthetic `0x11` from `Tab`).

- **bug** — `plugins/c47menu/src/saves.rs:217-244` (`3af0b7f` + `saves.rs`):
  - **What's wrong:** `sv_list(level)` only populates `LIST[..LIST_N]` with saves matching the current difficulty (`h.diff == diff` on line `226`), and `free_slot()` (line `241`) picks the lowest slot `1..99` not present in `LIST[..LIST_N]`, while save filenames `m<level>_<slot>.sav` do **not** include difficulty.
  - **Why it matters:** Especially now that difficulty can be changed mid-campaign (`3af0b7f`) or across replays, clicking `+ New save` on Normal when slots `01..02` already exist from Easy sees `LIST_N == 0`, returns `Some(1)`, and **silently overwrites and destroys the player's Easy save in `m<level>_01.sav` (`CREATE_ALWAYS`) without confirmation**.
  - **Suggested fix:** Have `free_slot()` check disk existence (`GetFileAttributesA` / `CreateFileA(OPEN_EXISTING)` on `m<level>_<slot>.sav` for `1..MAX_SLOTS`) rather than searching the difficulty-filtered `LIST`.

- **bug** — `plugins/c47menu/src/hud_hide.rs:148-153, 165, 229` (`aead4b1`):
  - **What's wrong:** Entering `Esc -> Options -> Graphics` mid-mission pauses `CUI_FRAMES`, so after `300 ms` `hud_frame()` calls `hud_drop()` (line `172`). `hud_drop()` zeroes `XH_HID = [false; 2]` and only sets `HUD_RECOVER = 1` when `(0..NW).any(|i| MOVED[i])`.
  - **Why it matters:** If `CenterDot` was `0` (so `CrossHair` was hidden via `vfunc 0x214(1)` before pause) and the player flips **`Centre dot: Off -> On`** in `Esc -> Options -> Graphics` and resumes, `XH_HID` is `[false, false]` (and if `HUDMode` was `0`, `HUD_RECOVER` is `0` too so `scan` doesn't even run). `hud_dot_show()` on line `229` never runs, leaving the centre dot invisible in the mission until a weapon change forces the engine to re-show it.
  - **Suggested fix:** Set a `DOT_RECOVER` flag in `hud_drop()` when `XH_HID[0] || XH_HID[1]`, include `DOT_RECOVER != 0` in line `166`'s early-return guard, and in `scan()` mark `XH_HID[i] = true` if `DOT_RECOVER` was set and `xh[i]` currently has `SHOWN == 0`.

- **bug** — `tools/rr_body_blame.py:101-136` (`1a3057e`):
  - **What's wrong:** `1a3057e` added `if (fRRSeen <= 0.0)` in `IsTarget` to initialize `RR_ThreatSeenAt` when no guard ever saw 47 yet, while `RRCOOL` (`fRRNow - fRRSeen > 120.0`, line `132`) only zeroes the local guard's `iRefTarget = 0` without resetting `RR_ThreatSeenAt` to `0.0`, and `NewTarget` still only stamps `RR_ThreatSeenAt` when `bHitmanVisible`.
  - **Why it matters:** If *any* alert happened earlier in the mission (e.g. at `t = 30 s`, leaving `RR_ThreatSeenAt = 30.0`) and cooled down, and at `t = 250 s` a guard discovers a stripped `"Nude"` body while `!bHitmanVisible`, `fRRSeen` is `30.0` (`<= 0.0` is **false**!) and `250.0 - 30.0 > 120.0` is immediately **true** — every guard prints `"RRCOOL"` and forgets 47 in `0 ms`.
  - **Suggested fix:** Also stamp `Com.SetSceneFloat("RR_ThreatSeenAt", fRRNow)` inside `NewTarget` whenever `iRefTarget != rObject && (Com.GetSceneFloat("RR_ThreatSeenAt") <= 0.0 || fRRNow - Com.GetSceneFloat("RR_ThreatSeenAt") > 120.0)` (and/or reset `Com.SetSceneFloat("RR_ThreatSeenAt", 0.0)` inside the `RRCOOL` branch once cooled).

- **risk** — `plugins/c47menu/src/lib.rs:293, 458, 507`, `overlay.rs:139-142`, `playtest.rs:378, 648` (`aead4b1`, `7a6dde2`, `f13c531`):
  - **What's wrong:**
    1. `ov_install` (`lib.rs:507`) is only called `if msgs` (`[Menu] Messages=1`), even though `ov_swap` now drives `hud_frame()`, `sv_swap()`, `op_draw()`, `ng_draw()`, `sus_draw()`, and `pt_swap()`/`pt_draw()`. Setting `Messages=0` disables HUD auto-hide, the `F6` Save screen, all in-game Options rows/pages, the Suspicion meter, and Playtest Debug (`F12`).
    2. In `playtest.rs`: `grab()` (line `378`) sets `GL_PACK_ALIGNMENT = 1` without zeroing `GL_PACK_ROW_LENGTH` / `SKIP_PIXELS` / `SKIP_ROWS` (`0x0d02..0x0d04`, unlike `saves.rs:698`); `menu` (line `648`) omits `sv_up()` (the `F6` Save screen has no menu pointer); and `fp_record` (`c47menu_fpview`, used by `Ctrl+F12` `project()`) is only hooked when `FirstPerson=1` (`lib.rs:293`).
  - **Suggested fix:** Always install `ov_swap` under OpenGL and gate only `ov_text()`/`ov_draw()` on `msgs`; in `playtest.rs`, zero `0x0d02..0x0d04` in `grab()` and include `sv_up()` in `menu`.

- **risk** — `plugins/c47menu/src/window.rs:26-28` (`548855f`):
  - **What's wrong:** `SHIFT_DOWN` sits before `sv_key`, `op_msg`, and `CONSOLE` and uses a single boolean on `wp == 0x10`. Holding `Shift` blocks `Esc` from closing Options sub-pages, the `F6` Save screen, or the Console; releasing one Shift key while the other stays held (`LShift` + `RShift`) zeroes `SHIFT_DOWN` while Win32 still sees `VK_SHIFT` down (letting `Shift+Esc` `QuitLevel` restart the level); and sprinting (`Shift + W`) + pressing `Esc` drops `Esc` completely instead of opening the pause menu.
  - **Suggested fix:** Move the `Shift+Esc` check below `sv_key` / `op_msg` / `CONSOLE`, and check `(GetKeyState(0x10) as u16 & 0x8000) != 0 || SHIFT_DOWN != 0` when `Esc` is pressed in gameplay.

- **risk** — `plugins/c47menu/src/saves.rs:645-656, 1268-1280` (`efefa94`):
  - **What's wrong:** On a fresh mission start (`h != old`), `SC_BASE_N` keeps the *previous* mission's count for `2.0–3.0 s` until `SC_BASE_AT` fires (`WM_SV 6`), and any scene values changed by fast actions in the first `2.0–3.0 s` get recorded into `SC_BASE` as "starting values" and omitted from later saves.
  - **Suggested fix:** Zero `SC_BASE_N.store(0, SeqCst)` immediately when `SV_HERO` changes and shorten the fresh-start baseline delay (e.g. `250–400 ms`, right after `StartingPoint` constructors run).

- **nit** — `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md:88-99, 122, 135` (`3af0b7f` + mailbox `21:00`/`21:05`): `3af0b7f` updated the §8 table to `Easy: unlimited`, `Normal: 5` respawns, while the `640×480` screen mock-up blocks right below (`122`, `135`) and `lib.rs:488-489` still say `10` / `3`, and lines `88-95` still mention checkpoints (already flagged in mailbox `21:00` for the saves/coordinator update).
- Clean commits verified with no issues: `7febbb0` (`rr_laptop_silverballer.py` SD preview), `5d1ed77` (knives `×15`), `154c278` (`first_person.rs` inverted `up.y` guard), `e803034` (`c47turn` ragdoll LRU table), `01c0481`/`c002f33`/`e30fbd0`/`1b04685` (pre-commit hook + 1-key-per-line ini), `0b89ff9` (in-world speech `SetActorA`/`RRSAY`/`RR_SubOwner` + map per-notch zoom loop + `WM_CK 6` pan hand), `babbce6`/`69c2ba8` (`death.rs` CUI-scoped `DH_HELD` + menu click pass-through), `47d8c47` (`ctx_hold.rs` `HC_TAG` bit 25 + `hc_count` cancel bound), `8da5f7b` (`SHOT_NEW` two-tick menu-free thumbnail check), `23d37ca`/`4318be5`/`91fe00c` (saves steps 2–4: guard alert states, doors, world items).

---

## `b588623`, `4a809dd`, `b427df3` — Multi-line conversation turn-taking (`rr_free_speech.py`), Playtest 006 notes, `FIXES.md` wording
- **bug** — `tools/rr_free_speech.py:117-121, 136-140` (`RRSAY` logged *before* `RR_SpeechUntil` wait loop):
  - **What's wrong:** `b588623` added `while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) { sleep(0.25); }` in the `PostfixA` and `PostfixB` branches, but placed both loops **after** `System.print("RRSAY " # sRRText);` (unlike line `98` and `rr_patdown.py:93` / `rr_door_guard.py:78` / `rr_trespass.py:198, 272`, which log `RRSAY` *after* waiting, right before `Dialog.ShowText`).
  - **Why it matters:** `tools/tests/test_dinner.py:32-53` parses the timestamp of `RRSAY` to verify that lines from different conversations start `>= 2.0 s` apart (`gaps`). Printing `RRSAY` before the sleep logs the pre-wait arrival timestamp (`0.0 s` gap) even when `Dialog.ShowText` properly waited, causing false `test_dinner.py` failures whenever contention actually hits those branches.
  - **Suggested fix:** Move `System.print("RRSAY " # sRRText);` below the `while` wait loop on both lines `117` and `136`.
- **risk** — `tools/rr_free_speech.py:84-85, 118-122, 137-141` (and `rr_patdown.py:88-92`, `rr_door_guard.py:73-77`, `rr_trespass.py:193-197, 266-271`) (`Dialog.SetActorA` overwritten before/during `RR_SpeechUntil` wait):
  - **What's wrong:** `Dialog.SetActorA(TrackLinkObj.Ref()); Dialog.SetActorB(0);` runs *before* sleeping on `RR_SpeechUntil` — and in `rr_free_speech.py` (`STATE_FULL`), it runs only once at state entry (`84-85`), never after the `PostfixA`/`PostfixB` wait loops (`119`, `138`).
  - **Why it matters:** When Tzun or another guard speaks between a conversation's `PostfixA` and `PostfixB` (`b588623`'s scenario), that speaker overwrites `Dialog.SetActorA(other)`. When the waiting guard wakes at line `141`, `Dialog.ShowText(sRRText)` runs with `ActorA` still pointing at Tzun/the interrupter (playing `UB_Talking0x` on the wrong NPC — or if 3 speakers queue up, Speaker 3 overwrites `ActorA` while Speaker 2 is still sleeping).
  - **Suggested fix:** Move `Dialog.SetActorA(TrackLinkObj.Ref()); Dialog.SetActorB(0);` to run *immediately after* each `while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil"))` loop, right before `Dialog.ShowText(...)`.
- **nit** — `tasks/PLAYTEST NEXT.txt:34` (`4a809dd` vs `b588623`): `4a809dd` added `"Lee Hong's dinner: a guard's reply can start while Tzun is still warning you"` to `KNOWN PROBLEMS` right before `4b51367` merged `b588623`; remove or move to `WHAT'S NEW` when packaging the next playtest build.
- `b427df3` (`tasks/FIXES.md` wording of a rejected word → `"hammer"` + line endings) looks clean.

---

## `514505c` & `e5e4aaa` — Early exit on subtitle hold when cleared by hooks; Playtest 006 notes
- **note** — `tools/rr_free_speech.py:147`: `514505c` cleanly stops the `1.5 s` hold loop as soon as `RR_SubOwner != iRefThis`, which solves early interruption — note that line `147` right after the `if/else` still runs `Dialog.RemoveText();` unconditionally *before* checking `if (Com.GetSceneInt("RR_SubOwner") == iRefThis)` (and `rr_small_talk.py` still lacks `RR_SubOwner`), so moving `Dialog.RemoveText()` *inside* that `if` block completes the fix from our `f0c134c` review below.

---

## Codebase Audit — 2026-12-01 (`death.rs`, `rr_body_blame.py`, `rr_lure.py`, `build_mod.py`)

- **bug (crash / UAF)** — `plugins/c47menu/src/death.rs:29-38, 63-83` (`DH_HELD` never cleared on `F9` / `F6` / `F10` / `Esc`):
  - **What's wrong:** When 47 dies and `dh_terminate(this)` holds the failed end (`DH_HELD = this`), `DH_HELD` is *only* ever cleared inside `dh_release()` (`Enter` / `Space` / `E` / `LMB`). If the player instead presses **`F9`** (load checkpoint), **`F6`** (load a save), **`F10`×2** (quick restart), or **`Esc` → Quit**, the scene pops and frees `LevelControl` (`this`) while `DH_HELD` keeps the dangling pointer (even when `dh_terminate` runs again with `ours == true` on line 37, it calls `orig(this)` without zeroing `DH_HELD`).
  - **Why it matters:** After the reload/restart finishes, `"Mission failed - press Enter (or click) to continue"` stays drawn at the top of the screen, and the player's **very first Left Click (shoot) or `E` / `Space` / `Enter` press** calls `orig(dangling_LevelControl)` — crashing to desktop or popping the freshly loaded mission!
  - **Suggested fix:** Zero `DH_HELD.store(0, SeqCst)` inside `dh_terminate` before `orig(this)`, whenever `CK_PHASE != 0 || RS_STATE != 0 || SV_LOADING != 0`, and in `dh_release()` verify `ok(this, 0x1d4)` + `hero` is actually dead (`hp <= 0`) before calling `orig(this)`.
- **bug** — `tools/rr_body_blame.py:100-136` & `tools/rr_lure.py:18-20` (`RR_ThreatSeenAt` uninitialized at `>120 s` + reset while unseen):
  - **What's wrong (two coupled bugs):**
    1. `NewTarget` (line 102) only stamps `RR_ThreatSeenAt = fRRNow` `if (bHitmanVisible)`. If 47 plays stealthily for `> 120 s` (`RR_ThreatSeenAt` is still `0.0`, or `> 120 s` stale) and a guard finds a **stripped body** (`"Nude"`, which calls `NewTarget(iRefHitman)` + `BroadCastTargetMsg` while `bHitmanVisible == false`), `RR_ThreatSeenAt` stays `0.0`. On the very next `IsTarget(iRefHitman)` check, `fRRNow - 0.0 > 120.0` is immediately true — every guard prints `"RRCOOL"`, zeroes `iRefTarget = 0`, and forgets 47 in `0 ms`!
    2. Conversely, inside `IsTarget` (line 132), `Com.SetSceneFloat("RR_ThreatSeenAt", fRRNow)` runs **without checking `if (bHitmanVisible)`**. `rr_lure.py:20` calls `if (!IsTarget(iRefHitman))` specifically when `!bHitmanVisible` — so firing a silenced bullet lure (or any unseen script calling `IsTarget`) while hiding resets the 2-minute cooldown timer back to 120 s!
  - **Suggested fix:** In `NewTarget`, if `iRefTarget != iRefHitman` (a fresh alert on 47, even unseen) or `bHitmanVisible`, stamp `RR_ThreatSeenAt = fRRNow`; in `IsTarget` (line 132), guard `Com.SetSceneFloat("RR_ThreatSeenAt", fRRNow)` with `if (bHitmanVisible)`.
- **nit** — `tools/build_mod.py:559, 678`: `on("saves")` is written into `c47menu.ini` (`[Saves] Enabled=%d`) on line 678, but `on("saves")` is omitted from line 559's `if on("ingame_graphics") or ...` guard that copies `c47menu.asi`.

---

## `96783e8` — `c47gfx`: fullscreen "Restart now?" step-aside + ask on Apply (`plugins/c47gfx/src/lib.rs`)
- **risk** — `plugins/c47gfx/src/lib.rs:655-663` (`back_to_fullscreen`) + `focus.rs:124` (`g_getmsg`):
  - **What's wrong:** In fullscreen, `leave_fullscreen` minimizes `st.win` and opens an unowned (`owner = 0`) `MessageBoxA`. When the user clicks **No**, Windows destroys the MessageBox *before* `MessageBoxA` returns, momentarily giving foreground focus to Explorer/another desktop process. If `SetForegroundWindow(st.win)` in `back_to_fullscreen` is refused by Windows' foreground lock, `st.win` still restores as `HWND_TOPMOST` filling the screen while `focus.rs`'s `g_getmsg` (`!in_front()`) converts all keyboard presses into `WM_NULL` until the player clicks the window. (Hidden in headless tests because `C47GFX_ASSUME_FOCUS=1` forces `in_front() == true`.)
  - **Suggested fix:** Use a tiny hidden owned window or `AttachThreadInput` + `BringWindowToTop` / `SetActiveWindow` in `back_to_fullscreen` so foreground ownership is guaranteed after **No**.

---

## `f0f1923` & `239f614` — Laptop map default pan hand & exact inverse wheel zoom (`laptop.rs`, `overlay.rs`)
- **bug** — `plugins/c47menu/src/overlay.rs:140` & `laptop.rs:257-279` (`map_hand_tick`):
  - **What's wrong:** `map_hand_tick()` is called inside `ov_swap` (`overlay.rs:140`), which is only hooked under OpenGL when `[Menu] Messages=1` (`lib.rs:421, 468`) — so setting `Messages=0` or running Direct3D/3DFX silently disables the default pan-hand tool. Also, `MAP_HAND_DONE` only resets when `!map_up()` (`ACTIVE_MS = 400 ms`), so pressing `Backspace` and re-opening the Map page within `400 ms` skips selecting the hand tool on the newly opened page.
  - **Suggested fix:** Drive `map_hand_tick` from `LOC_UPDATE` / `lap_tick` (via window message) rather than `ov_swap`, and track the last `StateLocation` pointer (`*MAP_DATA.add(10)`) + `*[this+0x46] == 0` instead of a boolean gated on the `400 ms` `map_up()` window.
- **bug** — `plugins/c47menu/src/laptop.rs:188-196` (`build_map_zoom`):
  - **What's wrong:** `xchg eax, [m+4]` pops up to `±4` queued wheel notches in one frame and multiplies `eax * MAP_STEP` (or `MAP_STEP_OUT`) in a *single* `LOC_ZOOM` call (`dist *= 1 + eax * step * 0.00025`). `0.85` and `1 / 0.85` are only exact inverses for `|eax| == 1`: when 2+ notches arrive in one frame (fast scroll or 30–60 FPS), `LOC_ZOOM` applies linear `1 + N * d` (`2` in = `0.70` instead of `0.85² = 0.7225`; `2` out = `1.3529` instead of `1.3841`), drifting by 2.3%–5.3% on round-trip.
  - **Suggested fix:** Loop `|eax|` times around `call [LOC_ZOOM]` with a single-notch step (or pop 1 notch per frame from `[m+4]`) so every notch applies exact geometric `0.85` / `1 / 0.85`.

---

## `cb4ce71`, `0e07f69`, `94717ec`, `0f87eb1`, `49a5b90` — Playtest 005 UI fixes (`hints.rs`, `ctx_hold.rs`, `window.rs`, `keys.rs`, `inv_squares.rs`)
- **bug** — `plugins/c47menu/src/window.rs:91-98`, `ctx_hold.rs:158-200`, `hints.rs:63`, `tools/build_mod.py:677` (`T` = Take clothes):
  - **What's wrong:**
    1. Both `hc_take(h)` (`window.rs:97`) and the `"Take clothes (T)"` hint (`hints.rs:63`) are gated inside `if FF_ON.load(SeqCst) == 1`. Unticking `fast_forward` in the installer writes `FastForwardKey=0` (`FF_ON = 0`), silently disabling `T = Take clothes` and its menu hint.
    2. `hc_take()` triggers whenever *any* context menu is available under the crosshair (`available()`), including doors, elevator buttons, and weapons on tables. If 47 stands facing a closed door and the player holds `T` to fast-forward while waiting for a patrol, fast-forward never activates — instead, the door's context menu pops open, visibly scrolls 13 wheel notches (`n > 12` before clicking `"Cancel"`), and closes (or stays stuck open if `n > 30`).
  - **Suggested fix:** Give Take Clothes its own `TakeClothesKey` (`default 84 = T`, independent of `FF_ON`), and before opening the menu in `hc_take` check that a dead body / outfit is under/near 47 (or check `CrossHairSelection`'s entries for `"Take clothes"` before posting right-click; at minimum accept `"Cancel"` on the first pass instead of `n > 12`).
- **risk** — `plugins/c47menu/src/ctx_hold.rs:75, 92` & `window.rs:124` (`HC_PASS` counter on `E` tap):
  - **What's wrong:** An `E` tap sets `HC_PASS = 2` (for the immediate `WM_KEYDOWN` and the `WM_KEYUP` posted 2 frames later by `hc_tick` state 5). If a menu pointer or laptop opens within those 2 frames (e.g. `Esc` or a UI panel triggered by `E`), `window.rs:124` skips `hc_key` on `WM_KEYUP`, leaving `HC_PASS == 1` — causing the player's next `Hold E` in gameplay to be treated as synthetic and passed straight through as a tap.
  - **Suggested fix:** Set `HC_PASS = 1` immediately before each `post()` (once in `hc_key`, once in `hc_tick` state 5 / `hc_reset`), or clear `HC_PASS = 0` in `hc_reset()` and whenever `menu || laptop_up()`.
- `49a5b90` (`inv_squares.rs` 55% row pitch, `wheel_reset()` on quick-key in state 2, no `"First person"` toast) and `94717ec` (`drag_rmb`) look clean.

---

## `c6e03ef` & `300298e` — First-person pitch eye anchor & binocular zoom limit (`first_person.rs`, `camera.rs`)
- **nit** — `plugins/c47menu/src/camera.rs:165, 223` (`SC_BINO_STILL` reset):
  - **What's wrong:** `SC_BINO_STILL` is not zeroed when `scope_wheel` stops/reverses `SC_BINO_DIR` or when binoculars are freshly raised (`!recent`). If a player manually stops a zoom after 11 still calls at max zoom (`SC_BINO_STILL == 11`), the next opposite wheel notch sees `z == SC_BINO_Z` on its pre-update `scope_key` call (`11 -> 12`) and cancels immediately. Zero `SC_BINO_STILL` in `scope_wheel` and on `!recent`.
- `c6e03ef` (`first_person.rs` applying eye offsets on the levelled view before pitch, `PitchMax = 75`) looks clean.

---

## `f0c134c` & `8b24162` — Subtitles `+1.5 s` hold & `Subtitles=0` (`subtitles.rs`, `rr_free_speech.py`, `rr_small_talk.py`, `rr_patdown.py`, `rr_door_guard.py`, `rr_trespass.py`)
- **bug** — `tools/rr_free_speech.py:100-138` & `tools/rr_small_talk.py:108-113` (subtitle race + multi-line pause):
  - **What's wrong:** `RR_SpeechUntil` is still set to `System.GetTime() + fRRTime` (without `+ 1.5`), so a second guard can begin speaking during the first guard's `sleep(1.5)` tail — and then `rr_free_speech.py:135` and `rr_small_talk.py:112` call `Dialog.RemoveText()` *unconditionally* (neither checks `Com.GetSceneInt("RR_SubOwner") == iRefThis`, and `rr_small_talk.py` never sets `RR_SubOwner = iRefThis`), erasing the second guard's subtitle mid-sentence. Also, in `rr_free_speech.py:119, 130`, `sleep(1.5)` is inside the `while` loop after every `A` and `B` line rather than once after the loop, adding a 1.5 s dead-air pause between every turn of a multi-line dialogue.
  - **Suggested fix:** Set `Com.SetSceneInt("RR_SubOwner", iRefThis)` in `rr_small_talk.py`, guard `Dialog.RemoveText()` with `if (Com.GetSceneInt("RR_SubOwner") == iRefThis)` in both `rr_free_speech.py` and `rr_small_talk.py`, and move `sleep(1.5)` in `rr_free_speech.py`'s multi-line branch to run once after the `while` loop ends.

---

## `68a7fcc`, `e67c583`, `de29fec` (and doc/note commits `99677b2`, `0c79c76`, `687eada`, `cc89d2b`, `121688e`, `71bbb0e`)
- **nit** — `plugins/c47menu/src/suspicion.rs:232` (`de29fec`): `if ok(x.tlo, 0x780) && u32at(x.tlo + 0x76e) == 1` keeps `x` if `x.tlo` ever becomes unreadable (`!ok`); `!ok(x.tlo, 0x780) || u32at(x.tlo + 0x76e) == 1` drops freed actors immediately too.
- `68a7fcc` (`saves.rs` bullet-time freeze, Autosave slot 0 guard, phase 2/4 timeouts) and `e67c583` (`make_playtest.py`) verified clean.

---

## Feature review: `1a146b6`, `d469abf`, `5d301b4` — Suspicion meter (`suspicion.rs`)
Reviewed: `plugins/c47menu/src/suspicion.rs`.

- **bug** — `plugins/c47menu/src/suspicion.rs:218-237` (`sus_decay`):
  - **What's wrong:** `sus_decay(now)` does not track when it last ran. Whenever `now - x.last_rise > DECAY_AFTER + 0.1`, it subtracts `DECAY * 0.1 = 0.015` on *every single call*—and it is called both from `SwapBuffers` every rendered frame and from `sus_seen()` for every watcher that sees 47.
  - **Why it matters:** Decay rate scales with frame rate and watcher count instead of game time: ~3× too fast at 30 FPS (0.45/s) and **~16.5× too fast at 165 FPS** (2.48/s—a full meter drains in ~0.4 s instead of 6.7 s).
  - **Suggested fix:** Track `static mut SUS_DECAY_T: f32 = -1.0;` in `sus_decay(now)`; compute `let dt = (now - SUS_DECAY_T).clamp(0.0, 0.25);` (resetting when `now < SUS_DECAY_T`), return early if `dt <= 0.0`, update `SUS_DECAY_T = now`, and subtract `DECAY * dt`.
- **bug** — `plugins/c47menu/src/suspicion.rs:226-227` (`sus_decay` dead watchers):
  - **What's wrong:** `sus_decay` never checks whether a tracked watcher `x.tlo` is still alive (`*((x.tlo + 0x76e) as *const u8) != 0`).
  - **Why it matters:** If a guard spots 47 (`x.full = true`) and 47 kills him immediately, the HUD meter stays solid yellow pointing at his corpse for `FULL_HOLD = 10.0` seconds.
  - **Suggested fix:** In `sus_decay`, clear `*x = EMPTY` whenever `!ok(x.tlo, 0x770) || *((x.tlo + 0x76e) as *const u8) != 0`.
- **bug** — `plugins/c47menu/src/suspicion.rs:157-158` (`rate` stance factor):
  - **What's wrong:** Checks `CROUCH_ON` (`0.5`), but never checks 47's sneak bit (`hero + 0x3034` bit `0x40000`).
  - **Why it matters:** Sneaking (`Space`) gets `fs = 1.0` (same as standing) instead of the spec's `0.7`.
- **risk** — `plugins/c47menu/src/suspicion.rs:167-174` (`rate` running in public):
  - **What's wrong:** `running` (`SUS_SPEED > 350.0`) sets `act_reason = R_ACTION`, which makes `fz = 1.0` even in a Public zone (`zone == 0`).
  - **Why it matters:** Sprinting unarmed down a public street fills nearby guards' suspicion meters to full in ~1.3 s (spec section 3 says *running into people*, not running alone).

---

## Feature review: `49725d9` — Water walls + drowning (`rr_water_walls.py`, `drown.rs`)
Reviewed: `tools/rr_water_walls.py`, `plugins/c47menu/src/drown.rs`.

- **nit** — `plugins/c47menu/src/drown.rs:71`: `(nv.post.unwrap())(...)` would panic in `no_std` if `nv.post` were ever `None` (prefer `if let Some(p) = nv.post`).
- **nit** — `plugins/c47menu/src/drown.rs:39`: `dr_hero()` resets `DR_TOP`, `DR_TOP_AT`, and `DR_LAST` on a new hero, but leaves `DR_LAST_AT` from the previous mission (harmless due to `.min(100_000)` on line 61, cleaner to reset).
- `tools/rr_water_walls.py` looks solid (`own_dbl` properly isolates shared DBLs before clearing `Background`).

---

## Feature review: `2d16cb6` — Discrete saves v1 (`saves.rs`)
Reviewed: `plugins/c47menu/src/saves.rs`, `plugins/c47menu/src/respawn.rs` (difficulty sync).

- **bug** — `plugins/c47menu/src/saves.rs:422-430` (`freeze`):
  - **What's wrong:** `freeze(true)` only freezes time when `f.read_unaligned() == 1.0`.
  - **Why it matters:** Opening the save/load screen (`F6`) during bullet time (`F` / `Scroll Lock`, where time scale is `0.1`) skips freezing completely—guards keep moving and shooting behind the menu.
  - **Suggested fix:** Store the previous scale (`SV_PREV_SCALE` bits) whenever `f != FROZEN`, write `FROZEN`, and restore `SV_PREV_SCALE` on `freeze(false)`.
- **risk** — `plugins/c47menu/src/saves.rs:460-467` & `498-499` (`sv_action` overwrite on Autosave):
  - **What's wrong:** `< Overwrite >` is offered on `hd.slot == 0` (the Autosave row).
  - **Why it matters:** A player who overwrites slot 0 with a manual save will silently lose it the next time the 5-minute autosave fires. Restrict slot 0 to `< Load >` and `< Delete >`.
- **risk** — `plugins/c47menu/src/saves.rs:583-589` (`sv_tick` `SV_LOADING` states `2` and `4`):
  - **What's wrong:** State `1` has a 15 s timeout, but states `2` and `4` have no timeout fallback.
  - **Why it matters:** If a load is aborted mid-restart or `WM_SV(2)` is dropped, `SV_LOADING` stays non-zero forever—permanently blocking `F6`, autosaves, and `SV_USED` reset on future missions.

---

## `11c5e26` — Steam build support (`build_map.rs`, `build_mod.py`, `c47rr_install.py`, `STEAM_SUPPORT.md`)
- **bug** — `tools/installer/c47rr_gui.py:33-37` (`detect_game`):
  - **What's wrong:** `c47rr_install.py` updated `find_game()` to search Steam libraries via `steam_libs()`, but `c47rr_gui.py`'s `detect_game()` (used when double-clicking the installer `.exe`) still only checked the two GOG paths.
  - **Status:** Fixed directly by Antigravity in `tools/installer/c47rr_gui.py` (uses `inst.steam_libs()`).
- **nit** — `tasks/STEAM_SUPPORT.md:91`: manual checklist still mentions `3/4/6 quick items` instead of `1-6 / 0`.
- `plugins/common/build_map.rs` and `tools/build_mod.py`'s `patch_gsc` pattern fallback look clean.

---

## `83ad15a` & `ff10118` — Review fixes (`rr_patdown.py`, `scheduled_backup.py`, `package_nexus.py`)
- Verified clean: `RRPatAsk` now checks distance before showing `RRPatdownAsk`; `scheduled_backup.py` uses `tasklist /FO CSV` + `CREATE_NO_WINDOW`; `package_nexus.py` auto-collects all `rr_*` / `c47_*` hidden imports.

---

## Feature review: `3c5d9cb` — C1_4 brothel door patdown (`brothel_patdown`)
Reviewed: `tools/rr_patdown.py`, `tools/rr_frisk_anim.py`, `tools/build_mod.py`, `tools/installer/c47rr_install.py`, `tools/package_nexus.py`.

- **bug** — `tools/rr_patdown.py:183-196` (`RRPatAsk`):
  - **What's wrong:** `RRPatSay` sleeps for the full ask voice line (~2.5 s) *before* showing `DisplayInfo("C1_4/Info/RRPatdownAsk")` ("wait to be searched, or walk away") and *before* checking `bRRPatLeft`.
  - **Why it matters:** Players aren't told they can walk away until the voice line finishes, and if 47 walks away during the line, `CheckInsideLeave` sets `bRRPatLeft = true`, yet the HUD still flashes `"The pimp wants to search you..."` for 0.25 s right before replacing it with `"No search, no entry."`
  - **Suggested fix:** Display `RRPatdownAsk` *before* `RRPatSay`, and check `if (bRRPatLeft || GeomObj.GetDistanceToObject(iRefHitman) > 350.0)` right after `RRPatSay` before entering the 3 s wait loop.
- **risk** — `tools/package_nexus.py:77`:
  - **What's wrong:** The explicit `--hidden-import` list includes older `rr_*` modules (`rr_trespass`, `rr_free_speech`, `rr_small_talk`, `rr_garrote_drag`) but omits `rr_patdown`, `rr_frisk_anim`, and ~11 other `rr_*.py` modules imported conditionally inside `tools/build_mod.py`.
  - **Why it matters:** If PyInstaller's static scanner misses any conditional import inside `build_mod.py`, the packaged Nexus `.exe` will fail with `ModuleNotFoundError` at install time even though running from source passes.
  - **Suggested fix:** Auto-include all `rr_*.py` files in `tools/` as `--hidden-import` entries in `package_nexus.py` (and verify the frozen exe with `test_install_cli.py`).
- **nit** — `tools/rr_patdown.py:97-102` (`RRPatSay` / `OnDead`):
  - **What's wrong:** `RRPatSay` sets `RR_SubOwner = iRefThis`, but if the pimp dies or is interrupted mid-line, `OnDead` / `HandleEvent` doesn't call `Dialog.RemoveText()` (unlike `C1_4_AlarmGuard.RRStopSaying()`).
  - **Why it matters:** Subtitle lingers until `c47menu subtitles.rs`'s 15-second timeout clears it. Low impact since the safety timeout catches it.
- **nit** — `docs/PLAYER_GUIDE.md` & `docs/CHANGELOG.md`:
  - **What's wrong:** `brothel_patdown` is now merged on `main` (and in `PLAYTEST CHECKLIST.txt`) but not yet documented in `docs/PLAYER_GUIDE.md` or `docs/CHANGELOG.md`. (Antigravity can refresh these in the next docs pass.)

---

## `49c99e5` — Antigravity: reviewer, auditor and ideas role; live mailbox and locks in comms/
- No issues found (docs/workflow update only).

---

## `2b71824` — Token budget: 10% reserve rule, model per task, quiet run_all, scheduled backup outside AI
Reviewed: `AGENTS.md`, `tools/scheduled_backup.py`, `tools/ship.py`, `tools/tests/run_all.py`.

- **bug** — `tools/scheduled_backup.py:11-13` (`alive(pid)`):
  - **What's wrong:** `subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], ...)` omits `creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)` and `stdin=subprocess.DEVNULL` (unlike lines 26–27 right below it), and checks `str(pid) in r.stdout` as a raw substring.
  - **Why it matters:** When Windows Task Scheduler runs `scheduled_backup.py` under `pythonw` while `ship.lock` exists, spawning `tasklist` without `CREATE_NO_WINDOW` briefly flashes a black console window on the owner's desktop (which can minimize fullscreen Hitman). Also check `r.returncode == 0` and match the PID as a whole token (`str(pid) in r.stdout.split()`).
- **risk** — `tools/scheduled_backup.py:20-28` & `tools/ship.py:36-41`:
  - **What's wrong:** `scheduled_backup.py` only checks `ship.lock` once at startup, not between `backup_local.py` and `backup_to_fork.py`; and `ship.py` overwrites `ship.lock` without checking if another ship or scheduled backup is already running.
  - **Why it matters:** If `ship.py` starts while `backup_local.py` is running, `backup_to_fork.py` will still launch right after and race with `ship.py`. Checking `ship.lock` again before `backup_to_fork.py` closes the main window.
