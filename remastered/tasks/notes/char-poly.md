# Character polygon count: research spike (2026-12-05, branch charpoly)

Owner's question: "maybe 47's face shouldn't be so low poly. Can we figure out a clever way to bump up the polygon count for all of the characters?"

## Answer in short
- **Smooth normals will not fix the low-poly look.** The engine already lights most character vertices smoothly. Measured in game, only 16-19 % of
  the positions that several faces share get different colours per face, and averaging them changes 2-4 % of vertices by about 12/255 per channel.
  What looks "low poly" on 47's face is the **outline**: the skull, jaw and nose silhouette, made of large polygons (see the head crops).
- **Load-time subdivision is the lever, and most of it already exists**: `tools/c47_smooth_head.py` (feature `smooth_head` / `smooth_head_2` /
  `smooth_limbs`, default no; graphics notes and `model-fidelity-tool.md`) subdivides 47's head, and its `test_feature_load` runs already PASS.
  **Recommendation:** (1) put `smooth_head` (level 1, or level 2) in front of the owner as a playtest switch; (2) generalise it to every character
  (guards fit easily, numbers below), about one session of work; (3) drop smooth-normal shading as a feature; the prototype stays off.

## 1. How character meshes are stored and lit (what was found)
- **Storage** (pack chunks, `tools/c47_transplant.py` / `c47skin.py`): REVP vertex positions, CAFP faces (quads, then triangles) as INDICES into
  REVP, so faces DO share vertices. XTFP face flags + texture, CVUP per-face-corner UVs (8 floats: UVs are per corner, not per vertex), and the
  skin extension "HEAD" block (LCHE, HPTS bone point ranges, HPVD joint blends, VRMP copies, HPMO pose keys). **There is no normal chunk.**
- **Deform buffer:** 4096 points per mesh (a stack `float[12288]` in the skin code, HitmanDlc 0x0fdb70e0 / range builder 0x0fdb41e0).
- **Lighting:** CPU, per vertex. `0xfd85fa0` (profiler marker "CalcLight" 0xfeec8d8) calls geometry vfunc 0x38c, then builds the polygon records.
  The result is a float RGB per vertex in RenderOpenGL's scratch buffer (stride 0x3c, colour at +0x28). Key 0x120's rasteriser **0xfb788a0**
  draws each vertex with glColor3fv(+0x28), glTexCoord2fv(+0x10) and glVertex3fv(+0) (positions are world-space; the modelview stayed constant
  over every capture, see the stats). It reads only the record's +4 vertex count and +0xc texture.
- **Where the [Light] CharLight modes plug in:** `plugins/c47gfx/src/rast.rs` wraps all 79 rasteriser keys in the device's lookup array
  (+0xa0a); `remap()` rewrites the +0x28 colours of the CPU-lit keys (0x100 family without the lightmap bits 0xC0) before the real rasteriser
  runs. CharSoften > 0 blends each polygon toward its own mean, which caused the facets fixed in cc75652.
- **Not settled:** which function vfunc 0x38c is for the skinned class. The vtables the re-lighting notes listed (0xfeb4050 ...) are actor /
  controller tables, not geometry. The ZLnkObj table holding the draw method at 0xfeca224 gives 0xfde1770 at +0x38c if the table starts at
  0xfec9e40, but that is a clone method, so the start guess is wrong. Without class info the slot cannot be pinned statically. The runtime
  numbers below answer the practical question (are the colours per face?) without it.

## 2. Smooth-normal prototype (`[Light] CharSmooth=1`, `CharSmoothAngle=60`; env C47GFX_CHARSMOOTH=1; default OFF, no ini key written)
`plugins/c47gfx/src/smooth.rs` (+ small hooks in rast.rs, post.rs, lib.rs). Instead of relighting, it **averages the lit colours** of the
faces meeting at a vertex (diffuse light is linear in the normal, so this equals lighting with the averaged normal up to the clamp). Faces
count only if their normal is within CharSmoothAngle (no sqrt: squared cosine test), so creases stay hard. To see all faces of a vertex it
**holds the polygons back** (record + vertices), groups them by position (hash, 1/64 unit), then draws them through the original rasterisers
under the matrices they were captured with. Stats are exported as `c47gfx_rast(910..919)`.

