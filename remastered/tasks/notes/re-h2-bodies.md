# H2 vs C47: how bodies, ragdolls and characters are saved - findings and verdict

> **CORRECTED 2026-12-04 by `re-h2-ragdoll.md` (ReVa + in-game test).** Points 0.2, 0.5, section 2 and section 5 below
> are wrong: **H2 does have a character ragdoll** (16-particle Verlet body per character, game module 0x611e00..0x615a00,
> calling the engine's ConstrainedParticleSystem through an import table - invisible to a text search for callers).
> When the body comes to rest the game bakes the pose into the character's bone records (quantized quaternions),
> which the normal link-object Save (0x47a7b0) writes; verified by save -> quit -> load in the game. The C47 CPS is at
> `CRagDoll+0x14` (not `+0x1b8`, which is CalcMats' position copy). Read `re-h2-ragdoll.md` instead of sections 0.2-0.5.

2026-12-04. Sources: `J:\Tools\ghidra_projects\decomp\hitman2.exe.c` (H2, base 0x400000) and `HitmanDlc.dlc.c` (C47, base 0x0fcc0000),
plus the `saves` worktree (`plugins/c47menu/src/saves.rs`, read only). **ReVa tools were NOT exposed to this session** (no
`mcp__*reva*` / ghidra tool exists in its tool list), so this is the text decompile only: no live disassembly, no vtable walking
in Ghidra (I read a vtable straight from the DLL with a small script). Marks: **V** read in code, **I** inferred, **?** open.
Task (2) (script VM save body) is **not done**: see section 4.

## 0. Short answer

1. **The H2 character class chain is identified (V):** `ZLNKOBJ`(0x105) < `ZIKLNKOBJ`(0x1f9) < `ZCTRLIKLNKOBJ`(0x205) <
   `ZLNKWHANDS`(0x43b) < `ZActor`(0x6ca) < `ZTRACKLNKHM2`(0x7b5); the hero is `ZPlayer`(0xb61) < `ZLNKWHANDS`. (Sizes = the
   registered object sizes, `FUN_0042b5e0(name,size,parent,...)`.) These are the same family as C47's track-link objects.
2. **H2 has NO ragdoll for characters.** The only ragdoll class in H2 is a stub `ZIKLNKOBJ_TestRagdoll` (registered at
   0x4462c0 call, line 118569; nothing else mentions it). C47's HitmanDlc has the full thing: `ZIKLNKOBJ_RagDoll` (ctor
   0xfe51460, state object "CRagDoll" 0x1c0 bytes, vtable 0xfece1d0), natives `BecomeRagDoll` 0xfe009f0, `CheckBecomeRagDoll`
   0xfe003d0, `ResurrectFromRagDoll` 0xfe00bf0, msgs `RagDollHit`/`RagDollAdjust`. So **there is no H2 "ragdoll bone pose
   writer" to copy**: H2's serializer never had to save a character ragdoll. H2 dead bodies are animation-driven actors (current
   animation saved by name, see re-h2-saves.md section 3); the ragdoll-like physics H2 does save is on props (below).
3. **What H2 does save for physics is real and small:** `ZGEOM_QRigidBody` Save/Load `0x4e25b0`/`0x4e2690` call
   `ConstrainedParticleSystem::SavePositions/LoadPositions` (0x4dd7e0 / 0x4dd840): per particle, in this order, **old position
   (+3 floats), position (+0), and the floats at +6 and +9**; stride `0xd` floats (0x34). A verlet system keeps velocity as
   pos - oldpos, so saving pos+oldpos preserves motion exactly; there is no NaN/penetration guard in the save/load code itself
   (V: none present). The full `ConstrainedParticleSystem::Save/Load` (0x4dd8a0/0x4dd990: particle count, same 4 vectors per
   particle, then two constraint arrays with 3 words per constraint) has no caller visible in the decompile (? virtual or unused).
4. **C47 has the same particle system, with no save/load functions and no symbols.** HitmanDlc contains the code (strings
   `ERROR: ConstrainedParticleSystem...`, source path `Z:\Engine\Dynamics\Source\partic...`, QRigidBody class `ZGEOM_QRigidBody`
   at 0xfe65c20) but it was inlined into the DLC without export names. The particle record is **0x39 bytes in the C47 init loop**
   (`local_14 += 0x39`, flag byte at +0x38) vs 0x34 floats-only in H2's save loop: layout is close but **not proven identical**.
