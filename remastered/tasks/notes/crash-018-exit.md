# Playtest 018 crash on Exit to main menu - crash-exit lane (branch optcrash, 2026-12-07/08). Newest first.

## STATUS 2026-12-08 morning: NOT FIXED, cause of the owner's crash still unknown. No repro test (none is honest yet).
Short version: the harness "repro" (Secure=1 + F5/F9 + throw + exit, ~50% deaths) is NOT trustworthy. The harness runs
the game WITHOUT Sound.dll (headless default), and that alone makes C1_4 crash when a bullet hits the fish tank; after
a load the whole level hunts 47 and shoots around, so those runs were contaminated. Gun storage is NOT shown to be the
cause: a run that never sent the guard the offer (SecTell=0) died the same way.
- Harness artifact (vanilla engine, proven): C1_4's fish-tank glass (Aqua_Glass_Back / _Front, routine
  ZGEOM_MessageGeomsDuplicate: on ProjectileHit it clones its rtDuplicateGeoms list = the no-water glass, plants,
  WaterBlob AND two ZSNDOBJ sounds) - handler 0x0fe30a20 ("MessageGeomsDuplicate", msg 0x80 case) calls the clone
  (geom vfunc 0x310) and uses the result unchecked (0x0fe30ae6 mov edx,[esi], esi = 0). Without Sound.dll the clone
  returns 0 -> AV at HitmanDlc+0x170ae6. Results (tools/scratch/exit_menu_probe.py aqua ...):
  | install / route                                   | sound | tank broke | game |
  | test install (mod), direct start, no load         | no    | (crashed)  | AV +0x170ae6, 2 of 2 |
  | CLEAN GOG copy, no plugins (cfg keys only)        | no    | (crashed)  | AV +0x170ae6, 1 of 1 |
  | clean GOG copy, no plugins                        | yes   | yes (24->22 Aqua objects) | alive |
  | test install (mod), direct start                  | yes   | yes (24->23) | alive, exit fine |
  So: not a mod bug, not a player bug - a trap for every headless test that shoots in C1_4 (fish tanks; maybe other
  duplicate/shatter props with sounds). The SecTell=0 load run that "died mid-loop" died exactly here (+0x170ae6).
- Load runs: after F9 most C1_4 guards go Alert.SlowApproachAiming and hunt 47 (invisible/god re-applied after the
  placement did not stop it; he died ~30 s in, death state 0x1010a, with Secure=0 too). The guard that acked the gun
  offer was switched out of RRSecureGun by that alert (Guard.Guard / StandDown, never walked: picks 0).
  Exit deaths there (System.dll ZMalloc int3 line 0xd0 = freeing a block whose neighbour header is bad; victims
  BottleFragment_37 / CrossHair) came from a heap that may already have been damaged by the no-sound failures.
- Rays / item_pos / offer message ruled out as the corrupter: SecLos=0 still died 2 of 3; item vfunc 0x190 writes 9 + 3
  floats (our buffers 16 + 4); SecTell=0 still died (mid-loop, artifact above). No-load full secure x5 (incl. exit 3 s
  after the ack) all alive. Scene tree consistent before every exit (scene_tree_check: 0 problems).
- The owner's run (real game, sound on) had: a save loaded at 20:19:58 (18 characters restored dead at gt 1.6), gun
  storage completing normally, 41 kills, aquarium glass hits ~70 s (no crash then), crash only at the exit 12 min later.
  Nothing above explains it.
