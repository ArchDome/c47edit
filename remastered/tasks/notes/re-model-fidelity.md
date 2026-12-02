# re-model-fidelity: raising character model quality (smoother bald head), feasibility (2026-12-02)

Owner's idea: higher-fidelity characters, first of all a smoother bald head for 47. Game-free study: decompile
(`J:\Tools\ghidra_projects\decomp\HitmanDlc.dlc.c`; ReVa not available), disassembly of the clean HitmanDlc.dlc,
the clean C1_1 pack read with `tools/c47spk.py` / `tools/c47mesh.py` (survey scripts `J:\Tools\re_scratch\charmesh.py`,
`skinsplit.py`, outside the repo, print numbers only). Addresses at HitmanDlc 0x0fcc0000.
**V** = read in code/data, **I** = inferred, not yet run.

## Short answer

- **47 is very low-poly:** his visible body mesh is **544 vertices / 1172 faces** (1138 triangles + 34 quads), the
  bald **head about 131 vertices / ~200 faces**. Every face is flag 0x20 (bilinear texture, unlit): characters get
  **no lighting and no normals**, the shading is painted into the texture. So normal smoothing (at runtime or
  offline) changes nothing you'd see; only more geometry rounds the silhouette.
- **The head is the easy part:** it's rigid on one bone (Head). Subdividing it means adding vertices to the
  Head's range and faces/UVs to the mesh; only the neck seam joins other bones. An offline build-time tool can do
  it (no engine patch) while staying under the engine's skinned limit (**4096 skin points per character**; 47 uses
  2840).
- **The whole body is harder:** joints use C47's own skin format (per-bone vertex copies + blend lists + copy
  lists); new body vertices need those generated. Possible, but a real project.
- **A runtime plugin pass** (subdivide at load) is possible in principle (hook the ZLnkObj init 0x0fdb70e0) but
  harder than the offline tool and gains nothing over it.

## Engine facts (V unless marked)

**Static meshes** (already supported by the mod: `tools/c47_glb.py`, `c47_transplant.py`, `c47mesh.py`): object
header p[6] vertex float offset (REVP chunk, 3 floats/vertex), p[7]/p[8] quad/tri index offsets (CAFP, u16 =
vertex x 2), p[9] face-texture records (XTFP, 12 bytes/face: flags, 0, texture id, ...; UVs in PUVC, 8 floats per
textured face = per corner, so UV seams cost no extra vertices), p[10..12] counts. Limits per c47edit: 16384
vertices, 10000 faces per mesh; the u16 x2 index caps a mesh at 32767 vertices.

**Face flags** (editor dump 0x0fd585f0, names at 0x0feeac90..): 0x01 trans, 0x02/0x04 (two blend modes), 0x08
wire, 0x10 point / 0x20 bilinear texture, 0x40 / 0x80 lightmap point / bilinear, **0x100 gouraud**, 0x200 opac
(alpha test), 0x400 (opac too), 0x800 mirror, 0x1000 refl, 0x2000 shadow, 0x4000 refrac. 47's body: 1168 faces
0x20 + 4 faces 0x01, **no gouraud, no lightmap**. The renderer sends no normals (graphics-research.md). There's a
"VertexLight" display option (laptop Options/Display, 0x0fd2a6xx) (I: for the world, not the characters).

**Skinned characters (ZLnkObj, `Z:\Engine\GeomsExtend\Source\ZLnkObj.cpp`):** a character is one mesh object
(47: `<clip>/AllLevels/HitmanDress.zip/HitmanDress/Hero/Ground`, class ZSTDOBJ, type 0x200002) whose extension
chunk (header p[1] -> PEXC chunk "CXEP") holds a `HEAD` block read by **0x0fdb70e0** (init) into a skin struct at
object +0x1f6:

| sub-chunk | 47 | meaning |
|---|---|---|
| LCHE | {29, 2840, 2840, 544} | bones, skin points, (same), **render vertices** (the faces only use vertices 0..543) |
| HMTX | 29 x 96 bytes | per-bone rest matrix (12 doubles) -> skin+0xc as floats (0x30 bytes per bone) |
| HPTS | 29 x i16 | per bone, the END of its vertex range: vertices are stored in bone-local space, sorted by bone. 47: Ground 0-4, Pelvis 5-16, Spine 17-63, Spine1 64-169, Neck 170-250, **Head 251-2196** (render slots 251-543 plus source points), then L/R arm chains and legs 2197-2839 (source points only) |
| HPVD | 2928 bytes | joint blends: groups {target vertex, weight; source vertex, weight; ...}, bit 31 = last of a group, bit 30 = last group (validator 0x0fdb41e0). 47: 173 blended targets, e.g. pelvis vertex 5 = 0.5 x itself + 0.5 x thigh point 2706 |
| VRMP | count + pairs | copies render slot <- source point (both as float offsets, /3). 47: 252 copies, render 24..543 <- points 2200..2839 (the arms and legs) |
| HPRE | 2204 bytes | per-bone records, 0x26 u16 apart (I: hierarchy / ragdoll limits; used by the ragdoll 0x0fda61c0 and 0x0fdb88c0) |
| HPMO | 2568 bytes | morph targets (facial animation: the .mor tracks) blended per frame |

