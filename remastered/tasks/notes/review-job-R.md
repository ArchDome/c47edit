# Job R — Review of `comms/review/28-course-shots-and-ending.diff`

Scope: four commits in `comms/review/28-course-shots-and-ending.diff` (`course_pure.rs`, `courses.rs`, `hideout_flow_pure.rs`, `hideout_flow.rs`, with addresses/offsets stripped to `ADDR`/`OFFS` placeholders), cross-checked against `comms/review/11h-src/`.

---

## Findings (8, ordered by severity)

### 1. Quitting in `EndIn` / `EndPre` consumes `title_page`, so finishing via "Continue: the ending" never triggers `page_now` / `mp_due()`
- **Where:** `hideout_flow_pure.rs` diff lines 258, 267-275 (`end`, `push`, `take_page`); `hideout_flow.rs` diff lines 227-229.
- **How a player gets there:**
  1. Beat `C5_2` (`end(LAST, true, ...)` sets `self.title_page = true`, `phase = Phase::EndArmed`).
  2. Enter `EndPre` (`To::EndPre`) and `EndIn` (`To::HideoutEnd`), where `self.title_page` remains `true`.
  3. Exit to the main menu (`"Intro"` with `!cx.ours`) or abort before walking to the exit stairs; later select **"Continue: the ending"** (`resume_end` / `resume_end_last` -> `Phase::EndResume` -> `EndIn`), finish the night hideout, and take the exit (`To::Title`).
  *(Also reached directly in a single session on a **second** campaign ending via `"Continue: the ending"` after the first ending already consumed `title_page`.)*
- **What goes wrong:** On the early `"Intro"` (`!cx.ours`) exit from `EndIn` (line 491) or `EndPre` (line 468), `route()` falls into `Phase::Idle` returning `To::Keep`. `push()` computes `title = to == To::Keep && eq_ci(name, b"intro") && !cx.ours` = `true`, sets `self.page_now = true` (opening the mode page on an aborted exit), and clears **`self.title_page = false`**. When the player later resumes (`resume_end` / `resume_end_last` never calls `end()`) and finishes the night hideout at `To::Title`, `self.title_page` is already `false`, so `take_page()` returns `false` and `mp_due()` is never called after the campaign's true end.
- **Severity:** **HIGH**

---

### 2. Death, `F11` restart, or load in `EndIn` / `In(n)` (and `EndResume` on `C0_1_Pre`) leaves stale `strPreScene`, launching `C5_2` or `<N>` instead of `C0_1`
- **Where:** `hideout_flow_pure.rs` diff lines 150-156 (`pre_scene`), plus `hideout_flow_pure.rs:426, 473, 486`; `hideout_flow.rs` diff lines 130-134; `death.rs` (`dh_terminate_own`).
- **How a player gets there:**
  1. Beat `C5_2` and enter the night hideout (`To::EndPre` sets `strPreScene = "C5_Sanitarium\\C5_2_Pre"`, then `C5_2` is rewritten to `To::HideoutEnd` while `strPreScene` stays `C5_2_Pre`). Inside `EndIn`, die (`dh_terminate_own` pushes `C0_Training\C0_1_Pre` with `!cx.desk`), press `F11`, or reload.
  2. Or inside a regular hideout `Phase::In(n)` after `strPreScene` holds `<N>_Pre` or `<M>_Pre` (from `To::Pre(n)`, debriefing, or `ec_training_passed`), die or press `F11` (`C0_1_Pre` with `!cx.desk`).
  3. Or select **"Continue: the ending"** via `C0_1`'s row (`Phase::EndResume` + `C0_1_Pre` at line 473) when `strPreScene` still holds `C5_2_Pre` / `<N>_Pre` / `C1_1_Pre`.
- **What goes wrong:** In all three paths `route()` returns **`To::Keep`**, and `pre_scene(To::Keep)` returns **`0`**, so `ec_set_pre_scene` is never called. When `C0_1_Pre`'s `StatePreScene` finishes, it reads the stale `strPreScene` (`C5_Sanitarium\C5_2_Pre` or `<N>_Pre`) and pushes **`C5_2`** (or `<N>`) instead of `C0_Training\C0_1`. Because `EndIn` / `In(n)` / `EndResume` do not expect that level, `route()` drops to `Phase::Idle` (`434, 482, 491`), ejecting the player out of the hideout into `C5_2` (or `<N>`) — and after an `EndIn` death, leaving `title_page == true` in `Phase::Idle` until a subsequent `"Intro"` exit!
- **Severity:** **HIGH**

