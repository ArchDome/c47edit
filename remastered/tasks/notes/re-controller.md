# re-controller: rebinding screen, button glyphs, weapon wheel - feasibility (2026-12-02)

Game-free study for the owner's controller plans. Read: the mod's own controller code on main (`plugins/c47menu/src/
input.rs`, `pad_game.rs`, `items.rs`, `options.rs`, `hints.rs`, `inv_squares.rs`, `ctx_hold.rs`, `overlay.rs`), FIXES
"Input actions + controller support", the decompiles (HitmanDlc / EngineData / system.dll; ReVa not available).
**V** = read in code, **I** = inferred, not yet run.

## Where things stand (V: already built and tested)

- **Input source:** XInput only (`xinput1_4.dll`, else `xinput9_1_0.dll`, loaded at runtime), controller 0
  polled by the c47menu worker every 10 ms (input.rs `pad_tick`, test hook `c47menu_fake_pad`).
- **Menus + laptop (stage 1):** buttons -> `Action` (Up/Down/Left/Right/Accept/Back/Menu/PageNext/PagePrev) via
  `[Controller]` in c47menu.ini (`Accept=A`, `Back=B`, ... `DeadZone`, `RepeatDelay`, `RepeatRate`) -> `do_action`
  on the game thread (WM_APP+0xc47). Tests: test_controller_menus, test_laptop_keys, test_options_pad.
- **Missions (stage 2, pad_game.rs):** left stick walk (+Run past `RunAt`), right stick added to the engine's mouse
  accumulators (ZSysInterface +0xa95 / +0xa99), RT fire (left click at window centre), LT sneak, A action, X
  reload, Y holster, B drop, LB/RB prev/next item (the wheel path), D-pad quick keys 1/2/5 + map, R3 view, Start
  Esc, Back laptop; rumble on shots. Keys are posted with the scan codes of the PLAYER'S Hitman.cfg, so rebinding
  the keyboard keeps the pad working. **The gameplay button map is a hard-coded table** (pad_game.rs ~line 161,
  `map: [(u16, u32); 14]`). Tests: test_controller_game, test_pad_game.
- **Options pages** (options.rs): "Mouse & Keyboard > More settings > Mod & controller" has controller in missions,
  look speed, dead zone, rumble. Not done (FIXES): controller button rebinding, glyphs.

## (a) Engine input facts (V)

- **No joystick code in the engine:** no DirectInput / joystick / XInput anywhere in HitmanDlc, EngineData, system.dll
  or hitman.exe. Keys come from window messages plus `GetKeyboardState` / `GetAsyncKeyState` (system.dll), so a
  plugin feeding key messages (what pad_game does) is the right way in.
- **Bindings:** `Hitman.cfg` `<Controls><Mapping Action="WalkForward"><Key SCode="31"/></Mapping>...`. SCode = scan
  code; >= 256 = mouse (356 = left button). EngineData parses and writes it (`Mapping` / `SCode` strings:
  0x0ff61f30 / 0x0ff62690 read, 0x0ff615a0 write); the input manager (ZSysInterface +0x37b1, vfunc 0x24 =
  "is action <name> pressed") works on its own parsed copies (keys.rs: repointing HitmanDlc's default table at
  0x0fee2f19 does nothing). Actions not in the cfg keep HitmanDlc's default table (0x0fee2e2c: ActivateContext = right
  button, SelectNext1/Prev1 = wheel, SlowMotion = Scroll Lock, MultipleSelection = Ctrl ...).
- **Key names in the stock key list:** system.dll **0x0fface50** `name(out, scancode)`: < 256 ->
  `GetKeyNameTextA(scancode << 16)`, else its own strings ("Mouse 1".."Mouse 3", wheel). A hook there could return
  pad button names for a reserved code range if pad buttons ever went into Hitman.cfg (I: not needed, see below).
- **Key names inside game texts:** the HUD / context-menu texts are locale strings; hints.rs already rewrites
  "Drag" / "Take clothes" in place to "Drag (B)" from the current keyboard binds (pooled 33-byte blocks, so <= 32
  chars). The game's text renderer only draws font glyphs: **button pictures can't go inside engine text**.

## (a) Rebinding screen + glyphs: what to hook

**Rebinding (plugin-side, no engine work):**
1. Make pad_game's table data: `[ControllerMap]` in c47menu.ini, one line per game action (`Fire=RT`, `Action=A`,
   `Reload=X`, ... plus `Quick1=DpadLeft` ...), defaults = today's table. pad_game reads it at start and on a "bindings
   changed" counter (like hints.rs `KH_GEN`).