**Per-frame deform 0x0fdb4520:** copies all skin points (HPTS last end x 12 bytes) into a stack buffer
`float local_c2c8[12288]` (= **4096 points**; frame size 0xc2c4 at 0x0fdb4523), applies the morphs (HPMO), then the
bone transforms, blends and copies, and the first LCHE[3] vertices are what gets drawn. More than 4096 points
overruns the stack. Raising it = patch the frame size and every ebp-0xc2c8 reference in that function, or replace
the buffer from a plugin hook: possible, not needed for the head.

**Where 47's mesh lives:** in every mission level's Pack.SPK, as a clip copied from `AllLevels/HitmanDress.zip`
(hero vfunc 0x504 swaps outfits by that path). Each outfit 47 can wear is its own full mesh with its own copy
of the head (C1_1: Hero/Ground 2840 points; RegAsianMale01/02/03 Ground ~2022-2026), so a head upgrade applies
per outfit per level: 13 levels x 2-6 outfits, done by a build tool.

## What it takes (and limits)

| approach | works? | why |
|---|---|---|
| runtime normal smoothing | no visible change | characters are unlit (no normals, no gouraud) |
| runtime subdivision in a plugin (hook 0x0fdb70e0, rebuild the arrays on the heap) | possible | same rebuild as the offline tool, but in Rust at load, per character, and tied to the engine's memory layout; no gain |
| **offline head subdivision** (build tool) | **yes** | the head is one bone: new points go into the Head range; seam vertices on the neck keep their blends |
| offline whole-body subdivision | yes, harder | new joint vertices need HPVD blends / VRMP copies generated; 4096 points cap (47 at 2840: ~1250 to spare unless the cap is patched) |
| new high-poly 47 from modern art (Blender) | big | a converter from weighted skinning to C47's per-bone copies + blends, all outfits, ragdoll records (HPRE) kept |
| sharper head **texture** | yes, cheap | the shading is in the texture: a hi-res redraw of the head texture (ids 976/977 in C1_1) helps a lot by itself |

**Head subdivision details:** take the faces whose vertices are all Head-owned (render slots 251..543 that VRMP/
HPVD don't overwrite: 131 vertices, 193 faces entirely on them); one Loop/Catmull-Clark step gives about 4x faces
(~800) and ~+400 vertices; the boundary ring (where the head meets neck/collar faces) stays fixed so the seam
doesn't crack. New vertices = new render slots AND Head-range points. Inserting them shifts every later range,
so HPTS ends, VRMP pairs, HPVD indices and face indices after the insertion point all get remapped (or append
the new points at the end of the Head range and renumber the tail). UVs interpolate per face corner (PUVC).
Ragdoll and animation are unaffected (same bones, same HMTX).

**How it compares (I, not measured here: there's no Contracts/BM mesh reader in the repo yet;
OTHER_TITLES.md lists Contracts' geometry as `.PRM`):** C47's 47 at ~1.2k faces is far below the later games'
models; a Contracts 47 could only be compared once a PRM reader exists (OTHER_TITLES plan item "PRM (meshes)").
Porting a Contracts 47 mesh wholesale would hit the same skin-format converter as the "new high-poly 47" row.

## Staged plan with effort

1. **Reader/writer for the HEAD block, round trip byte-identical** (`tools/c47skin.py`: parse LCHE/HMTX/HPTS/HPVD/
   VRMP/HPRE/HPMO, rewrite unchanged; list per-bone ranges; render the deformed rest pose to PNG for checking).
   ~1 day.
2. **Head-only subdivision for 47's suit in one level** (C1_1), boundary fixed, UVs interpolated, indices remapped;
   headless screenshots from 4 sides vs stock; a test that the level loads, 47 animates and the ragdoll runs.
   ~2-4 days.
3. **All outfits and all levels** via build_mod (feature switch `smooth_head`), installer backs up nothing new
   (packs are already rebuilt). ~1 day.
4. Optional: hi-res head texture redraw (art, not code). 
5. Later: whole-body subdivision (blend generation), or the Blender-to-C47 skin converter for a new model;
   patch the 4096-point cap if needed. 1-3 weeks; only after 2-3 show the gain is worth it.

Risks: the faces at the collar mix head and body points (choose the boundary ring carefully); outfits may share
head vertices differently (check each); NPCs use the same format, so the tool would work for them too (bigger
scope later).