Measured (C3_1 limo start shot, `python tools/c47_faceting_probe.py C3_1 preset,smooth charpoly`, run length of the probe):
| variant | polygons | flushes | vertices | shared positions | shared with differing colours | vertices changed | mean change |
|---|---|---|---|---|---|---|---|
| hold for the whole view (flush before blended keys) | 404,613 | 3,107 | 1,403,375 | 364,991 | 70,787 (19 %) | 61,283 (4.4 %) | 0.165 RGB sum (~14/255 per channel) |
| hold only an unbroken run of opaque CPU-lit polygons | 342,501 | 10,345 | 1,187,747 | 300,244 | 49,464 (16 %) | 27,459 (2.3 %) | 0.146 (~12/255) |
C1_1 street start, run variant: 417,809 polygons, 397,750 shared positions, 83,750 (21 %) differing, 54,385 changed (3.5 %).

Pictures (`tasks/notes/img/` of the charpoly worktree; git-ignored, not in the commit): `charpoly_head_side_by_side.png` (2x crop of 47's head: stock | preset (CharLight 3, soften 0) | smooth |
smooth with CharLight off), full frames `charpoly_stock/preset/smooth.png`, and `charpoly_C1_artifact.png` (C1_1: preset above, smooth below).
- **Look:** the smooth head is very slightly softer in the shading (most visible on the cheek and behind the ear) but has the same polygonal
  skull and jaw outline. Side by side, the gain is hard to see. (The probe frames also differ by limo timing, so a pixel diff is not usable.)
- **Breakage: holding polygons back is NOT safe.** C1_1 shows large grey boxes in the street view and the C3_1 rear window shows the wrong
  content, even with the strict variant (hold only a run of consecutive opaque CPU-lit polygons, flush on any other key). Most likely the engine
  changes GL state (colour mask, depth func or mask) between objects OUTSIDE the rasterisers, e.g. for invisible occluder boxes, so a held
  polygon is drawn under the next object's state. Fixing that needs a flush on every state call (wrap glColorMask / glDepthMask / glDepthFunc
  / glEnable imports) or hooking the per-object draw. Not worth it for this gain. The guard close-up was not taken: none of the probe shots
  has a guard near the camera, and the result above made it moot.
- If smooth shading is ever wanted anyway, the clean route is per-object: wrap the end of the per-object submit (after 0xfd85fa0's polygon
  loop) instead of the rasterisers, so the averaging happens on the object's own vertex array before any polygon is emitted.

## 3. Load-time subdivision feasibility (all characters)
Already built for 47 (`c47_smooth_head.py`): Zorin's modified butterfly (interpolating), quads split first, seam edges kept, per-corner UVs
averaged. New vertices are HPVD joint-blend targets over old head points, so they follow the bone AND every pose key at one point each.
Engine range rules are re-checked in `verify()`, and 47's suit is +330 verts at level 1 or +1192 at level 2 (4032 of 4096 points).
Budget for the others (clean C1_1, `python tools/c47skin.py <level.zip>`):
| mesh | points | render verts | head pose keys |
|---|---|---|---|
| 47 suit (HitmanDress/Hero/Ground) | 2840 | 544 | 14 x 139 |
| Blue Lotus member Ground01 | 1123 | 301 | 7 x 100 (HPMO bone 6: 199, 299, ... 799) |
| Red Dragon member Ground01 | 1495 | 371 | (same structure) |
| civilians RegAsianMale0x Ground01 | 336-354 | 235-245 | |
| LOD meshes Ground02 | 168-176 | 113-123 | |
- **Vertex / index limits:** the 4096-point deform buffer is the only hard limit. Guards use 1100-1500 points, so 2600+ points are free (a full
  level-1 head + limbs pass is ~600). Indices: faces are u16 into REVP, so no limit at these sizes.
