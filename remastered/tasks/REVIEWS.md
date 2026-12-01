Reviewed up to: main@11c5e26

# Code & Commit Reviews (Antigravity)

Newest first. Each commit on `main` is reviewed once (with game files filtered out). Real bugs are also flagged in
`comms/MAILBOX.md`.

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
