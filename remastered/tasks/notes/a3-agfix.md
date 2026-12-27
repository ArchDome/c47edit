# a3-agfix: Antigravity's plugin findings of 2026-12-25 (07:15-10:15), checked and fixed (account 3)

Branch a3-agfix off main 8b68703e, one commit per item. The lead's list and order (5 items); every claim was checked
in the code first (C47-wt/antigravity/comms/MAILBOX.md from line 801). Not here (the lead's): rr_patdown.py,
rr_hunt_ai.py, throw_any.rs, disarm.rs, checkpoint.rs, hunt.rs; also suspicion.rs / spotting.rs. NOT RUN IN THE GAME
YET (044 full run first); built and linted only.

## Claims that are WRONG (or only partly right): keep them closed
- Item 2, keys.rs Ctrl: "blocks native rebinds to Ctrl". The stock capture (HitmanDlc 0x0fd28d50) skips scan codes 1
  (Esc), 0x1d (LEFT Ctrl) and 0x165 itself, so Left Ctrl could never be bound there. Only RIGHT Ctrl (0x11d) was lost;
  the mod's own rows (options.rs op_msg) run before keys_msg and always got Ctrl. Fixed for Right Ctrl only.
- Item 3, "0.25x slow motion stuck on pad disconnect": the first pad-less tick still runs padg_tick with nothing held
  (input.rs pad_tick), so the wheel was let go (and took the pointed item). The console and menu cases were right.
  The early return in padg_release is not the cause either: padg_release never touched the wheel at all.
- Item 3, phantom Holster on resume: only when the menu came up during a short shared-LB press (< HoldMs).
- Item 5, companion.py "Feedback/ missing crashes / skips watch_processes": the watcher loop checks
  feedback.is_dir() and simply waits; only save_now() (writes into Feedback/) failed, and the None times were real.
- Item 5, cursor_aim ShowCursor on the worker: plausible (Win32 keeps the show count per thread input state, the
  plugin never attaches input), not proven in the game - test_cinematic_cursor checks the aim, not the cursor.
- Item 5, rating screen overlaps: rows collide on paper; per the lead, a screenshot first and no change if the
  texts do not meet on screen. Not done yet (needs a game).

## What changed (one commit per item; item 5 in nine smaller ones)
1. items.rs qi_tick phase 6: no bar write / click when the item menu closed after the stub took the jump.
2. Keys before the rebind screens: window.rs keys_screen_up() (Options pages, save screen, new-game screen); ch_msg,
   po_key, grade_key (+ its repeats / key-ups) leave keys alone there. lappage.rs map_redirect rewrites repeats /
   key-up only of a press whose key-down it redirected (MR_HELD). keys.rs: Ctrl passes on Mouse & Keyboard.
3. wheel.rs ww_cancel (no take; PageDown up, QI_REQ cleared, click up, time scale back), called with SH_DOWN_AT /
   SH_WHEEL reset at the top of padg_release - which padg_tick's console exit and pad_tick's menu / no-pad paths
   all call (the three places).
4. World spots (sedative::world_spot, vfunc 0x190) for secure_gun root, coin, knives pos_of, radio root and the one
   playtest.rs line; c47turn nearest_body: its own world_xz (same vfunc) and a 1-byte dead flag read.
5. dual_buy (reset after the hand-over), perf.csv (128-byte line, 3 decimals), cursor_aim (pointer checks; cursor
   shown / hidden from ov_swap on the game thread), the HUD size row (read on every build), companion.py (file_when,
   mkdir before the notes save), exitkind (midnight), make_playtest (c47gfx.ini kept as .yours; the first playtest
   after this may keep one spurious c47gfx.ini.yours, as there is no previous build copy yet), rr_trespass strikes
   (RR_LeftAt 0 = always the next strike; cleared on each approach), dialog actors set after the speech wait
   (rr_door_guard, rr_trespass x2), RR_SubOwner + owned RemoveText (rr_guard_chat, rr_waiter_chat,
   rr_clone_orders, rr_cut_chats).

## To run when games are allowed
- Builds: C1_4, C4_1, C5_2, C3_1, C5_1 scripts compile (tools/re/compile_check.py, "MISSING" = 0).
- test_trespass (+ a run past t = 120 s), test_door_guard*, the guard / waiter chat tests, test_weapon_wheel,
  test_wheel_items, test_quick_items*, test_keys_page / test_menu_keys, test_cheats*, test_map_key* / laptop inventory
  key tests, test_dual_buy / shop tests, test_perf*, test_cinematic_cursor, the HUD size row test, coin / knives /
  radio / secure_gun tests, and one test with a C1_4 CenterRoom guard (the lead: the best proof for item 4).
- The rating screen screenshot (item 5).
