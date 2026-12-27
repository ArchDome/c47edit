# a3-vprot-test (2026-12-24): a static test that keeps every plugin patch on vprot.rs

Branch `a3-vprot-test`, from next-merge ab3b5e77. No game run (static only).

## What was done
- `tools/tests/test_vprot_writes.py` (commit e635301f). Static, ~3 s. Scans every .rs under plugins/ except
  plugins/common/vprot.rs and the three EXCLUDED files (throw_any.rs, disarm.rs, takedown.rs: owned by an A/B test,
  not read). Hit kinds, one per source line, comments left out:
  - `vp-lookup` the real VirtualProtect / WriteProcessMemory / Nt*VirtualMemory by name, or a transmute to FnVirtualProtect
  - `vp-helper` safe_vp / vp_fn / race_loop / REAL_VP used outside vprot.rs
  - `wpm` WriteProcessMemory by type (FnWPM ...)
  - `vp-call` a call shaped VirtualProtect(addr, size, prot, &mut old) (any pointer name, prot a real PAGE_* value), or
    a call of a small helper of the same plugin that does one on its own argument (data_trap's `protect`)
  - `vp-write` a raw write (write_volatile / write_unaligned / .write( / ptr::write / copy_nonoverlapping / ptr::copy /
    write_bytes / from_raw_parts_mut / `*x = v`) or a small write-through-argument helper (put32, memcpy) in a function
    that also has a vp-call
  Every hit must be covered by one ALLOW entry (file, kind, code fragment, count, reason) or one KNOWN_OPEN entry
  (file, "fn name", count, what is wrong). A wrong count or an entry matching nothing (stale) fails.
- `--stock` (MUTATE const) scans a copy with a "vprot(site,1,0x40,&mut old); *site = 0xeb; vprot(...)" function added
  to doors.rs: FAIL (3 NOT ALLOWED hits). `--root DIR` scans another checkout. `--hits` lists every hit.

## Results
- `python tools/tests/test_vprot_writes.py`: PASS (75 hits: 38 allowed, 37 in 8 KNOWN_OPEN functions, printed as OPEN).
- `--stock`: FAIL, as it should be.
- Mutants via `--root` (scratch, tools/test-results/vprot_mutants.py, not committed; copies removed after): all 8 red -
  plain vprot+deref write (c47menu), VPROT+put32 (c47gfx), a protect wrapper + write_volatile in another function
  (c47turn), safe_vp called directly + write_unaligned (c47hud), vp_fn()(...) + copy_nonoverlapping, a new
  WriteProcessMemory lookup, a new VirtualProtect lookup alone, an extra game write inside an allowed function
  (cloud_install).
- Stale check: a copy without trace.rs and with npc_collide's write switched to write_slot: FAIL (5 stale ALLOW entries,
  KNOWN_OPEN count 4 instead of 5). So a fix forces the list to be updated.
- `lint_tests.py`: 0 unexplained findings (the new test: ok). `test_features_help.py`: PASS.

## OPEN: real unguarded "protect; plain write" sites (not changed: other sessions' files)
All use safe_vp (so no plugin of ours re-protects), but the write is plain: if the loader, h1w.asi or anyone else takes
the page back between the two steps, the game dies - the startup-death-1224 crash shape. Fix for each: vprot::write_slot
(4-byte slot) or vprot::write_nofault (bytes), then drop the entry from KNOWN_OPEN.
1. c47menu dsmute.rs `patch_vt` - 4 slots of DirectSound's buffer vtable (system dsound, game thread, after start-up).
2. c47menu first_person.rs `fp_set` - HitmanDlc camera distance constants, every view switch.
3. c47menu first_person.rs `h1w_undo` - writes over h1w.asi's own patch in HitmanDlc code: h1w is the main suspect for
   re-protecting pages, so this is the riskiest one.
4. c47menu npc_collide.rs `hook_place` - a HitmanDlc vtable slot (the same kind of write as c47turn's +0x5ee0 death).
5. c47menu saves.rs `gaks_install` - System.dll's GetAsyncKeyState import slot.
6-8. c47menu playtest.rs `hook_iat`, `pt_log_install` (2 one-byte code patches in System.dll), `pt_async_install`
   (playtest builds; startup-death-1224 already listed playtest.rs as "not converted").
`OPEN_FAILS = False` in the test: with 8 open functions in owned files, a failing test would be red every run and could
not tell a new site from the known ones. Setting it True makes every OPEN entry fail. The coordinator decides.

## Allowed on purpose (the reasons are in the test)
Start-up lookups handed to vprot::init (c47gfx / c47menu / c47turn), the vp_fn() each plugin keeps, crate::write users
(saves time_hook, elevator box_switch), data_heal (real VirtualProtect only to lift / restore DataTrap's read-only; the
repair is write_nofault), data_trap (sets pages read-only on purpose, never writes game memory), hints.rs
(WriteProcessMemory as the fault-free writer for heap text), c47gfx cloud / rast / sway (stubs in the plugin's own static
buffers; game sites through patch() = write_code), c47gfx trace.rs (dev aid, env C47GFX_TRACE=1 only; its vtable write
is plain - converting it would be cleaner), c47gfx_vp_race (race_loop on its own private page, the Q28 test).

## Not covered (heuristic)
A protection change and a write in two different functions (other than through a small helper), writes through a
reference obtained elsewhere, a write to code without any protection change in that function (relying on an earlier
safe_vp having left the page writable). The three EXCLUDED files are not scanned at all.

## Needs a game run later
Nothing for the test itself (static). Each OPEN fix needs its feature's own test (e.g. test_dsmute / first person /
npc_collide / saves tests, test_slot_write_race style for start-up writes).
