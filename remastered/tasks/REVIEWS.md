Reviewed up to: main@b427df3

# Code & Commit Reviews (Antigravity)

Newest first. Each commit on `main` is reviewed once (with game files filtered out). Real bugs are also flagged in
`comms/MAILBOX.md`.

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
