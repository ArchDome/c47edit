# pt018-fixes (playtest 018 owner items: waiter chat, quick-key popup, 9 = binoculars, respawn items)

Newest first.

## 2026-12-07
- **Launch timer** (coordinator item): playtest.rs up_secs() = time since the game PROCESS started (GetProcessTimes
  creation vs GetSystemTimeAsFileTime; fallback GetTickCount since pt_init). Ctrl+F12 overlay line "since launch
  HH:MM:SS", "up":"HH:MM:SS" in every session_*.jsonl line, "since_launch" in the F12 snapshot JSON. test_playtest_debug.
- test_checkpoint FAILED in this worktree after the MAX_ITEMS change: F5 was never accepted (no m<level>_99.sav,
  plugin counters 0) - looks like the C1_2 limo-window refusal, not the item cap (saves_items, saves_giveall_uzi,
  saves_many_items all save + load). Re-run it alone on main.
- **Respawn items (knife gone after the respawn; "extra" items in load_diff_202010.txt)**: cause = checkpoint.rs
  `MAX_ITEMS = 24`. A save kept the first 24 named inventory items and silently dropped the rest; picked-up items sit at
  the END of 47's list, so the newest pickups go first. Session log of playtest 018: F6 at 20:19:36, a save written at
  20:19:38 (16 "inventory ammo for an item that's not a weapon" warnings = the save reading each item), death at
  20:19:40 - the knife was in hand at the save, not picked up after it. The owner had killed ~25 guards and picked up
  their guns (3 AK47s etc.), so well over 24 items. The "extra" items after the load are most likely not duplicates:
  guns past the 24th that came back through the world-item restore while the save's (cut) list didn't name them, so
  the load-diff counted them as extra. Fix: MAX_ITEMS = 64 (= what inventory() reads). Ck is written raw, so saves
  and c47_checkpoint.bin from older builds fail their size check (head_ok / ck_file) and don't load (never misread).
  test_saves_many_items: 27 named items, kitchen knife in hand at F5 -> F9: nothing missing / extra. With 24: M16,
  Deagle, kitchen knife missing. Open: the held item comes back in the inventory, not in 47's hand.
- **9 = binoculars**: quick slot 8 (old spare), Quick8Key=57 / Quick8=Binoculars* (plugin defaults + build_mod ini);
  All mod keys page row "Binoculars", rebindable (options.rs E_BINO). test_binoculars_key, test_keys_page.
- **Quick key for an item 47 doesn't have**: no toast, and the menu no longer flashes: window.rs asks items.rs
  qi_owns(slot) (MSG_GETINVENTORYLIST, Items_Group template names, ammo skipped) before starting the key. test_quick_items.
- **waiter_chat**: starter sends InEvent RRWaiterJoin; the other waiter's handler switches to RRWaiterListen (stop,
  face, wait). SDL compiler gotchas found: `"text" # Func()` and a brace-less `if` in a handler both fail to compile
  (the NPC then has no AI; check with tools/re/compile_check.py). NPC facing is not at track-link +0x8c4 (47's is);
  the test uses the script's own IsFacingObject prints. test_waiter_chat.