---

### 3. Loading a save after winning `C5_2`, cancelling a route, or starting another mission leaks `title_page = true` into later gameplay
- **Where:** `hideout_flow_pure.rs` diff lines 258, 267-275 (`end`, `push`), vs `resume()`, `resume_home()`, `resume_save()`, `cancel_end()`, and `Phase::EndArmed` / `Phase::Credits` (`hideout_flow_pure.rs:455-465`).
- **How a player gets there:**
  1. Win `C5_2` (`end(LAST, true, ...)` -> `Phase::EndArmed`, `title_page = true`).
  2. From `EndArmed` (or `EndPre` / `Credits`), load a save (`F9` or main-menu Load Game via `sv_menu_load`, which pushes `Intro` with `cx.ours == true`), OR cancel (`cancel_end()`), OR (when `credits_first == true`) launch a mission from `Phase::Credits` (`has_folder(name)` -> `Phase::Idle`).
  3. Later in that loaded/started mission, exit to the main menu (`"Intro"`, `!cx.ours`) without completing it.
- **What goes wrong:** Only `end()` and a triggered `self.page_now` clear `title_page`. An `"Intro"` push with `cx.ours == true` sets `title = false` in `push()`, leaving `self.title_page == true` while `phase` leaves the ending (`Idle` / `HomeResume` / `In(n)`). Quitting the later unrelated mission (`To::Keep` + `"Intro"` + `!cx.ours`) fires `page_now = true` and opens the post-campaign Mode Page on a routine quit.
- **Severity:** **HIGH**

---

### 4. `end()` sets `title_page = true` on Free Play `C5_2` wins and when `EndArmed` skips the ending on bankruptcy (`cx.broke`)
- **Where:** `hideout_flow_pure.rs` diff line 264 (`self.title_page = code == LAST && success;`).
- **How a player gets there:**
  - Win `C5_2` in Free Play (`end_free_play(LAST, true)`) and return to the title (`"Intro"`, `!cx.ours`).
  - Or win `C5_2` in Campaign while bankrupt (`cx.broke == true`), so `EndArmed` rejects `EndPre` (`hideout_flow_pure.rs:456-458` -> `Phase::Idle`, `To::Keep`) and skips the night hideout (`c52_booked == false`, line 512).
- **What goes wrong:** `end()` sets `title_page = true` unconditionally whenever `code == LAST && success`, ignoring Free Play and ignoring whether the ending is actually booked (`!cx.broke`). Returning to `"Intro"` (`To::Keep`, `!cx.ours`) fires `page_now = true` and `mp_due()` after Free Play or a skipped/bankrupt end.
- **Severity:** **MEDIUM**

---

### 5. `push()` matches exact `"intro"`, missing `"Intro.zip"`, so Pause `"Exit to main menu"` can carry `title_page = true` into a new campaign
- **Where:** `hideout_flow_pure.rs` diff line 271 (`eq_ci(name, b"intro")`), vs `pause_diff.rs:52` (`case 7: pop all, push Intro.zip`) and `hideout_flow_pure.rs:464` (`"Intro.zip"`).
- **How a player gets there:**
  1. Win `C5_2` (`title_page = true`), enter `EndIn`, and exit via the pause menu when the engine pushes `"Intro.zip"` (`pause_diff` with `MP_ON != 0` calls `mp_due()` directly).
  2. On the Mode Page, start a **new campaign** (`Go::CampaignAgain` in `mode_page.rs` calls `ep_clear()`, not resetting `Flow::title_page`).
  3. Exit from `C0_1` (or `C1_1` before winning) via `"Intro"`.
- **What goes wrong:** `"Intro.zip"` fails `eq_ci(name, b"intro")`, so `page_now` is not triggered and `title_page` is not cleared across the menu return or `Go::CampaignAgain`. It stays `true` inside the brand-new campaign and triggers `mp_due()` on an ordinary exit. Conversely, any return to the title from a finished/aborted ending flow that pushes `"Intro.zip"` instead of `"Intro"` fails `eq_ci(name, b"intro")` and never sets `page_now`.
- **Severity:** **MEDIUM**

