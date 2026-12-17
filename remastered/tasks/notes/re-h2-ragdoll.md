# Hitman 2 ragdoll bodies: how they are saved and restored (code + in game), and the port to C47

2026-12-04, lane `h2-ragdoll`. **Done with ReVa** (Ghidra 12.2 MCP, project `J:\Tools\reva\work\C47`): the unpacked H2
image `other ioi games/_dumps/h2/hitman2.exe` (base 0x400000) and C47's `HitmanDlc.dlc` (GOG FRESH, base 0x0fcc0000)
imported and auto-analysed; decompiles written to the session scratch only. In-game checks on the copy
`J:\GameDev\H2-test` (Steam install untouched) on the hidden desktop `H2Tests`, driven by `tools/re/h2_repl.py` +
`tools/re/h2lib.py` (memory reads/writes and remote calls only, no input). Screenshots and state dumps:
`tasks/notes/re-h2-ragdoll-shots/` (git-ignored, game imagery stays local). Marks: **V** read in code, **G** seen in the
running game, **I** inferred, **?** open.

## 0. Short answer

1. **H2 does have a character ragdoll** (the earlier note `re-h2-bodies.md` was wrong): a pool of 16-particle Jakobsen
   Verlet bodies (`ConstrainedParticleSystem`, stride 0x34) owned by a small per-character *physics link* object
   (`actor+0x6c`). `TestRagdoll` was only a debug class; the real code sits in the game module at 0x611e00..0x617a00
   and calls the engine's CPS through its import table (0x66267c..0x6626ac). **V G**
2. **H2 never saves particles.** When the body comes to rest (energy low for 20 frames, or 1000 frames passed) the game
   **bakes** the particle pose into the character's own skeleton: bone world matrices from the 16 particles
   (0x615850) -> the per-bone animation records as **4-byte quantized quaternions** (x,y,z,w * 112, `vt+0x268` =
   0x47cde0), frees the pool slot and sets a *baked* flag (`physlink+0x263 = 1`). The normal link-object Save
   (0x47a7b0, every character) writes those bone records, the physics link's small state and the dead flags.
   **V G**
3. **Proven in the game (G):** C1-1, a guard killed through his own death routine (vtable +0x5f0), settled in 2 s, saved
   with the game's `ZEngineDataBase::SaveGame(77)`, game quit, relaunched, `LoadGame(77)`: the body lies in the
   identical pose (`20_compare_before_after.png`; only the blood decal is gone). All 69 bone records' pose bytes, the
   world matrix and the dead/baked flags are byte-identical after the load; the same 69 records are found in the
   save file (buffer 13, 36 bytes each) and equal both memory images. There is **no particle chunk** to decode.
4. **Mid-fall:** the save writes only the pool *slot index*; the slot's particles are not saved by any code
   (`CPS::Save/Load` are imported but never called). After loading a mid-fall save the body was baked at once
   (`slot 0, baked 1`), pose = the per-frame records at save time (58/69 records equal). Screenshots of that run
   are unusable (camera inside a blood decal, pause menu up), so this case is **V + numbers only**.
5. **C47 uses the same particle system with a 0x39-byte particle** (H2 0x34 + a float + an "in use" byte) and **does
   not bake**: when the CPS goes to sleep, CRagDoll's CalcMats (0xfe54ab0) simply stops rewriting the skeleton, so the
   last link matrices hold the pose. Port plan (section 5): capture each body's particle positions at F5, write them
   back after the re-kill at F9 with zero velocity, wake the CPS for a short settle.

## 1. Classes and ownership (H2, V)

