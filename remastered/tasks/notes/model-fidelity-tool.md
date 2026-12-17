# Character model fidelity: stage 1 + 2 tools (2026-12-02, branch graphics; offline only, NO game run yet)

Follows `tasks/notes/re-model-fidelity.md` (branch re-objectives). Two tools and one build feature:
- `tools/c47skin.py`: parser / writer of the skinned-character extension block ("HEAD" chunk) with a byte-identical round trip.
  `python tools/c47skin.py --all` checks every pack of the clean install: **342 blocks in 22 packs, 0 failures**;
  `python tools/c47skin.py LEVEL.zip [--dump NAME]` lists / dumps. Test: `tools/tests/test_skin_roundtrip.py` (static; `--stock` fails).
  (Other "HEAD" blocks exist on doors / vehicles with different sub-chunks; the tool only models blocks that have LCHE+HPTS+HPVD+VRMP.)
- `tools/c47_smooth_head.py`: head-only subdivision of 47's bald head, `python tools/c47_smooth_head.py LEVEL.zip OUT.zip` (or `--check`).
- Build feature `smooth_head` (features.ini, **default no**), wired in `build_mod.patch_level` (all levels; skips meshes without 47's head record).
  Test: `tools/tests/test_smooth_head.py` (static, ~11 s): 10 levels hold his head, 29 meshes smoothed (+9570 vertices in all), 0 problems.

## Corrections to the stage-0 note (found while writing the parser; engine facts, HitmanDlc 0x0fdb70e0 / 0x0fdb4520 / 0x0fdb41e0)
- **HPMO is a pose-blend, not facial morphs.** Its first record is bone 6 (Head) with 14 entries of {A start, A count 139, B start, B count, ...}:
  the head bone's point range 251..2196 is 14 *key shapes* of 139 head points each (251 + 139 k), the neck ring has 3 key shapes (170, 197, 224
  x 27 points). Each frame the live points (251..389, neck 170..196) become the weighted sum of the key shapes, weights from the bone's
  orientation (dot terms of its matrix); entries 0..2 carry neck points. Other records (bones 9, 10, 16, 22, 26: elbows / knees) do the same
  for two keys each. Consequence: you cannot just add points to the head: every point added to the blended block costs 14 points.
- **HPVD** = post-transform joint blends: `target = w0 * target + sum(w_i * source_i)`; groups are (index, f32 weight) pairs, first pair = target
  and its own weight, bit 31 of a source index = last of the group, bit 30 = last group (47: 173 groups; the list has no sentinel).
- **VRMP** = (destination, source) float offsets (x3), applied last. The engine's range builder (0x0fdb41e0) marks every render slot, every
  HPVD index and every VRMP SOURCE and requires the marked points of each bone range to be ONE interval (else it INT3s with a debug break at
  ZLnkObj.cpp lines 0x2dc / 0x2f5 / 0x2ff). Only that interval of each bone is bone-transformed. `engine_check()` in the smoother ports it.
