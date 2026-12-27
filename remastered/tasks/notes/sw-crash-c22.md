# sw-crash-c22 (Q27): C2_2 crash after a Doberman kills 47 (playtest 041, crash_121419)

## Record (041 Feedback, session log)
- gt 399.2 Doberman2 lunges (RRSAY dog line), 399.5..401.8 47 bitten / shot from 38 to 0, "Hitman died" 401.9.
- 402.5..409.9 "Unable to find Room ID for start endpoint", then "Unresolvable path for Doberman2" every 0.1 s.
- ini: WaitAfterDeath=1, DeathCamSecs=4 -> the failed end was held, then released at 409.9:
  "Terminatelevel", "Execute Pop Scene", "ds free ok", then the fault. So the crash is in the SCENE TEARDOWN after
  the death, not in the bite.
- Fault HitmanDlc+0x9f710 = 0xfd5f710 in the ZGEOM base destructor 0xfd5f6d0: `test byte [eax+0x6c],4` with
  eax = [[esi+0x50]+0xc] = 0x42380000 (the float 46.0). esi = the geom being destroyed.
- Stack: 0xfd6b090 (ZGROUP dtor: loops `child->vfunc+0x368(1)` on its first child) recursing through nested groups
  (+0xab10d / +0xab058 return addresses; +0x1ec0d8 / +0x1ec8c8 are its SEH unwind handlers left on the stack, not
  calls) -> 0xfd83740 / 0xfd83780 = ZSTDOBJ deleting dtor / dtor (class name string at 0xfd82fe0, 0x90 bytes,
  vtable 0xfec46c8) -> base ZGEOM dtor 0xfd5f6d0. The "deep recursion" is just the scene tree being torn down.
- geom+0x50 = a 0x20-byte extension block (lazy alloc 0xfd5f880, freed by 0xfd5f8d0); ext+0xc = a 0x7c-byte
  controller (vtable 0xfebeca0, +0x6c flags, +0x74 child, +0x78 back-pointer to the geom; made by 0xfd5f140 /
  0xfd5f3d0 / 0xfd63570, freed by 0xfd64670). A float in that slot = the ext block (or the geom) was freed and the
  memory reused, or something wrote over it. geom name = [geom+0x34] (char*).

## Work log
- Same fault as playtest 018 crash_203236 (C1_4, Exit to main menu, [ext+0xc] = 14.0): tasks/notes/crash-018-exit.md.
  Both crashing level copies had been through a save load (018: F6 load; 041: F9 at gt 17, a near-restart), both had
  item-menu quick keys a few seconds before the end, disarm on. Nothing of that reproduced it headless (below).
- "ds free ok" (Sound.dll SoundConDS.cpp:206, the streaming container's dtor 0xff35f20 / vfunc 0xf4 0xff36020) sits
  right before EVERY crash event in the archived session logs (007, 018, 030, 032, 034, 041) and never at a clean level
  end: it is the shutdown after the fault, not a cause.
- The ext block is freed only by the geom's own dtor (0xfd5f8d0 / 0xfd64670 have no other callers), and the controller
  class 0xfebeca0 has exactly three makers (0xfd5f140, 0xfd5f3d0, 0xfd63570), each setting +0x78 = the geom. So a
  controller that is not that class or does not point back = a link that is not this geom's (double delete or a block
  shared by two geoms). Root cause NOT found.

## Repro attempts (all survived the teardown; tools/tests/probe_c2_2_dog_death.py, all four plugins, owner's inis)
| run | what | result |
| probe1 PC | dog spot, health 28, Doberman2 bites to death, Enter -> Terminatelevel | alive, laptop pushed |
| probe5 PC | 8 pistol shots (casings, CasingLifeMul 4), 1 s, then the dog death + end | alive |
| probe4 laptop | giveall + the owner's keys 9, 4, 3, click, then the dog death + end | alive |
Headless runs have no Sound.dll (018 lane: a different C1_4 crash without it), so a sound-dependent cause can't show here.

## Fix (defensive, c47menu geom_guard.rs, [Menu] GeomGuard=1)
- Hook at the ZGEOM base dtor 0x0fd5f6d9 (`mov eax,[SYS_IAT]`, 5 bytes, after the vtable store, before anything reads
  +0x50): gg_check(geom) clears +0x50 when the block is unreadable or its controller is set and is not a readable
  0xfebeca0 controller with +0x78 == geom. Stock path otherwise; a leak of 0x20 bytes at a level end when it fires.
  First 4 drops go to the session log ("guard" event, geom name) so the next playtest names the culprit.
- Scene check tools/tests/geom_ext_check.py: walks the live tree (root [[sysi+0x59]+0x10a], list head +0x74, next
  +0x4c, +0x70 = tail) and reports links that break that rule (a live C2_2 has 0 - no false positive for the guard).

## Test + A/B (tools/tests/test_c2_2_dog_death.py)
- Plants the record's state (a 0x20 block with [+0xc] = 0x42380000 on a static ZSTDOBJ, 'RespawnPos_01') after the dog
  death, then Accepts the held end. Guard on: Terminatelevel, game alive, C2_2_Laptop pushed, guard drops 0 -> 1. PASS on
  the laptop and on the PC (mutate baseline).
- Guard off (C47_MUTATE GeomGuard=0): CRASHLOG "c0000005 at hitmandlc.dlc+0x9f710, stack refs +0xc38c1 +0x1ec8c8 +0xc3748
  +0xab10d +0x1ec0d8 +0xab058" = the owner's crash and stack. `python tests/mutate.py c2_2_dog_death`: baseline PASS,
  red (verdict) -> "proven".
- The test had to wait for the dying game to exit before close() (the catcher reports only after exit) and treat a read
  error mid-teardown as "game lost", else mutate saw a Python crash instead of the test's FAIL.

## Unproven
- What leaves the stale link in the owner's game (018 + 041). The guard prevents the crash and logs the geom's name
  ("guard" event, session log): the next playtest that hits it names the culprit object.
- The test plants the state; it does not reproduce how the game got there.