- Options for whoever continues (owner decides):
  (a) Get the load route working WITH sound in the harness (F9 never finished with sound = True, lockstep or free;
      test_loadscreen_f5f9.py's DSOAL copy + scripts\c47menu.asi.off is the closest working set-up) and redo
      Secure 1 / 0 + load + exit there. Only that can say whether storage matters.
  (b) Add a harness guard: headless tests that shoot in C1_4 must run with sound (or never hit the tanks).
  (c) Ask the owner for a repro with the F12 snapshot right before Exit (and whether it happens without a load).
  (d) Keep Secure=0 in main (as now) until (a) says otherwise.
- Tools: tools/scratch/exit_menu_probe.py (modes plain / secure / secure0 / aqua / bottle; flags own, load, direct,
  sound, free, stock, ...; see its docstring), tools/scratch/scene_tree_check.py.

## STATUS 2026-12-08 (superseded above): NOT FIXED, cause not proven.
- Main is safe from this crash as far as the evidence goes: it needs gun storage ([Throw] Secure=1), which main ships
  OFF (312c027). Every Secure=0 run exited fine.
- Harness results (tools/scratch/exit_menu_probe.py, owner's 018 c47menu.ini, test install with knives / throw_any /
  disarm = yes; real menu route C1_4 -> Esc -> Exit to main menu -> Yes):
  | case                                                        | runs | game died at "Yes" |
  | plain (Secure=0), no load                                   | 2    | 0 |
  | Secure=1, one full secure (offer/ack/pick/put), no load     | 3    | 0 |
  | Secure=1 + "47 takes it" (his pickup did not reach it)      | 1    | 0 |
  | Secure=0, F5 + F9 (240 s in the reloaded copy), gun thrown  | 1    | 0 |
  | Secure=1, F5 + F9 (240 s), gun thrown, guard acks, NO pick  | 5    | 4 |
  | Secure=1 / 0, F5 + F9 (placed wait ~20 s), same             | 1+1  | 0 / 0 |
  The 4 deaths left NO fatal exception in the debugger (only first-chance AVs at one non-HitmanDlc address = the
  plugins' IsBadReadPtr probes, plus one 0x80000001 guard-page hit there): the process just ended. That is NOT the 018
  signature (AV at HitmanDlc+0x9f710), so it may be a second problem. CONFOUND: in all load runs 47 was dead at the exit
  (death hold "Enter = respawn / Backspace = give up"; the invisible cheat does not survive the reload, a guard was
  killed by the throw). So "exit while 47 is in the death hold" is also a suspect for the silent deaths.
- Suspects still open, in order:
  1. secure_gun.rs moving a gun with an ACTIVE rigid body: rm_rigid (item vfunc 0x284 -> 0x288 -> when no component is
     left 0x280 = 0x0fd64670 frees [+0x50]+0xc, the physics object) on a thrown gun that may still be in contact /
     registered with static geometry. 47's own pickup does the same call, but on items the engine has settled.
  2. guard left in RRSecureGun's WalkToAbsLocationWait at the exit (record dropped after SecWalkS, guard never told).
  3. the save replay (the owner had loaded a save at 20:19:46 before the crashing copy).
- Next steps: (a) make the load route keep 47 alive (re-apply invisible / god right after the hero is placed, before
  the throw) and repeat Secure=1 vs 0 x3 each; (b) add a test export that reports, for every ZSTDOBJ, [+0x50]+0xc
  before the exit, to catch a freed physics block early; (c) if (a) points at secure_gun: re-create the rigid body on
  put_down the engine's way (item vfunc 0x248("ZGEOM_QRigidBody", 1) + events 1 / 2 / Activate, as disarm.rs
  drop_gun does), and only take a gun whose rigid body is asleep.

## What the crash is (static RE, HitmanDlc at 0x0fcc0000)
- Geom layout: +0x44 parent, +0x48 / +0x4c previous / next sibling, +0x50 the geom's own 0x20-byte extension block
  (alloc 0x0fd5f880; +4 component list, +0xc physics object with flags +0x6c / +0x70; freed only by the geom's own
  dtor 0x0fd5f8d0, which zeroes +0x50). A group keeps its children at +0x70 first / +0x74 last.
- Add child = group vfunc 0x43c 0x0fd6c230 (ret 0xc: item, 0, 0; first old parent->0x440(item)); remove child =
  vfunc 0x440 0x0fd6c4a0. Both symmetric, also for items (class 0x0fec78fc shares them).
- Group dtor 0x0fd6b090 deletes children with `while (c = this[0x1c]) c->vfunc 0x368(1)`: it relies on each child's
  dtor unlinking itself from `child+0x44`. A child whose list and +0x44 disagree is deleted twice.
- The crash stack (scanned return addresses): ZSTDOBJ deleting dtor 0x0fd83740 (the ONLY vtable whose 0x368 slot is
  that is 0x0fec46c8, class ZSTDOBJ, 0x90 bytes, factory 0x0fd82ff0) <- plain ZGROUP loop (0x0fd6b10d / 0x0fd6b058) x2
  <- group subclass 0x0fd45c70 <- 0x0fd7b040 group. So the object deleted twice is a plain level ZSTDOBJ (a mesh/prop)
  directly under a plain level group - NOT the gun (an item's dtor 0x0fdac270 would be on the stack).
  [this+0x50]+0xc = 14.0 = its +0x50 block is reused memory: the object was already freed (or two geoms shared one block).
- Plugins: nothing in plugins/ creates, deletes or clones geoms; secure_gun/disarm only re-parent ITEMS via 0x43c.

## The owner's run (session_2026-12-07.jsonl)
- 20:19:36 F6 save menu -> a save LOADED (load_diff_202010.txt: 47 got 5 extra items). The crashing C1_4 copy is the
  reloaded one (saves.rs replay: items re-dropped / picked up via hero messages, world items, doors, scene values,
  script members). Gun storage DID run in it: RRSEC 22.1, RRSECPICK 28.7, RRSECPUT 77.8 (gun 536327). Disarm on
  (RR_DisarmOn 100), many kills, aquarium glass hits (~70 s).
- Scene-value restore filters pointers (engine_ref: *RefTab, l*Ref*, live refs); 16_9_Queue is a constant global.

## Harness experiments (tmp/exp_exit.py, not committed; real menu route, owner's 018 c47menu.ini, test install built
## with knives/throw_any/disarm = yes)
- Exit route: Esc -> "Exit to main menu" at (200, 333) -> "Are you sure?" Yes at (298, 257) -> main menu.
- Secure=0, no load: alive. Secure=1, one full secure (offer/ack/pick/put): alive. => gun storage alone does not crash.
- Next: F5 + F9 (quickload) before the exit, Secure 0 / 1.

## Earlier (crashes lane)
# Playtest 018 crash (C1_4, HitmanDlc +0x9f710) - findings (crashes lane, 2026-12-07). Not fixed yet.

What happened (session_2026-12-07.jsonl lines 3765-3782):
- A normal close of the Esc menu logs ONE "Execute Pop Scene" (e.g. line 1009). The crash logs TWO back to back:
  pop at options time (gt 3.2) then pop at mission time (gt 742.9) + "ds free ok" = the MISSION scene being torn
  down = "Exit to main menu" from the pause menu (same double pop at lines 4049-4050). So the crash is mission
  teardown, not opening the options screen.
- Fault: FUN_0fd5f6d0 (geom base-class destructor, vtable 0x0febecb4; reached from FUN_0fd83780, vtable 0x0fec46c8,
  a common base dtor used by many classes) at `test byte [eax+0x6c],4` with eax = [[this+0x50]+0xc] = 0x41600000
  (float 14.0): this+0x50 points at freed / reused memory. The stack +0xab10d/+0x1ec0d8/+0xab058 repeats = the
  recursive child-tree delete of the scene.
- So one scene object holds a stale link at +0x50 when the scene is deleted.

Top suspect: the new 018 gun storage (secure_gun / rr_secure: guards carry a loose gun to C1_4 Storage07; C1_4
only; "a carried gun that 47 takes ends the carry"). A carried / re-parented gun whose link at +0x50 points at a
deleted carrier (or vice versa) would crash exactly here at teardown. Main already turned it off after 018
(312c027 Secure=0). Throwing (throw_any, graphics_new preset) is the second suspect (thrown items re-parented).
Not suspects on evidence: pause_diff.rs (its button/label come from the engine's own factory and live in the
OptionsScreen scene, which popped fine first).

Repro notes: in the harness, Esc does NOT open the pause menu in a directly loaded C1_4 (Game("C1_HongKong/C1_4.zip")),
and with the quick-item menu open (key 2) Esc does nothing. A repro needs the real menu route
(g.menu_start_level, C1_4 row) -> let a guard carry / store a gun (or throw an item) -> Esc -> click "Exit to main
menu" (y ~320 on the 640x480 hub) -> game must live. Run it with Secure=1 vs 0 to confirm the suspect.
Scratch scripts (this session's scratchpad): opt_exp.py, opt_exp2.py, exit_exp.py.
Worktree J:\GameDev\C47-wt\optcrash (branch optcrash) has no commits; delete it if unused.