5. **Verdict: the H2 approach does not map onto bodies, and a ragdoll-pose prototype is not "clearly small".** I did not write
   the Rust prototype or a headless test (reasons in section 6). The note below gives exactly what a capture needs so the
   `saves` lane can decide.

## 1. H2 character Save/Load, in order (V)

Leaf `ZTRACKLNKHM2` `0x5084d0` (Save) / `0x508640` (Load), calls the chain below, then writes:
`+0x75a,+0x75e,+0x762,+0x766,+0x76a` (ints), `+0x7a5` (int/float, init 1.0), `+0x7a3` (2 raw bytes: **flag byte, bits tested: 0x1, 0x8, 0x40,
0x80 = state flags**), a buffer-slot value (`param_2 vtable 0x24` / read `0x2c`), a count + list of `{3 ints}` per entry of the vector
at `+0x76e..+0x772` (4-byte pointers to 3-int records), then `+0x6ca,+0x6ce,+0x6d2,+0x6d6,+0x6de,+0x6e2,+0x6e6,+0x6ea`.

`ZActor` `0x462420`/`0x462830` (after calling the `ZLNKWHANDS` pair): ~62 fields. Selected: `+0x547,+0x54f,+0x553` (3 ints),
`+0x557` (int), `+0x55b` (bool), `+0x55c..+0x560`, `+0x568,+0x56c,+0x570`, `+0x574,+0x578`, **`+0x57c` (vector), `+0x588` (vector)**,
`+0x594,+0x598`, **`+0x513` = a geom pointer written with `GeomPtrToRef`** (loaded with `GeomRefToPtr`), an optional heap block at
`+0x5ad` (count at +8, then `n*16` bytes of 4-float items and `n*4` bytes of ids; **allocated on load**, 0x18-byte header), `+0x5b1` (bool),
`+0x5b2`/`+0x5be` (vectors), `+0x5ca,+0x5ce,+0x5d2,+0x5d6,+0x5a4`, bools `+0x5da,+0x5df,+0x5e0,+0x5e1`, ints `+0x64f..+0x667`, `+0x66b,+0x66f,+0x670`,
`+0x67a,+0x67e,+0x682,+0x564`, a loop of 4 x 4 ints at `+0x4d9..`, `+0x4cf`, `+0x6a6..+0x6be` (7 ints), `+0x6c5`, bool `+0x6c2`, `+0x54b`, bool `+0x6c9`.
Load starts with a **virtual call at vtable `+0x570`** before reading (a "prepare for load" hook, I: re-inits derived state), and
`ZActor`'s init `FUN_00462d40` sets flags and creates a `ZAIMTHINGY` helper if `+0x178` ref is 0 (so helper objects are recreated, not saved).

`ZLNKWHANDS` `0x47ee20`/`0x47eec0`: `FUN_0046de80` (ZIKLNKOBJ, below), `FUN_0046e110`, **two embedded sub-objects at `+0x374` and `+0x30c` each
saved through their own vtable slot 0 (save) / 1 (load)** (made by `FUN_0047e5f0(0x15)` and `(0x11)` in the ctor `0x47eaf0`; I: IK/animation controllers, class unknown),
three raw 12-byte vectors `+0x3dd,+0x3e9,+0x3f5` (**position-sized: I: hand/aim targets**), two raw bytes `+0x40d,+0x40e`, float `+0x205` (init 1.0).

`ZIKLNKOBJ` `0x46de80` -> `FUN_0046e8e0`: **the link tree**: ints `+0x14f,+0x137,+0x105,+0x1ed,+0x128`, bool `+0x136`, two `FUN_0046e110` blocks
(each: bool, 2 vectors at +1/+0x25, 3 ints, and an **object reference** via vtable `0x3a4` of the owner), then a **container at `+0x1f1`** written as
count + for each child: its id (vtable +4) and its own Save (vtable `+0x14`). So **each child link object (animation sources, IK, any
`ZIKLNKOBJ_*` child incl. a ragdoll if one existed) serialises itself recursively**; the parent only writes the child list.
Then 0x1f9 raw 4 bytes, `+0x1fd`, `+0x201`.