---

### 6. `pre_scene(To::EndPre)` writes `"C5_Sanitarium\\C5_2_Pre"` even though `HideoutEnd` enters; `To::Pre(C3_1)` writes `C3_1_Pre` before `airport.rs` rewrites to `Airport`
- **Where:** `hideout_flow_pure.rs` diff lines 150-156 (`pre_scene`); `airport.rs:88-109` (`am_load`).
- **How a player gets there:**
  - (a) Trigger the campaign ending (`EndPre` -> `EndIn` / `HideoutEnd`).
  - (b) From `Phase::In(31)` with `briefed == true` and `[Menu] AirportMission=1`, click the desk to go to `C3_1` (`To::Pre(31)`).
- **What goes wrong:**
  - (a) `pre_scene(To::EndPre)` writes `C5_Sanitarium\C5_2_Pre` into `strPreScene` so `C0_1_Pre` pushes `C5_2` for `EndPre` to hijack as `HideoutEnd`. The written name (`C5_2_Pre`) differs from the level entered (`HideoutEnd`), and `strPreScene` stays poisoned with `C5_2_Pre` throughout `EndIn` and across `To::Title` (where `pre_scene` returns `0`), directly causing Finding 2 on any `C0_1_Pre` reload/death.
  - (b) `am_load` calls `hf_push` (line 88) before `rewrite(s)` (line 109), so `pre_scene(To::Pre(31))` writes `C3_BudapestHotel\C3_1_Pre` while `am_load` swaps the scene to `C3_BudapestHotel\Airport_Pre` -> `Airport`. (Currently harmless only as long as `am_load` rewrites both `C3_1_Pre` and `C3_1`, but fragile if `Airport` stops aliasing `C3_1`.)
- **Severity:** **MEDIUM**

---

