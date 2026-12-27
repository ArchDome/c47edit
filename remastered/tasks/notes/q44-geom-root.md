# Q44 - what garbles a geom's extension block (+0x50) - sw-crash-c22, branch q44-geom-root (2026-12-22/23)

Background: tasks/notes/sw-crash-c22.md (Q27: the teardown crash HitmanDlc+0x9f710, GeomGuard). The ZGEOM base dtor
reads [[geom+0x50]+0xc]+0x6c; in both owner crashes [ext+0xc] held a float: 041 C2_2 46.0 (0x42380000), 018 C1_4
14.0 (0x41600000). No playtest has run with GeomGuard yet (042 is the first), so no guard log names a geom.

## The value is an item-menu highlight y
- The item menu's highlight bar (the object "Inventory_Select", vtable 0x0feb3ce0, a child of InventoryList) sits at
  y = row y + 4 = 14 + 16 k (tasks/notes/saves.md 2026-12-03: "moves from 14 to 30"; rows 16 layout units apart).
  14.0 = row 1, 46.0 = row 3. Both crash values are bar positions.
- Writers of that y:
  - the engine: selection vfunc 0xa4 = 0x0fd16970 resolves the bar through its ref (FUN_0fe06a10) and moves it with
    vfunc 0x14c. Safe.
  - c47menu items.rs quick keys (phase 6) and wheel.rs (state 5): `((QI_SELBAR + 0xc) as *mut f32).write(by)`.
    QI_SELBAR = the LAST object in the engine's object table (for_objects) whose +0x44 is the InventoryList and whose
    name is "Inventory_Select" (items.rs qi_rows). Checked only with ok(QI_SELBAR, 0x10) = readable. The scan and the
    write run on the WORKER thread (qi_tick / ww_input), not the game thread (for_objects' own comment assumes the game
    thread). After a load, test helpers found several matches, some with a non-finite y (test_quick_items.bar_y needs
    an isfinite filter; saves.md: +0xd4 reads 0 / NaN after a restart).
  - The mod's write is redundant: the stub the jump goes through (items.rs qi_hook) ends with the selection's vfunc
    0xa4 = 0x0fd16970, the engine's own bar mover, so the bar is already on the row when the worker writes.
- Both crashing runs used the quick keys seconds before the end (041: 9, 4, 3 at gt ~397-399, death 401.9; 018: item
  menu keys before Exit) and both level copies came from a load.
- 018's crash stack has group dtor 0x0fd45c70 between the root and the ZSTDOBJ: that slot 0x368 belongs to the UI
  classes VT_INVLIST 0x0feb41c8 / VT_BUTTON 0x0feb8be8 (+ four more), i.e. the garbled geom sat inside a menu tree.

## Ruled out
- Ammo-pool step of a load (checkpoint.rs ammo_pool: MSG_ADDITEMTOINVENTORY with an Ammonition MODEL ref): probe
  tools/tests/probe_q44_ammo_ext.py, C2_2 giveall + F5/F9 (1 pool made) + every Ammonition model added by hand:
  inventory models are fresh clones (none in Items_Group), 0 shared ext blocks, 0 bad controllers in 10.5k geoms.
- Clone path (vfunc 0x310 -> 0x30c parent 0x444 + 0x304 copy-into, 0x318 attributes): makes a fresh geom, never copies
  +0x50. No code copies one object's +0x50 into another (decompile grep). ext is freed only by its own geom's dtor.

## Probe: the menu objects across loads (tools/tests/probe_q44_selbar.py, C2_2, giveall, 2 x F5/F9, keys 3 4 6 3 4)
- InventoryList and Inventory_Select are made again by every load: 0xf7607a4 -> 0x177d8abc -> 0xe43b90c (the old
  copies are freed with the old level, their memory back in the engine heap, which splits blocks: ZMalloc's neighbour
  headers, crash-018-exit.md). Within one level copy the bar object stays put.
- The bar's y after the keys: 62, 126, 46 (key 6 put it at exactly 46.0, the 041 value). Always 14 + 16 k.
- In this run every write found the live bar (one candidate, rescanned each time) and the scene stayed clean: the
  stale case did not happen here. The mod keeps two pointers into that menu: QI_LIST across calls (cache check:
  readable + first dword = the vtable; a freed block can keep it) and QI_SELBAR within an action (readable only).

## Conclusion
- Writer: c47menu's raw float writes into the item menu (items.rs phase 6 / wheel.rs state 5: QI_SELBAR + 0xc, and
  the InventoryList's +0xd4) - the only code that writes a bar y (14 + 16 k) without the engine's ref check. Both crash
  values are bar y's, both crashing copies came from a load (which frees and remakes the menu objects) and both runs
  used the quick keys shortly before the end. When the cached pointer is not the live object, the y lands in reused
  heap memory; in both crashes that was a ZSTDOBJ's extension block, whose controller slot is read only at the end.
- NOT reproduced naturally: no headless run caught the mod holding a dead menu pointer (the probes above, the Q27 dog
  runs). Which exact moment made the pointer stale in the owner's games is open (candidates: the cached QI_LIST
  surviving a load on its vtable bytes; a menu rebuild between the worker's scan and its write - the scan and the
  writes run on the worker thread, unsynchronised with the game thread).

## Fix (branch q44-geom-root)
- items.rs / wheel.rs: the raw QI_SELBAR + 0xc write is gone by default ([Menu] BarViaEngine=1; 0 = the old write, for
  mutate). It was redundant: the jump's stub already ends with selection vfunc 0xa4 = 0x0fd16970, the engine's mover.
- items.rs qi_list: the cached InventoryList is used only while the engine's object table resolves its ref (at -4)
  to it (checkpoint.rs obj_of, generation checked), so a freed list is never written (+0xd4) or scanned under.
- GeomGuard stays as the safety net (and its "guard" log line would name the geom if anything else does this).
- Test tools/tests/test_q44_bar_write.py: C1_4 giveall; a real engine heap block becomes a ZSTDOBJ's extension block
  AND the last "Inventory_Select" in the object table (what a freed-and-reused bar looks like to qi_rows); quick key 3
  jumps the bar. PASS = jumped, menu open, the list's ref resolves (cache holds), [ext+0xc] still 0, scene clean.
  mutate BarViaEngine=0 -> [ext+0xc] = the bar's y.
- Results 12-23: test_q44_bar_write PASS (C1_4, victim 'SafeCombination', quick key 3 jumped: c47menu_quick
  0xc000041b, [ext+0xc] = 0, scene clean, the live InventoryList's ref resolves to it). `python tests/mutate.py
  q44_bar_write` (C47_TEST_TIMEOUT=2400: slot waits): baseline PASS, BarViaEngine=0 red by its own verdict (controller
  slot written, scene check: bad controller) -> proven. lint_plugins clean.