- 4096 points is the deform buffer (stack `float[12288]`).
- Face order in the mesh: triangles first, then quads (47: untextured faces sit at 14, 15 and 1138, 1139); UV records exist only for textured faces
  (8 floats: 4 corners, a triangle's 4th is 0,0). 47's body: 1138 tris + 34 quads, all flag 0x20 except 4.
- HPRE holds no point indices (parent bone, limits, name): safe.

## How the smoother works (and why)
- New head vertices are **HPVD targets**: the engine computes them after the bone transforms as a weighted sum (weights sum to 1, own weight 0)
  of old head points, so they follow the head bone AND all 14 pose keys at the cost of one point each; the old vertices are not touched.
- New points are inserted as extra render slots right after key block 0 (index 390..), so they sit inside the head's contiguous marked
  interval. Every later point index shifts up by m: HPTS ends, HPVD, VRMP (x3), HPMO A/B starts, face indices, LCHE (+m points, +m render).
- Surface: faces whose vertices are all unblended head points (193 faces, 131 vertices on 47: 171 triangles + 22 quads, quads cut into two
  triangles first). An edge splits only if every face on it is in that set (so the 13 seam edges to the neck stay: faces beside them are refined
  with 1 or 2 split edges, no cracks); new positions by Zorin's modified butterfly (interpolating: old vertices stay exactly), 4-point rule on
  open rims, midpoint fallback. +330 vertices, 1172 -> 1826 faces on C1_1 (butterfly 234, boundary 28, midpoint 68 edges).
- UVs: per face corner, so a new corner = the average of its edge's two corner UVs of that face.
- Output is appended (REVP, CAFP, XTFP, CVUP, CXEP) like c47_transplant; the object headers are re-pointed; the old data stays unused (+140 KB
  per pack). A second run changes nothing (the head record no longer has the 139-stride block layout).
- `verify()` (run by apply(..., verify_too=True) and the test): engine range rules, every old render vertex unchanged after HPVD / VRMP at rest
  (worst error 0.0), new vertices equal their blends (1e-6), every new boundary segment lies on an old boundary edge (no cracks / T-junctions).
- A wireframe check (scratch, outside the repo) shows the cranium outline visibly rounder; the face/ear region is refined the same way.

## Risks that only the game can settle (all queued below)
1. `w0 = 0` as the own weight of a new target relies on the engine multiplying the old value by it (0x0fe776c0 is an FPU helper): if it
   instead replaces / ignores it the new points would still be the right sum, so low risk.
   **SETTLED 2026-12-05 (branch charpoly, tasks/notes/char-poly.md section 5): 0x0fe776c0 scales IN PLACE, and the HPVD loop (0xfdb4a1f)
   calls it on every SOURCE too. The first in-game run lost 47's whole skull (the live head points used as sources were multiplied by the
   butterfly weights every frame). Fixed with restore groups; simulate() now models it, and test_smooth_head_ingame.py checks the head pixels.**
2. The extension chunk was appended to CXEP (the engine reads it by header offset): c47_transplant never grew CXEP.
3. Hit detection / ragdoll: bone ranges (+m points) shift but HPRE is untouched. Headshot hit boxes are separate objects (not checked).
4. Face texture mapping on split quads (UV averaged: very slight bilinear vs linear difference on non-planar quads).
5. Two objects (HitmanDress/.../Hero/Ground and Characters/Hero/Ground) each got their own appended copy: both use the same HEAD block but
   different mesh arrays in the pack; smooth_head processes each (mesh key = header words 6..12, 14).

## Tests to run when game slots are free (queued)
1. Build with `smooth_head = yes`, load C1_1 headless (existing level-load test), step 300 frames: no crash / INT3 (the range builder is
   the first thing that would object), 47 animates (walk clip), ragdoll after a kill (test_ragdoll if present), face poses (the 14 keys:
   turn his head with the camera and look for cracks at the neck seam).
2. Headless screenshots, 4 sides + a close-up, stock vs smoothed (tools/re/headless.py shot) of 47 in the suit on C1_1: compare the skull
   outline and check for cracks / dimples; send both sets to the coordinator.
3. Repeat on one level per chapter (10 levels have the head record; C0, C2 were skipped by the head-record test: look at why on a game slot).
4. Frame time / point count: 3170 of 4096 points on the suit mesh; confirm other outfits (disguises) are untouched.
5. Static: `python tools/tests/test_skin_roundtrip.py`, `python tools/tests/test_smooth_head.py` (both pass now, instant).

## Not done (stage 3+)
Whole-body subdivision (joint blends for new vertices, 4096-point cap), the head texture redraw (cheap and probably the biggest visible win:
the shading is painted into the texture), a second subdivision level for the head (about 1100 new vertices; fits under 4096).