### 7. `crs_fire_msg` refuses 47's hits when `blk == 0`, `blk + 8 == 0`, or `res(sref)` resolves to a non-47 entity (explosions, thrown knives/items, projectile/weapon refs) — stalling `FireTrainingList` permanently
- **Where:** `courses.rs` diff lines 82-96 (`crs_fire_msg`) and `course_pure.rs` diff line 14 (`target_hit_ok`).
- **How a player gets there:** On `C0_1`'s maze or training range, hit a `VT_FIRE` target with:
  - an **explosion** (blast `ProjectileHit` where `blk` is null/`< OFFS`, `blk + 8` is `0`, or `blk + 8` is the bomb/grenade ref);
  - a **thrown knife or thrown item** (note: `knives.rs:265` and `throw_any.rs:303` only target `alive_char`, never `VT_FIRE`, so only a physical knife/item collision reaching `ProjectileHit` hits the target, typically with `sref == 0` or the item's ref);
  - or any **dart / second-pistol** projectile if its `ProjectileHit` block passes `0` or the weapon/left-hand/projectile ref in `blk + 8` instead of `HitmanGround` / `h` / `[h + OFFS]` *(cannot verify exact `OFFS` or stock left-hand/blowgun caller offsets statically because addresses/offsets are stripped from the diff and stock engine code is not here)*.
- **What goes wrong:** Whenever `sref == 0` or `res(sref)` is an item/bomb/dart/sub-object rather than `h` or `[h + OFFS]`, `target_hit_ok(sref, me, by_hero)` returns `false`. `crs_fire_msg` increments `CRS_FIRE_REFUSED` and returns `0`, skipping `orig(this, msg)`.
- **What happens to the list of targets when a hit is dropped:**
  - If a **dummy/NPC** hit is dropped, the target stays standing as intended so 47 still shoots it.
  - If **47's** hit is dropped, the `FireTraining` target never processes `ProjectileHit`, never falls, and never signals completion to its `FireTrainingList`. Because the range's `FireTrainingList` chains pop sequentially and downstream lists wait for `"ok"` from the previous list (`course_pure.rs:1118-1120`), **the list permanently stalls on that target**; later targets never pop, and the run ends with `< 24/24` targets (`verdict == FAIL`, `score == 0`, `course_pure.rs:698-708`) or times out at `MAX_RUN_MS`.
- **Severity:** **MEDIUM**

---

### 8. `crs_fire_msg` can still let a dummy/non-47 hit pass on unpatched target vtables, non-`FIRE_PHIT_ID` messages, or stale `SUS_HERO`
- **Where:** `courses.rs` diff lines 75-96 (`crs_fire_init`, `crs_fire_msg`); `suspicion.rs:238-248` (`sus_hero_ptr`).
- **How a player / test gets there:** If a course target uses a subclass vtable other than `VT_FIRE`, if `cur != rb(FIRE_MSG_FN, ...)` prevented `crs_fire_init` from hooking (`CRS_FIRE_ORIG == 0`), if an NPC/dummy drops a target via a message other than `u32at(this + FIRE_PHIT_ID)`, or if `sus_hero_ptr(nv)` returns a stale dead `SUS_HERO` pointer during the 250 ms refresh window (`suspicion.rs:240-243`) whose `[h + OFFS]` matches. *(Note: `target_hit_ok` checks `sref != 0` first, so `HitmanGround == 0` alone does not let an `sref == 0` shot pass.)*
- **What goes wrong:** `crs_fire_msg` is bypassed or falls through to `orig(this, msg)`, allowing a non-47 hit to knock down a target and advance `FireTrainingList` early.
- **Severity:** **LOW**

---

## Missing tests (Question 4)

1. **`hideout_flow_pure.rs` unit tests for `title_page` / `page_now`:**
   - **Night hideout quit -> resume -> finish:** `end(LAST, true, false)` -> `EndPre` -> `EndIn` -> `push(b"Intro", PLAIN)` -> `resume_end()` / `resume_end_last()` -> `EndIn` -> `To::Title`: assert `take_page()` is `false` on the early quit and `true` only when finishing `To::Title` (catches **#1**).
   - **Campaign end twice in one session:** `C5_2` won -> finish (`To::Title`, `take_page() == true`) -> `resume_end()` -> finish (`To::Title`): assert `take_page()` behavior matches design (catches **#1**).
   - **`C5_2` won -> load / cancel / Free Play / bankrupt / `"Intro.zip"` -> new campaign:**
     - `EndArmed` -> `push(b"Intro", OURS)` (load) -> mission -> `push(b"Intro", PLAIN)`: assert `!f.take_page()` (catches **#3**).
     - `end_free_play(LAST, true)` -> `push(b"Intro", PLAIN)` and `EndArmed` with `cx.broke = true`: assert `!f.title_page && !f.take_page()` (catches **#4**).
     - `EndIn` -> `push(b"Intro.zip", PLAIN)` -> `end(11, ...)` or new-campaign `C0_1` -> `push(b"Intro", PLAIN)`: assert `"Intro.zip"` does not leak `title_page` into a new campaign (catches **#5**).
2. **`hideout_flow_pure.rs` unit test tracking simulated `strPreScene` across `pre_scene`:**
   - Assert `strPreScene` equals `"C0_Training\\C0_1_Pre"` before every `C0_1_Pre` that stays `C0_1_Pre` (`Phase::In(n)` line 426, `Phase::EndIn` line 486 after `To::EndPre`, `Phase::EndResume` line 473) — and explicitly test `EndIn` death (`C0_1_Pre` `!cx.desk`) does not push `C5_2` (catches **#2**, **#6**).
3. **Course shot filter unit (`course_pure.rs`) & live game tests (`test_courses`):**
   - `course_pure.rs`: test `target_hit_ok` / hit classification with `sref == 0`, weapon/bomb refs, `me == 0`, and non-47 shooters so explosions/thrown items/secondary weapons are covered explicitly rather than collapsed into `sref == me || by_hero`.
   - Live `C0_1` game test: (a) trigger an NPC/dummy `ProjectileHit` on an active `FireTraining` target and assert `CRS_FIRE_REFUSED > 0` and the target remains standing without advancing `FireTrainingList`; (b) shoot targets with 47's primary pistol, dual/second pistol, thrown weapon, and explosion (confirming expected pass vs stall on `FireTrainingList`).