Order summary: geom base -> link tree (children recursive) -> hands/IK sub-objects + 3 vectors -> actor core (state ints, vectors,
geom ref, dyn block, flags) -> leaf (state ids, flags byte, list). Position/orientation of the character itself is in the
geom base (`FUN_0047a7b0`, not read in depth, ?).

## 2. How a dead character looks in H2

No separate "dead body" record: a dead actor is the same record with its flags (`+0x7a3` byte and the bools `+0x5da/+0x5e0/+0x6c9`;
which bit is "dead" is **?**) and its **animation name** (buffer 13 of real saves, re-h2-saves.md). On load the actor already
exists in the freshly loaded scene; `LoadGame2` patches it (V: no spawn for characters; runtime-created geoms like `ZGEOM_QRigidBody`
are listed in a class-name table and re-created first). Because no physics pose is serialised for a character, H2 has nothing to
blow up on load: the body is placed by the animation, not by particles.

## 3. C47 equivalents (V where marked)

| H2 | C47 (HitmanDlc, base 0xfcc0000) |
|---|---|
| `ZTRACKLNKHM2` actor | track-link object (`VT_TLO` in saves.rs). **dead flag `+0x76e`** (saves.rs skips `*(t+0x76e) != 0`; `ResurrectFromRagDoll` 0xfe00bf0 writes `0` there; `BecomeRagDoll` 0xfe009f0 tests `!= 1`) V |
| Link tree children (`+0x1f1`) | child IK link objects found **by class name through object vfunc `+0x248`** (`"ZIKLNKOBJ_RagDoll"`), enabled with child vfunc `+0xc(1,0,0)` V |
| (none) | **CRagDoll** state object: 0x1c0 bytes, vtable 0xfece1d0; slots: `+8` init `0xfe51870`, `+0x14` `0xfe51820`, `+0x24` message handler `0xfe56ee0`, `+0x30` `0xfe51ae0`. Fields seen: owner link obj `+8`, its track-link `+0x8`... msg ids `+0x18..+0x3c`, flags `+0x42,+0x43,+0x50,+0x55,+0x56`, bone index slots `+0x57,+0x5b,+0x5f,+0x63,+0x67,+0x6b,+0x7b` (**-1/0..1000 checked: "SetLinkMatPosByIx"**), timer `+0x1b4`, **particle block pointer `+0x1b8`** (reads at `+0xc,+0x10,+0x14` and `+0x3c..+0x50`: pos/old pos vectors, ~0x30 apart) V/I |
| `SetLinkMatPosByIx` | track-link object vfunc **`+0x708(&mat3x3, &pos, ix)`** drives one skeleton link from the ragdoll (called with ix from CRagDoll `+0x57/+0x5b`) V |
| `RagDollHit` | message built in `BecomeRagDoll`: vec6 impulse (pos + dir) sent to the ragdoll child, via script native args `px,py,pz,...` V |
| `ConstrainedParticleSystem` | present, inlined in the DLC, no symbols; particle record 0x39 bytes in the init loop (13 floats + flag byte at +0x38?) I |
| `ZGEOM_QRigidBody` Save/Load 0x4e25b0/0x4e2690 | class present (ctor 0xfe65c20, `ZSTDOBJ_QRigidBody` 0xfe658b0); **no Save/Load**; physics props are not serialised in C47 |
| actor Save/Load pair, `ZSaveGame` | absent (re-h2-saves.md) |

What `saves.rs` captures today (read only, `saves` worktree): per living character the matrix+position through track-link vfunc `+0x190`,
script state, a memory image of script members (`mem_capture`), per dead character a **body spot/facing only**, then the replay re-kills
(Die native), places the character at the body spot **before** the Die native, and corrects after 0.5 s only if > 1 m
(commit 3782204). That is exactly the correct H2-free design: the pose is re-derived by the game's own Die -> BecomeRagDoll path from a
position, never written as particles.

## 4. Scripts (task 2): not closed

No new facts. The script-DLL save/load slots (`g_pScriptDll +0xd0/+0xcc`) point into SDL_Engine, which is not in `hitman2.exe.c` and not
in the Steam install; ReVa was not available to follow the vtable. The only route left: (a) ReVa/Ghidra on a **separate H2 SDL_Engine.dll**
if the owner has one, or (b) the differential save test in re-h2-saves.md section 8 (save twice, diff buffer 19). Nothing in this
session contradicts the re-h2-saves.md VM plan.