## Follow-up 2026-12-02: second level, head texture export, hands / feet (all static; nothing run in game)
1. **Second subdivision level** (`smooth_head_2 = yes` in features.ini, or `c47_smooth_head.py ... --levels 2`): level 2 runs on the level-1 faces;
   its stencils are composed back to the ORIGINAL points (so every new vertex is still one HPVD group over old head points), and the number of
   edges it splits is limited by the deform buffer: `4096 - 64 spare - points - level-1 vertices` (the longest edges first; faces next to an
   unsplit edge are refined with 1 or 2 splits, no cracks). On the suit mesh: +1192 vertices, 1172 -> 3512 faces, 2840 -> 4032 points (cap 4096).
   Safety: a mesh whose level 1 alone would pass the cap is left unchanged (logged); level 2 only takes what fits. verify() now checks the topology
   exactly: every old edge must be kept or replaced by a chain of new vertices whose segments carry the same face count (a T-junction or crack
   shows as a mismatch); `test_smooth_head.py` runs level 1, level 2, and both with limbs.
2. **Head texture** (`tools/c47_head_textures.py [LEVEL.zip] [OUTDIR]`, default C1_1 -> mod/assets/textures_src, git-ignored): decodes the pack's
   palette texture (`PALN` chunk: header {id, h, w, 9, flags, random, name}, mip levels as {size, 8-bit indices} down to 1 texel, then
   {colour count, count x RGBA}) of the faces that smooth_head subdivides: `Hitman_Head_01` (256x256, texture id 976 in C1_1; the 193 head
   faces use it alone), writes `<name>.png` (upscaler INPUT) and `<name>_uv.png` (4x, UV triangles in red; the atlas holds face, ears, teeth,
   the scalp as a flat strip along the top, and the hand at the lower left). The owner's 4x upscale `mod/assets/textures/Hitman_Head_01.png`
   (1024x1024) already exists and matches the aspect. Subdivision does not change the UV layout (new corners = average of the edge's UVs), so a
   repainted / upscaled head texture applies to the smoothed head unchanged. `tools/tests/test_head_textures.py` (static; 10 levels).
   Note the jacket texture `Hitman_Openjacket` (id 977) is the other 47 texture; the same tool exports any texture id on request.
3. **Hands / feet** (`smooth_limbs = yes`, needs smooth_head; `apply(..., limbs=True)`): the hand, finger, foot and toe render vertices are VRMP
   copies of per-bone source points (252 copy slots on the suit: LHand 10, fingers 25, feet ~15 each ...), so a stencil there is a blend of the
   SOURCE points (the copy happens after the blend stage; the weights only depend on the topology, positions are bone-local and are not used
   except for ordering). New vertices are still HPVD targets placed after block 0 in the head's contiguous interval; their sources are the limb
   source points, which are already marked, so the engine's range rules hold (checked). Region = faces whose vertices are all copies of those
   bones' points and not joint-blended (the wrist / ankle seam stays unsplit). Level 1 + limbs on the suit: +564 vertices (330 head + 234 limbs),
   1172 -> 2294 faces, 3404 points. The stored rest value of each new point is what the blend stage gives (so rest positions are consistent).
   Caveats: a hand is only 35 render vertices (boxy fingers): butterfly rounds them but the low base limits the gain; shoes are the foot+toe
   copies only (the calf is not touched); the texture atlas for hands is the same head texture (lower-left).

### Tests to run when game slots are free (additions)
- smooth_head level 2 and limbs: same headless checks as before (no INT3 at load, walk, ragdoll, 4-side screenshots) with `smooth_head_2 = yes`,
  then with `smooth_limbs = yes`; compare hands / shoes silhouettes close up (first person weapon hands are separate geometry: check they are
  unchanged), and frame time (point count 4032 of 4096).
- Texture: with the owner's 4x head texture (TextureReplace=1) vs original on the smoothed head: look for UV seams along the scalp strip.
- Static, now: `python tools/tests/test_smooth_head.py` (47 s, passes), `test_head_textures.py`, `test_skin_roundtrip.py`.
