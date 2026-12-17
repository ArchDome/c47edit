# Playtest 032 crash: C4_1 "Find the Uwa Tribe" laptop push (2026-12-17) - FIXED

## Cause
- crash_115839: System.dll+0x12baa (FUN_0ffb2b50 = SysMem AddRef: `inc [esi-0xc]`, esi = 0), called from EngineData
  FUN_0ff6be00 (+0xc1e1: builds a scene's objects; per mesh face: handle = FUN_0ff635d0(id) (handle table lookup,
  0 on a generation mismatch) then AddRef). HitmanDlc+0x1ed3f3 on the stack is only an SEH unwind funclet (stale).
- Crash hook (stack -> strings): the object being built was the mesh KnifeOyabun under
  LapTopMain.zip/Items_hires.zip/AllLevels/Items.zip/Items/CloseCombatKnifeOyabun (state StateMissionDetails).
- That group is an armory import (rr_armory_groups -> c47lvl.import_subtree, donor C1_1). copy_mesh mapped each face's
  texture f[2] (1029 -> 122) but not f[4]: faces with flag 0x1000 carry a SECOND texture id there (the blade's shine
  map, always tex+1 in the stock levels). f[4] stayed 1030 while the laptop's table ends at 145 (IXTP), so the engine
  read a handle past its table: garbage -> NULL -> crash. Out-of-bounds memory = intermittent (and "ds free ok" in the
  log was a side effect of the same garbage handle: never seen in runs that did not take that path).
- Affected in the 032 build: C2_1, C2_2, C4_1, C4_2, C4_3, C5_1 laptops (all that lacked the Oyabun knife). Playtest
  030's C2_1 F11-restart crash (same address) is the C2_1 laptop reloading. Mission levels and the clean install: clean.

## Repro (headless)
- Private copy of the playtest 032 install (build/pt032 in the worktree), C47_GAME, sound=True (the ASI loader loads
  the install's own scripts\*.asi), 1600x1200, real menu route with the owner's profile/inis:
  `w3,esc,w3,esc,w4,esc,w4,enter,w4,enter,w4,(arrowdown,w0.5)x6,enter,w1,enter` (MenuKeys: the first arrow focuses
  Training; menu_click pixels do not match at 1600x1200 + h1w).
- Playtest C4_1_Laptop.zip: 8 of 9 runs crashed. Stock laptop: 0/2. Hand-made laptop alone: 0/2. Fixed build: 0/4.
- Earlier helpers could not reproduce: direct level loads never push C4_1_Laptop, and sound=False runs differ.

## Fix
- c47lvl.import_subtree copy_mesh: map f[4] (flag 0x1000) like f[2]; c47_transplant the same (no case seen yet).
- c47lvl_check (save gate): f[4] ids must be in the packs too -> c47lvl.save refuses such a level from now on.
- Test: tools/tests/test_laptop_texture_ids.py (static; --stock scans the 032 install = FAIL, 6 laptops).
- Needs a rebuild of the release / playtest (build_mod) to reach the owner.