| what | where | notes |
|---|---|---|
| character | `ZTRACKLNKHM2` vtable 0x6558b8 (guards), hero `ZHITMAN2` 0x656b08 (`ZPlayer` < `ZLNKWHANDS` < `ZIKLNKOBJ` < `ZLNKOBJ`) | link-object Save/Load at vtable +0x14/+0x18: 0x47a7b0 / 0x47a950 for the `ZLNKOBJ` level |
| world transform | `*(*(actor+8)+0x50)`: 3x3 + position at +0x24 | `actor+8` = the geom's base block (local), its +0x50 = world |
| physics link (per character) | heap object at `actor+0x6c` (vt +0x238 returns it) | `+0` bool, `+9` bone count (`<0x61` checked), `+0xd..` up to 4 impulse records (0x14 each, count `+0x5d`), `+0x61..` up to 8 **attachments** (0x38 each, count `+0x221`: geom ref, bone, matrix, offset vector), `+0x25f` pool, `+0x263` **baked**, `+0x264` **pool slot** |
| ragdoll pool | `(*(sysif+0x18a0))->vt[0x90]()` = physics params / pool: `+4` dt scale, `+8` impulse scale, `+0xc` quality, `+0x1c` slot count, `+0x20` slots (0x1df bytes each), `+0x24` the hero's own slot, `+0x28` used flags | `0x611ea0` alloc, `0x611f00` free, `0x611f40/0x611f80` slot <-> index (index 0 = none, -1 = the hero slot) |
| ragdoll slot (0x1df) | `+0x14` active, `+0x15` **awake**, `+0x16` frames left (1000), `+0x1a` energy cap (150.0), `+0x1e` energy (1500.0), `+0x22` still frames, `+0x26` geom data, `+0x2a` time, `+0x2e` anim matrices, `+0x32` skeleton, `+0x36` owner actor, `+0x3f` 16 pin flags, `+0x7f` 16 pin counters, `+0xbf` 16 pin targets (vec3), `+0x17f` **CPS**, `+0x183..+0x1bb` bone index per body part (-1 = none) | ctor 0x613d70 (allocates the CPS, 0x65 bytes, CPS ctor 0x4de9b0 via import), init from the skeleton 0x615400 -> 0x614180 |
| ConstrainedParticleSystem | `+4` asleep?, `+0xf` particle array, `+0x28` particle count (16) | particle 0x34: **+0x00 last move (pos - previous pos), +0x0c pos, +0x18 old pos, +0x24 velocity/force, +0x30 inverse mass** (`SetParticlePos` 0x4dd5f0, `SetParticleOldPos` 0x4ddad0, `SetParticleVel` 0x4dd670, `InitParticle` 0x4dd690) |

## 2. From death to save (H2)

1. **Death** (vtable +0x5f0 = 0x5092c0): seer lists updated (`Msg_SeerDel`, `Msg_ObjectAdd`), **dead flag `+0x7a3 |= 0x20`**,
   AI off (`+0x650(0)`, `+0x5b8(1)`, `+0x5bc()`), then **Die** (+0x660 = 0x509480): if no death animation is chosen
   (`+0x7a9 == 0`) it asks for a ragdoll, `vt+0x32c(1,1,0)` = 0x468d20 -> 0x46ee50 -> **0x612360**; drops the
   inventory (`InventoryOwnerDied`). (+0x660 alone gives a ragdoll but the guard is not dead: he gets up and walks on.)
2. **Ragdoll start** 0x612360: takes a pool slot (`+0x264`), 0x613e70 -> 0x613d70 (slot fields, CPS created once per
   slot) + 0x615400 -> 0x614180 (16 particles from the current bone matrices, velocities from the animation),
   0x6137b0 (awake, 1000 frames, energy 150/1500), `+0x263 = 0`. A bullet: 0x612480 -> 0x613f20 (`BlowDirBomb`).
3. **Every frame** 0x6121c0 (only while a slot is held and not baked): 0x613920 = pinned particles pulled to their
   targets, `CPS::Move(dt * scale)` (dt clamped 0.005..0.03), energy bookkeeping; **asleep** when the energy stayed
   under the cap for more than 20 frames or the 1000 frames ran out (`slot+0x15 = 0`). While awake, 0x613bc0 moves the
   character with the body.
4. **Bake** (same function, `Move` returned 0): 0x615850 computes every bone's world matrix from the particles
   (0x615610 per bone: direction + position -> actor `vt+0x98` = world-to-local on the geom block; 0x615690 for bones
   that follow their parent), `vt+0x268` (0x47cde0) turns the bone matrices into the bone records, then the slot is
   freed: `+0x264 = 0`, **`+0x263 = 1`**. From then on nothing simulates the body again.
5. **Bone records** (`actor+0x1c` array, `+0x20` count = 69 for a guard, 0x18 bytes each): `+0` bone header
   (`0x40b47800` etc.), `+8..+0xb` **rotation, 4 signed bytes = quaternion * 112** (root record: 3 bytes), `+0xc`,
   `+0x10` pointers into the animation buffer, `+0x14` child list. 0x47cde0: per bone `M_rel = M_parent^-1 * M_bone`,
   `FUN_005c2960` matrix -> quaternion, `* 112.0` (0x648d90), `__ftol`. (bone 7 of the test guard: `4f 4f 00 00` =
   (0.705, 0.705, 0, 0), 90 degrees about x+y.)