- **Bone weights:** none to invent. New vertices are blends of existing points, and the engine computes them after skinning (HPVD), exactly
  as for 47. The NPC head uses the same pose-key layout with a different stride (7 x 100 instead of 14 x 139), so the smoother must read the
  stride from HPMO instead of assuming 139. That is the main code change, plus the region test (faces whose points are all unblended head
  points).
- **UV seams:** handled (UVs are per face corner; a new corner = the average of its edge's corner UVs in that face; positions stay shared).
- **Creases:** the head has none worth keeping, and the region excludes the neck seam. A body/clothes pass (lapels, collars) would need the
  35-degree crease filter from graphics-research section 14. Guns: not worth it (section 14: stock guns are boxes, the handmade-model pipeline
  is the right route).
- **Per-frame CPU cost:** small. Skinning cost scales with points, which are capped at 4096 per mesh anyway. 20 guards at +600 points each
  is ~12k extra blended points per frame on a modern CPU (microseconds). The polygon count rises 1.6-3x on heads, but character polygons are
  ~400k over a whole probe run, i.e. a few thousand per frame. The immediate-mode rasterisers are the only cost that grows, and they are cheap.
- **LODs:** only the near LOD (Ground01) needs it; Ground02 is the distance mesh.
- Prototype: not built here (the tool exists). Generalising it is a session of its own: `c47_smooth_head.py` reads the stride from HPMO and
  runs on every mesh with a head pose block. The static test is `test_smooth_head.py`, extended to an NPC mesh, plus test_feature_load.

## 4. Porting Contracts' models (one line, research only)
The skeletons line up (the same 3ds Max biped, see `re-contracts-animations.md`: Contracts lacks Bip01 and has 2 more fingers per hand, and the
bone-by-bone map already exists for animations). But Contracts' meshes use a different file format and per-vertex bone weights instead of
C47's per-bone point ranges + HPVD blends + HPMO pose keys. So a port is a full mesh converter (re-skinning to C47's point-range model), and the
result could only ship as a converter that runs on the player's own Contracts install (game data cannot be bundled). Not worth it next to
generalising smooth_head.

## Files
- `plugins/c47gfx/src/smooth.rs` (new; default off), small hooks in `rast.rs` (`take` call, `call_orig`, `vbuf` public, ini/env keys,
  stats 910..919, live switch `c47gfx_rast_set(8, v)`), `post.rs` (flush at BeginView and present), `lib.rs` (`mod smooth;`).