2. A new options page "Controller buttons" in options.rs (the "More settings" page pattern: full-screen page, rows
   drawn in the SwapBuffers hook, D-pad / A / B navigation already routed): row = action name + current button;
   Accept on a row = "press a button" capture (the worker sees the next new button in `pad_read`; B = cancel, Back
   = clear), a button another row has is swapped (the Item keys panel's rule). Saved at once.
3. Menu actions (`[Controller] Accept=A ...`) on the same page, second section.

**Glyphs (drawn by the plugin):**
- Draw them in the overlay (SwapBuffers hook, OpenGL; overlay.rs `Gl` + rating.rs's glBegin / glVertex2f / blend
  set): Xbox = filled circle + letter (A green, B red, X blue, Y yellow), bumpers/triggers = rounded rects "LB" "RT",
  sticks = ring + "L"/"R", D-pad = cross with the pressed arm lit; PlayStation = cross / circle / square / triangle
  shapes drawn as line loops, "L1" "R2". All procedural: no image assets, no downloads.
- **Which style:** XInput can't tell an Xbox pad from a PlayStation pad behind DS4Windows / Steam Input. So it's a
  setting (`GlyphStyle=Auto|Xbox|PlayStation|Keyboard`); Auto = Xbox while the pad is the last device used, keys
  otherwise (switch on the last input: pad_read vs window key messages). Optional later: Auto picks PlayStation when
  a Sony HID device (VID 054C) is present (SetupAPI, I).
- **Where glyphs show:** (1) the rebinding page, (2) prompts the mod draws itself (rating screen "Press A to
  continue", death-wait, toasts, inv_squares badges: swap the number for the button), (3) engine texts via
  hints.rs: while the pad is the last device, rewrite "Drag (B)" as "Drag [Y]" (text only, <= 32 chars),
  (4) optional: a glyph drawn next to the HUD's ACTION panel (its window position comes from the CUI tree like
  inv_squares reads the item rows, I).

## (b) Weapon wheel

**Engine item selection path (V, items.rs):** the item menu is HitmanDlc ZWindows list "InventoryList" (vtable
0x0feb41c8); rows = ZBUTTON children (vtable 0x0feb8be8; name at +0x34 = item object name; +0x3c & 0x100000 =
shown; position +8/+0xc relative to the parent, half size +0x20/+0x24, layout space ZSysInterface +0x19/+0x1d).
SelectNext/SelectPrev (PageDown/PageUp) move the bar (bar y = list +0xd4); the fire button takes the highlighted
row. The selection object (vtable 0x0feb3a3c) holds the selected row at +0x50; c47menu's stub on its slot +0x1c
(0x0fd15b00, per frame while shown) records `this`, and the quick keys' fast path sets the selection directly
(QI_REQ) and then clicks. Also: CUI (vtable 0x0feb1fb4, update slot 0x0fcf26f0) gives a frame counter and the
context menu state; MultipleSelection (Ctrl / Tab) = dual wield.

**So a radial menu needs no new engine code:** open = the item menu's own PageDown; the rows (owned items) come
from `qi_rows`; choosing = the fast path (selection +0x50 = the row) + click; cancel = InvCancel row / Esc.

**Drawing:** two options.
1. Plugin-drawn ring (recommended first): in the SwapBuffers hook, a ring of N segments (GL triangle fans with
   alpha), the item names from the row names (or the locale name: the row's own text) via `ov_draw_pos`, the
   highlighted segment from the right-stick angle (atan2, dead zone, sticky last pick), the quick-key category
   colours. The stock vertical list is left open underneath (or moved off-screen by writing the list's +8/+0xc,
   I). Item pictures: the stock picture is drawn by the engine for the selected row only (the "monitor"), so a ring
   of icons would need the HUD icon textures uploaded by the plugin from the level's Pack.PAL/DXT (rPointerPicture
   ids on the item groups): a later polish step.
2. Engine-drawn ring (I, worth a probe): write each row ZBUTTON's +8/+0xc to positions on a circle while the
   wheel is open, so the engine draws its own row texts/pictures radially; restore on close.

**Input:** hold LB (or a configurable button) = wheel open, right stick = choose, release = take; RB keeps "next
item". Keyboard/mouse: hold Q (or the middle button) + mouse direction, release takes. Time: optional slow-mo
while open (time scale ZSysInterface +0x398d, the SlowMotion handler's field; keys.rs bullet time uses the
engine's own Scroll Lock action, which toggles 1.0 / 0.1).

## Staged plan with effort

| stage | what | effort |
|---|---|---|
| 1 | Data-driven gameplay map (`[ControllerMap]`, defaults = today), test: a remapped button fires the new action (fake pad) | 0.5 day |
| 2 | Controller buttons options page (capture, swap, clear, saved at once) + menu actions section; test via fake pad on the page | 1-2 days |
| 3 | Glyph renderer (Xbox + PlayStation procedural, setting `GlyphStyle`, last-device switch); use on the page, rating/death prompts, toasts, inv_squares badges | 1-2 days |
| 4 | hints.rs: button names in engine texts while the pad is in use | 0.5 day |
| 5 | Weapon wheel v1: hold LB, plugin-drawn ring with names, right-stick pick, fast-path take; mouse variant; optional slow-mo; tests with the fake pad (ring open, pick 3rd item, held item changes) | 2-3 days |
| 6 | Wheel polish: item icons uploaded from the level's textures, or the engine-drawn ring probe | 1-3 days |

Risks / notes: everything draws in the OpenGL SwapBuffers hook (the D3D renderer gets no overlay, as today);
the wheel must stay out of the way of WheelItems / quick keys / the context menu (their state machines in items.rs
and ctx_hold.rs: one owner at a time); PlayStation pads only work through XInput wrappers (Steam Input /
DS4Windows); native DualSense HID support would be a separate project.

## Implemented (branch `controller`, 2026-12-02) - built and compile-checked, NOT run in the game yet

- **Stage 1, `[ControllerMap]`** (pad_game.rs): 15 named controls `Fire Sneak Action Reload Holster Drop PrevItem
  NextItem Quick1 Quick2 Quick5 Map View Menu Laptop`, value = button names (`A B X Y LB RB LT RT Back Start LS RS
  DpadUp DpadDown DpadLeft DpadRight`, comma-separated, `None` = unbound). Missing line = the default = the old table
  (Fire RT, Sneak LT, Action A, Reload X, Holster Y, Drop B, Prev/Next LB/RB, Quick1/2/5 D-pad left/up/right, Map
  D-pad down, View RS, Menu Start, Laptop Back). Button word = XInput bits + LT 0x1_0000 + RT 0x2_0000 (a trigger
  past half-way, as before). Read at start even with Gameplay=0. Test exports `c47menu_padmap(i)` (i >= 15 = map
  generation).
- **Stage 2, "Controller buttons" page** (options.rs page 3, opened from a new row at the bottom of the CONTROLLER
  column of Mod & controller): 8 + 7 rows; A / click arms the capture (`PADG_CAP`: the worker waits until all buttons
  are up, then takes the next one; no menu actions meanwhile, so A / B / Start are bindable); a button another
  control has is swapped; the same lone button again clears; keyboard Esc keeps, Backspace / Delete clears; 6 s
  with no button keeps. Saved at once to [ControllerMap], live. B / Esc closes the page back to Mod & controller.
  Test export `c47menu_padcap()`.
- **Stage 3 (part), button pictures**: new Mod & controller row "Button pictures" = `[Controller] GlyphStyle` 0 Xbox
  / 1 PlayStation / 2 Names (live). Procedural GL glyphs (discs with letters / PS symbols, shoulder / trigger / menu
  plates, D-pad cross) replace the text for single-button rows on the Controller buttons page. Not yet used
  elsewhere (rating prompt, toasts, hints.rs texts: next).

- **Stage 3/4, last device + prompts** (21b27c5): `LAST_PAD` = pad after any pad input (pad_tick), keyboard / mouse
  after a key / button / wheel in the window hook (window.rs `dev_msg`, one line) unless within 600 ms of pad input
  (the pad posts keys and clicks itself). While the pad is last: hints.rs writes "Drag (LS)" / "Take clothes (...)"
  with the pad button's name in the chosen style (Xbox "LS", PlayStation "L3"; no pad button = the keyboard key),
  the death and rating screens say "Press A to continue" (the Action button: those screens take E). New bindable
  controls Drag (default LS, unused before) and TakeClothes (default none): the pad sends their keyboard key untagged.
  Not changed: respawn "Press Space", restart toasts, the saves death line (no pad button for those yet).
- **Stage 5, weapon wheel v1** (wheel.rs, feature `weapon_wheel` = `[Controller] WeaponWheel`, default off): hold
  Wheel (default LB while on; PrevItem then defaults to none) = the game's item menu opens (PageDown), its rows
  (InvCancel left out, InvNothing = "Holster") drawn as a ring in the SwapBuffers hook, right stick past ~55% points
  (47 doesn't turn meanwhile), let go = items.rs's selection stub jumps to the row (QI_REQ) + the game's click takes
  it; stick centred = keep the held item. Labels = item names minus Gun / Rifle / Sub / CloseCombat. Export
  `c47menu_wheel`. Not yet: item icons, slow-mo while open, mouse / keyboard variant.

- **Leftovers** (this commit): new bindable control Restart (default none; the pad sends QuickRestartKey, so the
  stock press-twice rule applies) and the restart toast names its pad button while the pad is last ("Press RB again
  to restart the mission"). Wheel: each label starts with the item's quick-key number ("2 HardBaller") and the
  segment is tinted by category (items.rs qi_rank); slow motion while the ring is up: `[Controller] WheelSlowMo`
  (percent of normal speed, default 25, 0 = off), only when the time scale was 1.0, put back on close.
  NOT done (files locked by other sessions in comms/LOCKS.md): respawn.rs "Press Space to continue" (Claude ui) and
  the saves.rs death line "Enter: respawn at ..." (Claude saves). Both can call `press_text_for(which, C_ACTION,
  kbd, head, tail)` (pad_game.rs; buffers 0-3 are taken: use a new index after widening PRESS_BUF) - the death screen
  takes E (Action) as Accept, so "A: respawn" would be true there.

## The default controller mapping (owner's decisions, 2026-12-02) - for the owner to review

Everything below is a default in `[ControllerMap]` (c47menu.ini) and can be changed per button on Options > Mouse &
Keyboard > More settings > Controller buttons (Xbox / PlayStation pictures: "Button pictures"). Sticks are fixed.

| Xbox (PlayStation) | Action in a mission | Notes |
|---|---|---|
| Left stick | walk | walk only (`RunAt=0`; a value > 0 brings back "push fully = run") |
| Right stick | look / turn | while the weapon wheel is open: points at an item |
| RT (R2) | fire / use the item in hand | melee: equip the wire / knife / syringe and press RT, as before |
| LT (L2) half press | sneak walk | `LTSneakAt` (0-255, default 60) |
| LT (L2) full press | crouch (the mod's CrouchKey, held) | `LTCrouchAt` (default 230); sneak lets go |
| RB (R1) | run (hold) | no longer "next item" |
| LB (L1) tap | holster | shorter than `HoldMs` (default 250 ms) |
| LB (L1) hold | weapon wheel (needs `WeaponWheel=1`, feature `weapon_wheel`) | release takes the pointed item; without the wheel feature LB is a plain holster button |
| A (Cross) | action (the HUD's default action) | |
| B (Circle) | drop the item in hand | |
| X (Square) | reload | |
| Y (Triangle) | - (unbound) | |
| D-pad left / right | lean left / right (`Lean_Left` / `Lean_Right`: lean.rs from re-weapons dc1ab76, held) | feature `lean`; with it off the D-pad sends the Hitman.cfg LeanOutLeft / LeanOutRight keys directly |
| D-pad up / down | one step up / down in the open context menu, else the item list | a mouse-wheel notch; with the pad last, small arrows above / below the item list, or an up-over-down pair just left of the open context menu's anchor (CrossHairSelection +0x70 / +0x74) |
| LS click (L3) | drag body | |
| RS click (R3) | camera view | |
| Start (Options) | Esc (pause menu) | |
| View / Back (Share) | laptop | |
| (unbound, bindable) | previous / next item, quick keys 1 / 2 / 5, map, take clothes, restart mission | |

Menus and the laptop keep the menu mapping (`[Controller]` Up/Down/Left/Right = D-pad + left stick, A accept, B back,
Start = menu, LB / RB = page). The in-mission laptop now reopens on the page it was closed on (`[Menu]
LaptopRemember=1`, lappage.rs: sStateOverride, the engine's own "open on this page" value).

### Tests to run (game slots needed; all RUN_ALONE)
- New (each `--stock` uses the main checkout's c47menu.asi and must FAIL):
  `python tools/tests/run_all.py controller_map controller_rebind controller_hints weapon_wheel`.
  controller_map now also checks the owner's defaults (Run RB, Crouch LT full, lean D-pad) and LT half / full.
- Regression for the touched files: `controller_game pad_game controller_menus options_pad options_pages
  rebind_hints quick_items wheel_items death_wait rating_screen laptop_keys lean` (pad_game.rs map + taps + LT analog +
  shared LB, input.rs pad_tick, options.rs pages (32-row arrays, page 3 at 16-unit rows), menu.rs nav rows, hints.rs,
  window.rs hook line, overlay.rs draw lines, death.rs / rating.rs prompts, lappage.rs). controller_game binds
  Quick2 = D-pad up in its own ini (no quick keys in the default map).
- Not covered by a test yet (write when slots are free): LB tap = holster vs hold = wheel timing; D-pad up / down
  stepping the context menu and the arrows; the laptop reopening on its last page (open laptop, go to the map page,
  close, reopen: c47menu_laptop_page export + the shown state); lean keys reaching the game.
- Build check: `python tools/build_mod.py` writes `WeaponWheel=0` and `RunAt=0` into c47menu.ini.
- Look at `tools/test-results/controller_rebind_page.png` (PlayStation pictures) and `weapon_wheel.png` (the ring).
- Context-menu arrows (wheel.rs `ctx_anchor`, compile-checked only): with the pad last, open a context menu (hold A on a
  door / body) and screenshot: an up-over-down arrow pair should sit just left of the menu's top-left corner. If it is
  off, the anchor is not the box's corner: c47menu_ctx gives the CUI; read CrossHairSelection +0x70 / +0x74 there.