6. **Save** (`ZEngineDataBase::SaveGame` -> geom list -> each geom's Save; the link object's is 0x47a7b0):
   1 byte `+0x70`, the anim id `+0x58`, **physics link 0x612040** (`+0x263` baked, `+9` bones, `+0x221` attachment
   count, `+0` bool, per attachment geom ref + bone + matrix vec + offset vec, **slot index**), the child list (each
   child's own record via 0x479d40), **per bone record: 16 raw bytes + 2 safe pointers (+0x10, +0xc) + child index =
   36 bytes**, the vectors `+0x24`, `+0x48`, `+0x81`, `+0xa5`, the sub-object at `+0x54`. The actor levels above
   (ZActor 0x462420, ZTRACKLNKHM2 0x5084d0) add the flags byte `+0x7a3` (dead bit 0x20) etc. (re-h2-bodies.md section 1).
7. **Load** (0x47a950), in this order: `vt+0x200` = 0x47cb20 **re-creates the bone record array from the bind pose**
   (`vt+0x268` again), raw byte, anim id, **physics link 0x612100** (slot index -> pointer, no particles), children,
   **bone records overwritten with the saved 16 bytes each** (pointers re-resolved), vectors, sub-object, `vt+0x240`.
   The character object itself comes from the level file; the load patches it in place (re-h2-saves.md section 2).
   So **the actor is restored first, the pose comes in with it, and there is no particle system to restore**: a baked
   body has no slot. Bone matrices are rebuilt from the records by the animation system each frame.

What H2 does **not** save: particles, velocities, the slot's energy/frames, the blood decal.

## 3. In the game (G)

Driver: `python tools/re/h2_repl.py serve --scene C1-1/C1-1__MAIN.gms` (game on desktop `H2Tests` in a kill-on-close job;
the DRM wrapper needs `steam.dll` on PATH and the running Steam client; `Hitman2.ini` of the copy gets `Window`,
`Resolution 800x600`, the scene), then `python tools/re/h2_repl.py run "<code>"` with `h2lib.H2`:
screenshots = SwapBuffers import of RenderOpenGL.dll wrapped with a glReadPixels copy (the hidden desktop is not
composed, PrintWindow is black); kill = remote thiscall of vtable +0x5f0 with the game threads suspended; save/load =
remote `SaveGame(this = *(sysif)+0x98, slot)` / `LoadGame(slot)` (the menu's own calls, 0x555d23 / 0x556444).

| step | result |
|---|---|
| start C1-1, find guards (vtable scan, 26), the hero | `00_start.png` |
| kill guard `Ground` id 2476 near (3211, 4, -9733) | ragdoll slot, 16 particles, `frames` 1000 -> 917 -> 835, asleep and **baked after 2.0 s** (`slot 0, baked 1`), dead flags `0xde` |
| hero moved next to the body (world transform position written), view | `10_before_save.png` |
| `SaveGame(77)` | `Save/77.1` 60 B, `77.2` 4705 B, `77.3` 155975 B (1.42 MB raw); `state_before.json` |
| quit (job closed), relaunch, `LoadGame(77)`, 22 s | hero back at the save spot (within 1 cm), `13_after_load.png`, `20_compare_before_after.png`: same pose; the blood pool is missing |
| compare | victim found again by position (0 cm); world matrix identical; `+0x7a3` 0xde both; `baked 1, slot 0`; **69/69 bone records equal in bytes 0..0xb** (bytes 0xc..0xf are heap pointers, re-resolved) |
| save file | `77.3`: deflate at offset 21 (header `155963, 1421046, 6, 1421046, 155963`, 1 byte 0), buffer table, **buffer 13 (geoms) + 0x24a28**: 69 x 36 bytes = the bone records, 69/69 equal to memory before the save and after the load |
| mid-fall save (`78`, 0.35 s after the kill, slot active, 942 frames left) then load | body baked immediately after load; records 58/69 equal to the at-save frame; screenshots unusable (see 0.4) |

## 4. C47 equivalents (V in HitmanDlc via ReVa; runtime checks: section 6)

| H2 | C47 |
|---|---|
| physics link at `actor+0x6c`, pool slot | a **routine** on the track-link object: TLO `vfunc+0x240("RagDoll")` (thiscall, ret 4, 0xfd63ea0: walks the routine list `*(*(t+0x50)+4)`, compares routine `+0x20` with the name) returns its state object = **CRagDoll** (0x1c0 bytes, vtable 0xfece1d0; `+4` routine, `+8` the TLO, made by the routine handler 0xfe51490), one per character, no pool. (`vfunc+0x248(name, prio)` is NOT a lookup: it ADDS a routine - BecomeRagDoll uses it; calling it from outside crashed the probe.) **G** |
| slot `+0x15` awake / `+0x16` frames / energy | CRagDoll `+0x40` ragdoll on, `+0x41` simulate, `+0x42` resurrect asked, **`+0x43` settled**, **`+0x44` frames (1000, -1 = off)**, `+0x48` 50.0, `+0x4c` 500.0, `+0x50` dragged, `+0x55` bad skeleton, `+0x56` checked, `+0x57..+0xaf` bone indexes, `+0x1b4` still frames |
| slot `+0x17f` CPS (0x65 bytes) | **CRagDoll `+0x14` CPS** (0x6a bytes, ctor 0xfe5fc20), freed in 0xfe51ae0 |
| CPS `+0xf` particles, `+0x28` count | same offsets; **CPS `+4` = asleep** (CalcMats returns early when set, unless dragged or geom flag 0x2000) |
| particle 0x34: +0 move, +0xc pos, +0x18 old, +0x24 vel, +0x30 inv mass | **particle 0x39**: `+0x00` previous pos (set = pos at start, 0xfe58db0), **`+0x0c` pos**, **`+0x18` old pos**, `+0x24` velocity/force accumulator (bomb: `+0x24 += d`, `+0x18 -= d`, 0xfe5eb50), `+0x30`, `+0x34` floats, **`+0x38` in-use byte** |
| bake (0x615850) + bone records | **none**: CalcMats 0xfe54ab0 copies the in-use particle positions to `CRagDoll+0x1b8` (12 bytes each, capacity `+0x1bc`) and sets every link matrix with TLO `vfunc+0x708(&mat, &pos, ix)` (SetLinkMatPosByIx) each frame while awake; asleep = skeleton left as it is |
| `BecomeRagDoll` | 0xfe009f0: dead flag `+0x76e` checked, `vfunc+0x248` -> routine `vfunc+0xc(1,0,0)`, `RagDollHit` message with pos + dir; CRagDoll msg handler 0xfe56ee0 -> 0xfe56e30 -> **0xfe58db0** (particles from the skeleton, `+0 = +0xc`), counters reset (1000 / 50.0 / 500.0) |
| CPS Save/Load | absent in C47 |

**Runtime check (G, `tools/re/c47_ragdoll_probe.py`, C1_4 garden guard, BecomeRagDoll with a push):** 16 particles,
all in use; `+0x0c` pos, `+0x18` old pos (pos - old = the motion), `+0x00` = pos after each step, `+0x24` force
accumulator, `+0x30`/`+0x34` = 1.0; the feet particles start at rest on the ground. 8 s after the death the CPS was
**still awake** (`+4` = 0, `frames44` 1000 -> 967: it counts down only on some frames, energy `+0x4c` 4000-18000) and the
body still slid ~20 cm between 4 and 8 s - so "asleep" can't be the capture condition.
**The saves' re-kill never makes a ragdoll:** the scripts' Die native 0xfe009c0 = death bookkeeping 0xfe00690 +
0xfe007a0 (animated death) + `+0x76e = 1`; a memory scan after it found no CRagDoll object at all. A shot death goes
through `BecomeRagDoll` 0xfe009f0 (thiscall(TLO, float hit[6] = position, push), ret 4). That is why bodies lose their
fallen pose after a load today: they are re-killed with a death animation.

## 5. Port plan for C47 (F5 / F9 of `plugins/c47menu`, behind `[Saves] SavesRagdollPose=0`)

(Updated after the runtime check above: capture every ragdoll, asleep or not; re-kill those bodies with
`BecomeRagDoll` instead of the Die native, so there is a ragdoll to write to.)

Why particles, not link matrices: in C47 the particles are the source of truth while the ragdoll is awake (CalcMats
rewrites every link from them), and the re-kill at F9 forms a fresh ragdoll; writing link matrices would be undone at
the next awake frame. H2's quaternion records have no C47 counterpart.

1. **F5 (capture, game thread, `checkpoint::ck_capture` dead loop):** for each dead TLO: routine = `vfunc+0x248("ZIKLNKOBJ_RagDoll")`,
   `rd = *(routine+8)`, `cps = *(rd+0x14)`; skip unless all readable, `n = *(cps+0x28)` in 1..32, `CPS+4` asleep (=
   settled; a body still falling keeps today's behaviour). Store `n`, the in-use bytes and `pos = particle+0xc` per
   particle (world space), plus the CPS centroid. Size: 32 x 13 bytes + header per body, 64 bodies ~ 28 KB: an
   **optional block appended after `Extra`** in the `.sav` (own magic + size in `Tail.spare`, old files load without
   it, new files load in old builds because the block is past everything they read).
2. **F9 (restore, after `WM_CK 2`, i.e. after the re-kill and the 0.5 s body placement):** for each saved body whose
   CRagDoll has the same `n` and in-use pattern: if every saved float is finite and the saved centroid is within 3 m
   of the current one (else leave the engine's pose - the re-kill already put the body at its spot), write per in-use
   particle **`+0x00 = +0x0c = +0x18 = saved pos`, `+0x24 = 0`** (zero velocity: Verlet velocity = pos - old pos),
   then wake it for a short settle: `CPS+4 = 0`, `rd+0x43 = 0`, `rd+0x44 = 30` (frames), `rd+0x1b4 = 0`, and set the
   track-link flag the engine sets for that (`*(t+0x75e) |= 0x2000000`). Constraint rest lengths are the same skeleton,
   so a pose that was at rest stays at rest; the 30-frame budget puts it back to sleep even if it doesn't.
3. **Never explode:** finite + distance check before writing; write all particles in one game-thread call (no frame
   between); if after 1 s any particle is non-finite or > 3 m from its saved place, re-place the body the old way
   (`place` at the saved spot) - the current behaviour, which the existing `test_saves_bodies` covers.
4. **Test** (`tools/tests/test_saves_ragdoll.py`): headless, `ship.lock` absent, one game: kill a guard, wait until
   `CPS+4` is set, read the particle positions, F5, F9 (the load route), wait for the replay + 2 s, read again;
   pass = every particle within 5 cm, all finite, `CPS+4` asleep again; with `SavesRagdollPose=0` the same run shows
   the difference the feature removes (the re-kill's fresh pose).

Risks: a body moved by the player (drag) after the save sets `+0x50`; the save only captures asleep bodies. The
re-kill position correction (`far`, 1 m) runs before the restore; the restore moves the body by at most what the
ragdoll moved between the death spot and its rest. C47's `+0x30`/`+0x34` particle floats are not interpreted (left as
the re-kill made them: mass / radius-like constants of the same skeleton).

## 5b. Prototype (done, `plugins/c47menu/src/ragdoll_pose.rs`, off by default)

- `[Saves] SavesRagdollPose=0` (build_mod.py default; tests switch it with `c47menu_rg_set(1)`; debug counters
  `c47menu_rg_dbg()` = captured | written << 8 | skipped << 16 | undone << 24).
- F5 (`sv_save` -> `rg_capture`): per dead TLO with a CRagDoll (vfunc 0x240("RagDoll")): name, particle count, in-use
  mask, 32 x pos. Written after `Extra` in the `.sav`, flagged by `Tail.spare[3] = "47RG"`, `spare[4]` = block size
  (old files load without it; old builds ignore the block). Nothing is written while the feature is off.
- F9 (`sv_load_as` reads the block -> `RG_PENDING`): checkpoint step 1 re-kills those characters with `BecomeRagDoll`
  (hit at the saved centroid, no push) instead of the Die native (`rg_kill`); step 2 (0.5 s later, after the body
  placement) `rg_restore` writes previous = pos = old = saved, accumulator 0, frames 30, CPS awake, TLO `+0x75e |=
  0x2000000`, if counts/masks match and the centroids are within 3 m; 1.5 s later `rg_check` (WM_CK 10) puts the
  re-kill's pose back on any body that went non-finite or > 3 m away.
- Engine calls added to `tools/tests/test_signatures.py`: TLO vfunc 0x240 (1 arg), BecomeRagDoll (1 arg).
- **Test `tools/tests/test_saves_ragdoll.py` (C1_4 real route, garden guard shot down with a push, F5 / walk / F9):
  PASS - captured 1, written 1, undone 0; all 16 particles within 0.4 cm of the saved pose (median 0.2 cm).**
- **Open cases (2026-12-04 evening, `test_saves_ragdoll.py --case X`, the merged main build; no plugin change was
  needed):**

  | case | what | result |
  |---|---|---|
  | basic | as above | PASS: 0.4 cm max |
  | drag | the settled body moved 2.5 m along -z (all particles shifted and woken: what a drag leaves; a real drag by 47 needs input this harness does not drive), settles 6 s, then F5 | PASS: 0.2 cm max. The track-link position follows the particles (moved 250 cm too), so ck's body placement and the pose agree |
  | drag `--shift 400,0,0` | the 4 m x-shift put the body off a ledge to y = -455 (under the garden), still falling 6 s later | written, not undone, then 339 cm further down 4 s after the load: a falling body falls on (as in `falling`). The first run of it timed out in the load wait (240 s); the rerun loaded normally, so the timeout was not reproduced |
  | anim | the guard dies by the Die native (what knife / fiber-wire / poison / script deaths have in common in C47: an animation, no CRagDoll) | PASS: nothing captured, dead after the load, body 0 cm from where it lay (the re-kill replays the same death animation) |
  | falling | F5 0.25 s after the shot | PASS: written, not undone, finite; centroid 55 cm from the saved one (it lands from the saved spot with zero velocity) |
  | twice | F5/F9, then F5/F9 of the restored body | PASS: 0.4 / 0.5 cm max |
  | multi | C4_1, the 3 characters nearest 47 shot (Patrol_02 officer and 2 soldiers) | PASS: captured 3, written 3, undone 0; max 0.9 / 0.5 / 2.1 cm |

- Knife / wire / poison: H2 needs no ragdoll for them either. Its actor Save writes the current bone records for every
  character (section 2), so an animated death comes back as its last animation frame. In C47 the F9 re-kill (Die
  native) replays the same death animation, which ends in the same pose (`anim` case: 0 cm). So switching those deaths
  to BecomeRagDoll was not done: it would turn a death animation into a ragdoll fall and change the pose. Real knife
  and wire kills by 47 were not driven (they need 47 next to the victim plus input). The Die native is the shared end
  of those deaths.
- Still open: a real drag by 47 (the simulated one checks the save side only); the owner should look at a few loads
  in a real playthrough before the default flips to 1.

## 6. Corrections to re-h2-bodies.md

- "H2 has NO ragdoll for characters" - **wrong**: H2 has one (section 1-2); `ZIKLNKOBJ_TestRagdoll` is a separate
  debug class. The previous session read the text decompile, where the game module calls the engine's
  ConstrainedParticleSystem only through an import table, so no direct callers showed.
- "H2 dead bodies are animation-driven, pose not serialised" - **wrong**: the rest pose of a ragdolled body is saved,
  as the bone records the bake writes (quantized quaternions), not as particles.
- "`ConstrainedParticleSystem::Save/Load` has no caller" - right (imported by the game module, never called).
- C47 "particle block pointer `CRagDoll+0x1b8`" - that is CalcMats' **position copy**; the CPS is at `+0x14`. The
  0x39 particle record is now confirmed (V) with pos at `+0xc`, old pos at `+0x18`.
- Verdict "keep the re-kill" still holds for *placing* bodies; the pose can now be restored on top of it (section 5).

## 7. Address index

H2 (exe image): game-module ragdoll 0x611e00..0x615a00 (start 0x612360, frame 0x6121c0, move 0x613920, bake 0x615850,
save/load 0x612040/0x612100, pool 0x611ea0/0x611f00/0x611f40/0x611f80, slot ctor 0x613d70, init 0x615400/0x614180,
bullet 0x613f20), CPS import table 0x66267c..0x6626ac, link-object save/load 0x47a7b0/0x47a950, bone records -> quat
0x47cde0, bone array init 0x47cb20, Kill 0x5092c0 (vt +0x5f0), Die 0x509480 (+0x660), ragdoll request 0x468d20
(+0x32c), `SaveGame` 0x41aad0, `LoadGame` 0x41af70, `g_pSysInterface` 0x6a6c5c, vtables `ZTRACKLNKHM2` 0x6558b8,
`ZHITMAN2` 0x656b08 (ctor 0x50ee30).
C47 (HitmanDlc): routine `_ZIKLNKOBJ_RagDoll` 0xfe51460 / handler 0xfe51490, CRagDoll vtable 0xfece1d0, init
0xfe51870, msg 0xfe56ee0, hit 0xfe56e30, become 0xfe58db0, CalcMats 0xfe54ab0, frame/settle 0xfe59660, bomb
0xfe5eb50 / 0xfe5ec70, CPS ctor 0xfe5fc20, `BecomeRagDoll` 0xfe009f0, `ResurrectFromRagDoll` 0xfe00bf0.
