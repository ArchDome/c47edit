# Controller fixes + pad camera + shop [FILL] (2026-12-16)

Owner: "fill for max ammo button next to the ammo count", "Select toggles camera modes (all zoom levels + first
person), hold Select = unlocked camera, right stick = camera side left / right / centre", "left stick still doesn't
let me move in game", "the pause button with the controller doesn't work".

## 2: Start did not pause - FIXED
- The pause menu POLLS Esc (system.dll GetAsyncKeyState, ZSysInterface +0x48). The pad posted Esc as a key message
  (with PAD_TAG; untagged did not work either), which never shows in a poll. Start is now a held press through
  load_lock.rs `lk_press` (key down posted, reads down to GetAsyncKeyState / GetKeyboardState until the game has
  pumped it, then the up) - the same path restart.rs uses for the laptop keys. test_pad_mission: before = no pointer
  / frame diff ~9 (no menu), after = pause menu up (diff 156).

## 1: left stick does not walk - NOT reproduced headless
- The stick walks (360-900 cm in 1.2 s) every way tried, with main's plugin too: level from the command line
  (test_controller_game), menu -> laptop -> mission (click or the pad's A through the pages), keyboard pause opened
  and closed first, and the playtest 031 scripts folder (c47turn / c47hud / c47gfx / h1w + their inis).
  Ruled out: Hitman.cfg (two key sets, both active), GetKeyboardState (system.dll uses it only for ToAscii),
  stale menu pointer (menu_up_worker cache; tested), the laptop route, PAD_POSTED after the laptop's A.
- Not reachable headless: a real XInput device (the fake pad feeds the same poll path after XInputGetState), real
  focus / foreground. Next step: F12 snapshots now carry `"pad":[source on, PAD_DBG bits, gameplay stage on, worker
  "menu up", gameplay controls held, menu actions posted, left x, left y, buttons]` (input.rs pad_diag). Ask the
  owner for one F12 while holding the stick in a mission: bit 2 (4) of PAD_DBG = a real pad answered; menu up = 1
  would mean the worker thinks a menu is up; held bit 1 = WalkForward sent.

## 3: pad camera (pad_game.rs, camera.rs cam_pad, input.rs pad_message)
- [ControllerMap] View (default View/Select): tap = close -> medium -> far -> first person -> close; held 400 ms
  (CAM_HOLD_MS) = unlocked camera on / off (c47menu_cam[0], F3's state). New control CameraSide (index 25, default
  RS): left shoulder -> right shoulder -> centred (TP_MODE / SH_RIGHT, the F2 / H state). Same state the keys use.
- Posted as WM_PAD with flag 0x400 (PAD_CAM) to the game thread. Laptop is unbound by default now (it was View).
- Bug found on the way: a hold timer set to `now | 1` compared unsigned read 0xffffffff ms when `now` was even, so
  every press counted as a hold at once. Fixed for View and for the shared LB Holster / Wheel timer (SH_DOWN_AT).

## 4: shop [FILL] (ammo_fill.rs, [Menu] AmmoFill=1 default on)
- Equipment page "+" buttons: ZBUTTON command 0x40000000 | row flags; the page's button handler (vt+0x94,
  0x0fd32a80) -> 0x0fd32fd0(step, flags): count (map node +0x24) + step clamped to the ammo max, cost (new - old) x
  node +0x28, refused with the credits flash when short; rows sharing an ammo type (+0x20) all change. [FILL] calls
  that handler for each ticked row's "+" until the count stops growing (full or out of money): normal prices.
- Label: ZCHAROBJ "[FILL]" (BankGothic12, the bright 2x green) at page (498, 104), right of the "Ammo" heading, in
  the first window up from the row list that reaches the heading (the list keeps children inside it). Made from a
  worker-posted WM_AF (0x8c4f) every 200 ms while the laptop is up - at Activate the page is not laid out yet.
  Activate hook (vt+0x84) chains after dual_buy's.

## Tests
- test_pad_mission (new; real route): walk, View taps / hold, R3, Start -> pause. Options --old, --pad-route,
  --pause-first, --with <dir>, --h1w for the bug hunt.
- test_shop_fill (new; `--dual` with DualBuy on).
- test_controller_menus: fails in this branch only because mouse_start.rs (PointerStart, default on here) puts the
  pointer on Start game, so D-pad Right x3 lands on (589, 410), not Options. Main turned PointerStart off (72d10ba)
  and another helper's menu fix makes it pass there (coordinator); test left unchanged. test_pad_game binds
  Laptop=Back itself. test_signatures: Equipment page vt+0x84 / +0x94 lines.
