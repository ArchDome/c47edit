# Plan (c): the first Space on a briefing opens the Equipment page

A plan only. Nothing is built, because the owner has not said yes.
Read from the trial tree a2-join-trial-10c (14eb452c). The PC base join-9e5-base-tests (1c9dbbcf) was checked against it.
Line numbers are for 14eb452c unless marked "PC".

## 0. What the player gets
- A mission's briefing, first visit only. The first Space (or the pad's Start) turns to the Equipment page. That page already
  shows the kit ticked, each row's price and the money left. The next Space (or Start) starts the mission.
- A restart, a load or a second visit: Space starts at once, as it does today.
- No new text: no hint, no toast, no label on screen. The installer label for the switch is the only new words (see section 7).

## 1. Every function it touches

### laptop.rs (the LaptopSpace path)
| where | today | change |
|---|---|---|
| `lap_click_start` 112-133 | puts the cursor on a named button and queues its click (worker `lap_tick` posts down/up) | no change. It is used to click the briefing's Equipment button (name still to be probed, see risk R1) |
| `lap_tick` 142 -> `lsp_tick` 280-320 | the started / seen / quiet clocks; `ls_pure::over_next` resets | new: run `kit_tick` (the page-shown look and the fallback timer). When `LSP_STARTED` rises (`st && !was`, about line 305), also mark the mission "kit seen" |
| `lsp_scene_pushed` 252-261 (game thread, from `airport::am_load`) | a level push resets `LSP_KEY_AT` / `LSP_LEVEL_PUSHED` / `LSP_FILM` | new: note the mission code of the level push (`hideout_flow_pure::parse`, same idea as PC's `hf_scene`) and set `LSP_KIT = 0` (undecided) |
| `lsp_briefing` 332 / `lsp_unasked` 341 | what counts as "the briefing" | no change. The Equipment page is in the same laptop, so `lsp_briefing()` stays true there. That is why the second Space reaches `lsp_start` with no other help |
| `lsp_start` 347-352 | power request plus `LSP_MASK` | no change. `test_space_hint_static` check 4 needs it to stay free of `LSP_HINT` |
| `lsp_msg` 369-410, the `key_verdict` match at 401-408 | `KeyVerdict::Start` -> `lsp_start()` | `Start` first asks `ls_pure::kit_verdict(...)`. `Kit` -> `kit_turn(h)` and `lr(10, s, Some(0))`. `Wait` -> eat, `lr(11, ...)`. `Go` -> `lsp_start()` as before. `LSP_LAST` becomes 11 and the `LSP_RETURNS` doc gets 10 and 11 |
| `lsp_msg`, the Space key-up | key-up on the briefing gives `KeyVerdict::Eat` | the same Eat, and it also notes `KIT_UP = 1` (the release that arms the start) |
| `lsp_poll_space` 412 | masks a Space held after the start | no change (the kit turn sets no mask) |
| `laptop_action` 169-180 (pad, `Action::Menu`) | `if !repeat { laptop_power(h) }` | on the briefing (`lsp_unasked() && laptop_shown()`, not gated on `LSP_ON`): `!repeat` asks the same `kit_verdict`. `Kit` -> `kit_turn`, `Wait` -> nothing, `Go` -> `laptop_power` |
| `laptop_end_action` 182-186 | eats the release of Back / Menu | the Menu release also sets `KIT_UP = 1` |
| `lsp_hint` 427 | the hint text | no change ("no new text") |
| `c47menu_laptop_space` 462 | test ops 1-7 | new ops: 8 = this mission counts as kit seen, 9 = kit page off, 10 = on. A new read export `c47menu_kit_page()`: state, page shown, turns, fallbacks, seen bits |
| new `kit_turn(h)` | | `lap_click_start(h, EQUIP_BUTTON)`. If it returns false (no such button: a mission with no shop, C4_2 / C4_3 per `econ_pure.rs:23`), mark seen and set `LSP_KIT = GO` so this press starts the mission at once |

### ls_pure.rs (new pure rules, with unit tests)
- `key_verdict` 28-35 stays as it is.
- New `pub fn kit_verdict(state: Kit, page_shown: bool, released: bool) -> KitAct { Kit | Wait | Go }`.
- New `pub fn kit_next(state, page_shown, released, ms_since_turn) -> Kit` with states `Off | Due | Turned | Armed`, a
  `FALLBACK_MS` (1500) and `pub fn kit_due(on, seen_bit, load_running, plain_start) -> bool`.

### lean_route.rs / lean_route_pure.rs
- `lean_route_pure::go_on` 215, `hint` 222, `hint_on` 231, `straight_scene` 56: no change.
- `lean_route.rs lr_action` 85-98 runs before `laptop_action` in `input.rs do_action` 50. On a briefing `go_on` says Pass
  (no debriefing page), so Start reaches `laptop_action`. No change, but a static pin should keep that order.
- `lr_push` 158-167 (the new player's C0_1_Pre -> C1_1_Pre): no change (see section 3).

### checkpoint.rs (straight-in, loads)
- `ck_straight_in` 1443, `ck_menu_go` 1450, `ck_straight_runs` / `ck_straight_loaded` 1441-1442, `menu_route` 2340 (exit at 2346
  on `CK_SI_LOADED`, plain end at 2468): **no change**.
- Read-only use: the "a load is running" test for `kit_due` is `CK_PHASE in 1..=4 || RS_STATE != 0 || SV_LOADING != 0`. That
  is `hideout_flow.rs ours()` (96) **minus phase 5 with `CK_MR_PLAIN != 0`**. A plain start or the straight-in is a fresh
  first visit, so the kit page applies there. Add a small `pub(crate) fn ck_load_running() -> bool` in checkpoint.rs next to
  `ck_route_idle` (1434).
- The load's own briefing press (`AutoBriefing`, 1705-1712, `rs_press(h, 0x1b, ...)`) is an Esc, our own (`lk_own_key`). It
  passes `lsp_msg` as before and is never a kit turn.

### The pad
- Start: `input.rs pad_message` (about 425-447) -> `do_action` 47 -> `lr_action` 50 (Pass) -> `laptop_action` 63 -> Menu.
  The release goes `end_action` 81 -> `lr_end_action` 84 -> `laptop_end_action` 85. Repeats come in flagged `wp & 0x100`.
- A (`Action::Accept`): `nav_click` of the picked button, or the game's Enter (input.rs 442). **Not changed**: A clicks what the
  D-pad picked, so on the Equipment page it ticks rows as today.

### How the Equipment page is opened (new; nothing in the tree does it yet)
- Today `sStateOverride` (lappage.rs 3-10, `lp_safe` 77) works only at the laptop's start. Nothing switches the page of a laptop
  that is already open.
- Way A (preferred): click the briefing's own Equipment button with `lap_click_start(h, b"Button...")`. That is the same helper
  as Back / Power, the same for keyboard and pad, and it runs the engine's own page change. Its name is not known: probe it with
  the existing export `restart.rs c47menu_shown_buttons` (93) on a briefing (A3 runs it, one game).
- Way B (fallback, riskier): switch the laptop's state by name `"StateEquipmentBase"` (it passes `lp_safe`) through the
  laptop's vfunc 0x494 / 0x4a0, the way 0x0fd2dcb0 does. The playtest 017 crash came from a wrong state name, so only after a
  probe.
- "Page shown" (read by the worker in `kit_tick`): a shown `StateEquipment` object for which `StateEquipmentBase` exists. Make
  `lappage.rs lp_page_state` (86) `pub(crate)` and compare its output. Do not use `dual_buy DB_STATE` (`db_build` 177): it is
  set only with DualBuy on.

### coin.rs / the shop's ticked rows
- No change. The ticking is the game's own: `0x0fd31840` (dual_buy.rs `db_build` 177: "the game has just ticked again what
  was bought here"). The price and money are the stock page's.
- `coin.rs co_fill` 313 (the coin's price set in the page's fill, `VT_EQUIP + 0x8`) runs on the same fill however the page is
  opened.
- The hand-over (`lSelectedItems` written when the laptop closes, `0x0fd32660`, dual_buy.rs 23-30) is the same with or without
  a page visit.
- Read-only exports for the tests: `c47menu_coin_row` (coin.rs 330: price, ticked, money), `c47menu_dual_row` (dual_buy.rs 479),
  `c47menu_shop_rects` (444).

## 2. "Once per mission": where it is kept
- In memory: `KIT_SEEN: u16`, one bit per `LEVEL_ROWS` row (13 missions), for the engine's current profile
  (`profiles.rs pf_engine_hash()` 258, read whatever the switches).
- On disk, so a load or a visit after quitting the game also starts at once: `c47menu.ini [KitPage] P<hash hex>=<bits hex>`.
  The worker writes it with WritePrivateProfileStringA, as `training_tips.rs` keeps `[TrainingTips] Seen` (18-19, 59-80).
  It is read when `pf_engine_hash` changes.
- A bit is set:
  (a) when the kit page is turned;
  (b) when the mission starts by any way (`LSP_STARTED` rising in `lsp_tick`: power click, mouse, Esc with LaptopSpace off,
      pad, a load's AutoBriefing);
  (c) when `kit_turn` finds no Equipment button.
  You cannot save before a mission has started, so every saved game's mission already has its bit.
- `kit_due` at a briefing's first draw: switch on, bit clear, `!ck_load_running()`. If a load is running, start at once even
  with the bit clear (old saves from before the feature, or a profile renamed).
- Restart: a QuickRestart, F11 or death restart pushes the level again. `lsp_scene_pushed` sets `LSP_KIT = 0`, and the bit
  set by (b) makes `kit_due` false.
- Second visit, same session or a later one: the bit is in memory or in the ini.
- The hideout flow (C1_2_Laptop renamed from C0_1_Pre): the first visit of C1_2, so the kit page shows. The code comes from the
  renamed push. PC 00e5f80d puts `hf_scene` before `lsp_scene_pushed` in `am_load`; keep that order.

## 3. The straight-in for a new player (menu_route, ck_straight_in, PHASE 5)
- The PC's path today (f2f3d1c5, in both trees): `lr_tick` -> `ck_straight_in` (phase 5, `CK_STRAIGHT 1`, `CK_MR_PLAIN 1`).
  The profile list's Ok pushes C0_1_Pre, which `airport am_load` -> `lr_push` swaps for C1_1_Pre and calls
  `ck_straight_loaded`. `menu_route` (2346) then ends the route on its next step (phase 0). After that: C1_1's arrival film
  (`LSP_FILM` holds the clock), then the briefing laptop.
- How they interact: by the time the briefing draws (3 s of film or more), phase is 0. `kit_due` would see no load either way,
  because phase 5 with `CK_MR_PLAIN != 0` is counted as a fresh start, not a load. So the new player's C1_1 briefing gets the
  kit page: first Space -> Equipment, second Space -> start.
- None of `ck_straight_in`, `ck_menu_go`, `menu_route`, `lr_push`, `ck_route_idle`, `straight_scene` or `CK_SI_LOADED` is
  written or read for writing. The kit code only reads `CK_PHASE` / `CK_MR_PLAIN` / `RS_STATE` / `SV_LOADING`.
- The film rule stays: `film_next` / `started_next` decide "briefing". `kit_due` asks only after `lsp_briefing()` is true.
- One thing to watch: `kit_turn` uses `lap_click_start`, which moves the menu pointer. `MR_CLICK` (the route's click helper)
  is idle by then (phase 0). As a guard, `kit_turn` refuses while `!ck_route_idle()`, so it never clicks over a route's click.

## 4. Space held down: one press never does both
- Today the down/up edge is read in `lsp_msg` (laptop.rs 376-377): `down = msg == WM_KEYDOWN`, `repeat = lp bit 30`.
  `key_verdict` (ls_pure 31) gives Start only for `down && !repeat`; repeats and the key-up are Eat. The game's polls go
  through `load_lock lk_gaks` 495 -> `lsp_poll_space`. For the pad, the edge is `wp & 0x100` (repeat) and `wp & 0x200`
  (release) in `input.rs pad_message`.
- The guard is the `kit_next` state machine:
  - `Due` -> on a fresh down: `kit_turn`, state `Turned`, `KIT_UP = 0`, `KIT_AT = now`.
  - `Turned`: every Space down is eaten, even one without the repeat bit (a synthetic down, a down lost through focus).
    Leave only when (page shown, or `FALLBACK_MS` passed with no page: a lost click, so the player is never stuck) **and** a
    release has been seen after the turn (`KIT_UP`, set on WM_KEYUP / the Menu release). Also leave if the poll reads the key
    up (`GetAsyncKeyState`, in `kit_tick`) in case WM_KEYUP was lost. Then state `Armed`.
  - `Armed`: the next fresh down -> `Go` (`lsp_start`). Its hold is masked as today.
- So holding Space from the briefing never starts the mission, however long the hold or whatever the repeat rate. Only a new
  press after the page has shown does.
- If the player opens the Equipment page by himself first, `kit_tick` sees the page shown while `Due` and goes straight to
  `Armed`. The first Space then starts.
- Back from the Equipment page (the mouse, or the pad's B -> ButtonBack): still `Armed`. The next Space starts from any page.

## 5. Tests

### Changed (game tests: written for A3, not run here)
- `test_laptop_space.py` step 2 (40-70). New 2a: Space down, 6 repeats, up -> laptop still up, no Pop Scene, starts count
  (`ls()>>16`) unchanged, `c47menu_kit_page` reads Turned -> Armed and page shown (a shot "2a_equipment.png"), repeats eaten.
  2b: the old step 2 (held Space starts, mask, release).
  New 2c: F11 restart -> briefing -> one Space starts at once (`kit_page` reads Off, bit set).
  `--stock`: op 9 (kit off) -> 2a expected FAIL.
- `test_new_player_e2e.py` step 6 (242-258) and step 19 (341-349). `start_briefing` (365) becomes two presses: the first checks
  the Equipment page shown, the kit ticked (`c47menu_dual_row` / `c47menu_coin_row` money >= 0) and the laptop up; the second
  starts. `by_space` stays `st1 != st0` (+1 from the second press). The pad run does the same with two Start taps. Step 6
  shows the straight-in and the kit page work together. PC base: its e2e differs by 67 lines (no SpaceHint), so adapt it
  there too.
- `test_menu_gt_lean_route.py` `part_straight` (198): "47 stands in C1_1 after its briefing" needs the two-press start. Parts
  1 / 1m end at "the next briefing laptop is up" and do not change.
- `test_space_hint_static.py` (trial only; the PC base has no such file): unchanged. Its check 4 (`lsp_start` never reads
  `LSP_HINT`) still holds, because the kit branch lives in `lsp_msg`. Add one row: no new briefing text literal in
  laptop.rs / ls_pure.rs.
- `headless.py` (`_laptop_space_default` 2327, `briefing_power` 2359): the kit page goes off (op 9) unless the game asks for
  `kit_page=True`, so the 78 files that call `briefing_power` keep their timing. Also: `test_hideout_trip`,
  `test_laptop_space_hitch`, `test_briefing_power_flicker` / `_unit`, `probe_new_c1_1` (LaptopSpace=1 tests). Either they pass
  `kit_page=False`, or `briefing_power` learns to press a second time when `c47menu_kit_page` reads Turned/Armed.

### New
- Unit (ls_pure.rs, `test_plugin_units`):
  - a held Space never gives `Go` (Due -> down -> 20 repeats -> no up -> still Turned);
  - a release before the page shows -> Turned, then page -> Armed;
  - the fallback after `FALLBACK_MS` needs the release too;
  - Armed + a fresh down -> Go;
  - the page already shown at Due -> Armed;
  - `kit_due` is false with the bit set, false with a load running, and true for a plain start (phase 5 with
    `CK_MR_PLAIN != 0`);
  - the seen bits per row, and the ini string round trip.
- Static `test_kit_page_static.py`. It checks:
  - `features.ini kit_page`, build_mod writes `[Menu] KitPage`, a plain label in `c47rr_labels` (not HIDDEN), `lib.rs` reads it
    (next to 821-823);
  - `lsp_msg` asks `kit_verdict` before `lsp_start`, and `laptop_action` asks it before `laptop_power`;
  - the kit code never writes `CK_PHASE` / `CK_STRAIGHT` / `CK_MR_PLAIN` / `CK_SI_LOADED`, and `ck_straight_in` / `menu_route` /
    `lr_push` are unchanged (body hashes against 14eb452c);
  - `lr_action` still comes before `laptop_action` in `do_action`;
  - no new text literal;
  - `--stock` = `lsp_msg` without the kit branch -> FAIL.
- Game `test_kit_page.py` (C1_2 from the mode page). It checks:
  - first Space -> Equipment, ticked rows, money read;
  - second Space -> mission;
  - F9 load -> briefing -> one Space starts;
  - quit to the menu, C1_2 again -> one Space starts;
  - the pad run: Start held 2 s -> Equipment only, release, Start -> mission.

## 6. Risks
- R1: the Equipment button's name on the briefing laptop is unknown (only ButtonPower / ButtonBack / ButtonMenu / ButtonOk are
  named in the code). It needs one probe game (`c47menu_shown_buttons`) before anything can be built. If no button opens the
  page, Way B (state switch by name) carries crash risk (playtest 017).
- R2: missions with no shop page (C4_2, C4_3 per econ_pure, maybe the training): no button, so start at once. The rule must
  look up the button, not a list.
- R3: the pointer move from `lap_click_start` can leave the cursor hovering over a shop row (stock hover only). A pad user sees
  the pointer jump.
- R4: the "seen" bits live in c47menu.ini, keyed by a hash of the profile name. A deleted and remade profile with the same name
  never sees the kit page again. A hash collision is very unlikely. The ini write runs on the worker, never in a hook.
- R5: the PC base shows the briefing line "Space: start" (no SpaceHint switch there). The first Space then does not start: the
  line says one thing and does another, and "no new text" forbids changing it. In the trial tree SpaceHint=0 by default, so
  there is no line.
- R6: the hold guard rests on WM_KEYUP or the poll seeing the release. Both lost, plus no page, would leave Space eaten. The
  fallback still needs a release, so a stuck key = no start until released. That is intended, but it must be tested.
- R7: headless ripple: 8 test files run with LaptopSpace=1, and `briefing_power` is shared by 78. Without the op-9 default,
  many tests would spend a 6 s try on the shop.
- R8: Esc on the Equipment page during Turned/Armed is still eaten (it is the briefing). The only way back is ButtonBack (mouse
  or B). That matches today's "Esc does nothing on the briefing", but players may expect Esc to leave the shop.
- R9: the trial and PC base differ in laptop.rs / lean_route_pure.rs / checkpoint.rs (SpaceHint, `mr_no_click`,
  `c47menu_ck_screen`). The change touches none of those lines, but the patch needs re-anchoring for each tree.

## Proven / not proven
- Proven by reading:
  - the edge reads (lsp_msg, the pad's repeat/release flags);
  - the straight-in sequence and when it ends (phase 0 before the film ends);
  - that `lsp_briefing()` stays true on another page of the same laptop;
  - that the ticking and prices are the stock page's.
- Not proven:
  - the Equipment button's name, and that clicking it switches the page on a briefing;
  - that the briefing laptop of every mission has that page;
  - the page-shown read on a briefing (`lp_page_state` was measured only on in-mission laptops).