## 5. What H2's approach would change for C47

- **Bodies:** nothing to copy. H2 saves no character ragdoll pose; its bodies are animation-driven and placed by animation. C47's
  ragdoll is a different, newer system. The current `saves.rs` approach (re-kill through the engine at a known spot) is the right one.
- **Possible improvement the H2 code does suggest (I, untested):** if resting bodies ever come out differently posed after a load
  (limbs in a different configuration than at the save), capture the CRagDoll particle block (pos + oldpos per particle, count from
  the particle system header) at save time and write it back *after* the re-kill has settled (the same time as the 0.5 s correction),
  with oldpos = pos (zero velocity) and a finite check on every float. H2's own order (oldpos, pos, +6, +9) and the verlet property are
  the only evidence; the C47 record layout (0x39 stride?) must be verified at runtime first.
- **Loose props:** H2's `QRigidBody` save (pos+oldpos per particle) is the right model for **dropped items / crates** that physics moved,
  if saves.rs ever needs more than "item at spot". Same prerequisite: runtime-verify the layout.

## 6. Port plan, risks, verdict

Plan if the owner wants pose fidelity (each step gated):
1. **Runtime probe, no game-changing code:** in the headless harness (4-slot, one game at a time, `ship.lock` absent) read, for one dead body,
   `track-link +0x8c4`? (saves.rs says bodies use `+0x8c4`) -> CRagDoll via child lookup (vfunc `+0x248("ZIKLNKOBJ_RagDoll")` -> its `+8`),
   then `+0x1b8` and dump 0x400 bytes before/after the body settles. Confirms stride, count, and which vectors are pos/oldpos.
2. If the layout matches: add capture to the dead-character record behind `[Saves] RagdollPose=0` (default OFF) in `c47menu.ini`, restore
   after the settle step with oldpos = pos and a hard `is_finite` + bounding-box (within 300 cm of the body spot) guard; otherwise leave the
   engine's pose.
3. Test: kill, F5, move the body (drag), F9, compare particle positions within 5 cm (new `tools/tests/test_saves_ragdoll.py`).

Risks: writing particles while the ragdoll's constraint solver runs can tear the body (the NaN tear we already saw); the record layout is a guess
until step 1; the skeleton-link matrices (`+0x708`) are recomputed from particles by CRagDoll's own handler (`0xfe56ee0` msg CALCMATS), so
only the particles need restoring, nothing skeleton-side (I).

**Verdict:** H2 gives **no portable body/ragdoll serializer**: its characters have no ragdoll, and the code that does save particles
(`QRigidBody`) has no C47 counterpart to call. Do **not** build a ragdoll-pose prototype now; keep the saves.rs re-kill approach. The
only worthwhile follow-up is the cheap runtime probe in plan step 1, and only if the owner still sees differently posed bodies after loads.

## 7. Address index

H2: character Save/Load `0x5084d0/0x508640` (ZTRACKLNKHM2), `0x462420/0x462830` (ZActor, class reg 0x462518? line 54518), `0x47ee20/0x47eec0` (ZLNKWHANDS),
`0x46de80/0x46ded0` + `0x46e8e0` + `0x46e110/0x46e1b0` (ZIKLNKOBJ link tree), `0x45a160` (ZPlayer), QRigidBody `0x4e25b0/0x4e2690`,
CPS `SavePositions 0x4dd7e0`, `LoadPositions 0x4dd840`, `Save 0x4dd8a0`, `Load 0x4dd990`, class registrar `FUN_0042b5e0`, ctor `FUN_0047eaf0`.
C47 (HitmanDlc): `_ZIKLNKOBJ_RagDoll 0xfe51460`, handler `0xfe51490`, CRagDoll vtable `0xfece1d0` (init `0xfe51870`, msg `0xfe56ee0`),
`BecomeRagDoll 0xfe009f0`, `CheckBecomeRagDoll 0xfe003d0`, `ResurrectFromRagDoll 0xfe00bf0`, `ZGEOM_QRigidBody 0xfe65c20`, CPS init loop around
decompile line 308450 (`0xfe5xxxx`, stride 0x39).