- `tools/c47_faceting_probe.py` (from tex-upscale, plus variants smooth / smooth_raw / smoothNN and the stats print).
- Gotcha: the worktree's test install keeps the c47gfx.asi copied at setup; after
  `build_plugins.py`, copy `mod/assets/plugins/c47gfx.asi` to `build/Hitman Codename 47 TEST/scripts/` (the probe's early start loads that copy).

## 5. smooth_head bug: 47's skull vanished in game (found and fixed 2026-12-05)
Report from the coordinator: with `smooth_head = yes`, only a flat neck stub showed above the collar (test_feature_load only checked
"alive, not black"). **Cause:** the engine's joint-blend stage (HPVD) scales its SOURCE points in place. The loop at HitmanDlc 0xfdb4a1f
calls helper 0xfe776c0 (`fld w; fmul [ecx]; fstp [ecx]`, per component) on the target AND then on each source before adding it. Stock data
only blends dedicated points, but the smoother's new vertices use 47's live head points as sources. So every frame each head point was
multiplied by a butterfly weight (0.5, 0.375, -0.0625 ...) and the skull collapsed. The static verify() passed because its simulate()
modelled HPVD without that in-place scaling.
Bisect in game (private C1_1 copies, start view): inserting all new points with the ORIGINAL faces = head gone; 1 new point = fine; every
new point with a single source of weight 1.0 = fine; all sources with negatives dropped, or the 2 largest renormalised = gone.
**Fix** (`tools/c47_smooth_head.py`): after each new group, every source s gets a restore group {target s, own weight 1/w, source DUMMY
weight 0}, so s = (1/w)(w s) + 0. DUMMY is one extra point at the first inserted slot (it stays at 0); weights below 1e-6 (level-2
compositions) are dropped. The level-2 budget is one point smaller (4032 of 4096 still). `simulate()` now models the in-place scaling, so
`verify()` catches the bug: the old smoother now fails it ("old render vertex moved by 23.76"). test_smooth_head.py: PASS (levels 1, 2, limbs).
**In-game test** `tools/tests/test_smooth_head_ingame.py` (new): control / level 1 / level 2 on private level copies. Skin pixels around
47's head in the C1_1 start pictures, plus the C3_1 limo face shot; every picture must keep >= 85 % of the control.
- PASS: level 1 ratios 1.01 1.01 1.00 1.00 1.00 / face 0.99; level 2 1.01 1.00 1.00 1.00 1.01 / face 0.93.
- `--stock` (level 1 without the restore groups, the shipped bug): FAIL, ratios 0.65-0.73 / face 0.08.
- Pictures (git-ignored): `tasks/notes/img/smooth_head_fix_back.png` (back: control | level 1 | level 2 | old bug) and
  `smooth_head_fix_face.png` (C3_1 face crop, same order); all frames are in `tools/test-results/smooth_head_ingame/`.
- Known gap: `g.turn()` does not move the camera in lockstep runs (all 5 C1_1 pictures show his back, in test_feature_load too), so
  "front" is covered only by the C3_1 profile shot.
- Look (owner eyes-on still needed): the skull outline is rounder at both levels. On the face the per-vertex light now follows the limo's
  light/shadow boundary more closely: a darker band across the eye and cheek, and darker patches on the jaw at level 2. The shading follows
  the light rather than a geometry fault (the winding of every split face matches its parent face), but it reads as harsher.
- The same restore groups are needed for the NPC generalisation in section 3.

## 6. Playtest 015: "the world disappeared" (smooth_head face count; found and fixed 2026-12-05)
- Symptom (owner F12 001-005, C3_1 street): the sky, the city backdrop across the river and the harbour wall drawn as flat grey / brown
  blocks. Reproduced headless with the build's C3_1; the clean C3_1 in the same install is fine, a plain re-save is fine, the clean C3_1
  with only `c47_smooth_head.apply` is broken: the cause is the smoother, not the plugins, the texture pack or CharLight.
- Cause: scene header word 1 (`Level.add_ftx_faces`) is the number of face records in XTFP (clean C3_1: 96375 = the sum over its 4246
  blocks). smooth_head appends a whole new face block per mesh (1826 records) and leaves the old one in the pack, but raised the count by
  only (new - old textured faces) = 654. C3_1 (4 meshes) was 4688 short, every smoothed level 2344-5860 short; the engine then left the
  objects at the end of the list untextured. Fix: add `len(ordered)` (all appended records), as c47_transplant / c47_glb already do.
- The same shortfall is the likely cause of the "characters completely white or black" report (characters late in the list); not
  reproduced separately.
- Tests: `tools/tests/test_level_face_count.py` (static, 5 s: header >= XTFP records in every pack of the TEST install; `--stock` = C3_1 with
  the old rule, FAIL) and `tools/tests/test_world_textures.py` (headless C3_1 street, built vs clean: flat 8x8 blocks in the backdrop
  area, flat 16x16 blocks over the frame, 47's luminance not pure black / white; broken 49 % / 16 % vs clean 17 % / 5 %).
- Found on the way, not fixed: the built `C1_1_Laptop` / `C4_1_Laptop` packs have header word 1 far ABOVE their XTFP records (263325 /
  262144 vs 13905 / 19546; equal in the clean install). Some other build step writes it; laptop screens work, so it is only a note.
- Joke variant `squid_head` (features.ini, default no, not for release): `tools/c47_squid_head.py` writes a light-blue Hitman_Head_01.png
  (face, scalp, ears, hands; eyes and barcode kept) into scripts/textures and turns TextureReplace on; the smooth head is unchanged.
