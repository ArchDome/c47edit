# Graphics research: roadmap status, unused hook points, next five features

2026-12-02. Read-only research plus design (no game was run, nothing was patched). Sources: `tasks/SPEC_GRAPHICS.md`,
`tasks/notes/graphics.md`, `tasks/SPEC_BEST_OF_IOI.md`, FIXES.md, the local decompile
(`J:\Tools\ghidra_projects\decomp\RenderOpenGL.dll.c`, `HitmanDlc.dlc.c`; stays local, nothing copied).
Evidence tags: **[seen]** = read in the decompile today, **[spec]** = from SPEC_GRAPHICS (earlier sessions), **[guess]** = inference,
not verified. Addresses are the decompile's preferred bases (RenderOpenGL 0x0fb70000, HitmanDlc 0x0fc..).

## 1. Roadmap items: where each stands

Legend for owner decisions: **OD** = the owner has to look at it / decide. Effort S = a session, M = a few sessions, L = engine project.

### 1.1 Post effects (c47gfx `post.rs`)
| Item | Known | Left | Cheapest next step | Payoff / risk | Owner decision |
|---|---|---|---|---|---|
| Bloom | Done (FBO, 1/4 size, threshold 50, strength 60); test_post_bloom | Tuning on real levels (neon HK, sky); HDR-ish threshold curve; lens dirt (no) | Playtest screenshots of C1_2/C1_4/C2 with 3 strengths | High / low | OD: default strength; whether the playtest build turns it on |
| FXAA | Done (edges x0.70) | SMAA for crisper edges; foliage/alpha-tested edges still shimmer | Add the sharpen pass after FXAA (FXAA softens) rather than SMAA first | Med-high / low | OD: FXAA vs "sharp" look |
| SSAO | Done (depth-only normals, half res, blur); banding on flat walls; main view only | Normal reconstruction from 3 depth taps instead of 1 (kills banding); scope PiP gets no AO; 16-bit depth bands | Better normals (S). Ask for 24-bit depth in pixel format (see 1.4) | High / low-med | OD: strength (looks "dirty" if too strong) |
| Colour grade (LUT) | Done: built-in K&L grade or BMP LUT strip | A hand-made per-level LUT (HK = teal/orange, Colombia = warm); grade per level via the level name c47menu already knows | Ship 2-3 LUT presets, switchable in Options > Graphics | High / low | **OD: the look** (this is taste; needs the owner's eyes) |
| Film grain | Done | Grain strength by luminance (heavier in shadows) | Trivial shader tweak | Low-med / none | OD: K&L2 handheld grain? |
| Sharpen | Not done (K&L2 has "Sharpen", reg `SharpGraphics` [spec]) | 20-line CAS / unsharp pass at the end of the chain | Add to composite after FXAA | Med / none | None |
| Vignette | Not done | Trivial in composite | Same pass | Low / none | None |
| DOF, depth fog, height fog | Not done; depth + projection already available at the hook | Depth fog = tint by linear depth (the engine's own fog is linear GL fog, [spec] 0xfb728e0, so mostly grey); sun glow; DOF needs focus distance (crosshair depth read back = 1 `glReadPixels` of 1 px, or use the aim ray c47menu already has) | Depth-tinted atmospheric haze, kept very light | Med / low | OD: whether DOF belongs in a stealth game (probably only cutscenes / scope) |
| Presets + UI | Switches exist in c47gfx.ini only (one in Options > Graphics screen planned [spec]) | "Original / Modern / Custom" row; Modern = grade+bloom+FXAA+SSAO+sharpen at tested values | Write the preset table + the row | High (visibility; players never edit ini) / low | **OD: what "Modern" contains by default** |

### 1.2 Texture variety / texture quality
- Known: textures are capped at 256 (512 high for the flag `param_2 & 4`) in the upload function 0xfb83700 **[seen]**: the test is
  `0x100 < width || ((flags&4) && 0x200 < height) || (!(flags&4) && 0x100 < height)`; failing textures are replaced by a 2x2 dummy and a
  log line is written. Upload formats **[seen]**: `glTexImage2D` internal 0x80e5 (COLOR_INDEX8_EXT, palettised, via `glColorTableEXT`,
  0xfb83xxx lines ~4750-4880), 0x1908 (RGBA); DXT via `glCompressedTexImage2DARB`; a separate lightmap loader (`Pack_LGT`, "Loaded x Mb in n
  LGT textures", ~0xfb8xxxx). Filtering set per texture by `glTexParameteri`. Uploads run in the hidden share context (when
  SysInterface+0x38f1 is set).
- Left: lifting the cap is a data question, not a code one: the stock packs contain no larger textures. The cap only matters for
  **replacement** textures. The replacement hook also has to survive the three formats and the per-texture memory budget
  (`Loaded ... Mb` counters).
- "Vary repeating textures" (FIXES.md:176): options are (a) detail overlay in the multitexture chain (unit 1 is the lightmap; a third
  unit is not used: `GL_MAX_TEXTURE_UNITS` is read at 0xfb71xxx into DAT_0fba2674 and the draw code only handles two **[seen, partial]**), (b)
  world-position **macro-variation in the post layer** (reconstruct world position from depth + camera, multiply a low-frequency noise
  into the colour of large flat surfaces; cheap but it also hits characters unless masked, so it needs a depth/hero mask), (c) per-level
  retexturing in the data (art, not code).
- Cheapest next step: a one-texture experiment: raise the 0x100 compare constants, drop a 512x512 RGBA replacement for one wall/floor
  texture, look at it (needs a game slot, not now). Payoff high for floors and close-ups, **risk medium** (memory budget, palettised
  and DXT paths assume <=256; mip chain code loops on `param_9`). Replacement art is the long pole (L).
- **OD:** are AI upscales of game textures acceptable for the owner's release path (spec rule 2: local only, never online)? Which
  surfaces first? The "macro-variation" trick would need the owner's eye to decide whether it looks good or smeary.

### 1.3 Water
- Known **[spec]**: no water shader; "mirror"/"refrac" are fake environment-style draw modes (materials flagged in ZEdit,
  HitmanDlc strings "refrac"/"shadow" near 0xfd58dxx **[seen]**). BM/K&L use `Reflection`/`Refraction` patches and EMBM water.
- Left: nothing started. Real options: (1) post-layer screen-space reflection of the sky/lights on a water plane (needs the level's
  water height; per level, hand-fed), (2) animated normal-style UV distortion on the existing fake mode (needs the draw-mode hook, see 2.1),
  (3) leave water alone and make the existing mirror/refrac modes sharper via texture replacement.
- Cheapest next step: find which levels have visible water at all (HK harbour C1_x, C3 pool): a list + screenshots. Payoff low-med
  (few surfaces), risk high for the scene-shader routes. **OD:** is water worth it, or is the harbour at HK/the pool the only target?

### 1.4 Lighting / shadows

> **CORRECTED 2026-12-02 (see section 12 and `tasks/notes/re-lighting.md` on branch re-objectives):** the statements below that say there is no lightmap, no multitexture, no second texture-coordinate set and no per-vertex colour hold ONLY for the DrawGeom path (0xfb76590). The main draw path is 79 immediate-mode polygon rasterisers keyed by the face flags; lightmaps (Pack.LGT), multitexture and per-vertex colours exist, lights are level objects, characters are vertex-lit on the CPU (CalcLight, vfunc 0x38c) and shadows are CPU silhouettes (ZOutlineObj). Ghidra missed the GL calls made through register-held pointers.
- Known **[seen]**: no `glLight*` anywhere in RenderOpenGL (grep of the call counts: no glNormal, no glLight). State changes go through
  one cache + re-apply function (0xfb72640, restores blend, depth, texture env, per-unit state; also called after a context change).
  Geometry submission (0xfb76590 `DrawGeom`) sets white vertex colours (0x3f7f0000 floats) and draws `glDrawElements(GL_TRIANGLES / GL_QUADS)`
  from a vertex array with `glTexCoordPointer`: here lighting comes only from textures x lightmap (2nd unit). The branch needs flag
  `0x200000` of the object; a `0x4000000` flag is accepted but not drawn here: **how the other (probably character / lit-vertex)
  geometry is submitted is still unresolved: the decompile has no second `glVertexPointer` site, so these objects may be drawn by code
  Ghidra did not turn into a function. This is the key unknown for any scene shader.** (`glDrawElements` has exactly 2 sites;
  `glVertexPointer` 1; `glBegin` sites are all 2D/HUD ortho code.)
- Shadows **[seen]**: the engine builds shadow outlines on the CPU (HitmanDlc `ZOutline` source file, "WARNING: %s casts shadows but has no
  ..." at 0xfd78270 area, profiling markers "Shadow2"/"Shadow3" near 0xfd8d260) and draws them with the "shadow" draw mode. Option
  `ShadowDetail` 0/1/2 (none / 47 / everyone). No shadow maps, no stencil in the pixel format ([spec] 0xfb71ff0).
- Left: (a) soft shadows: blur or feather the shadow texture (S, if the shadow draw-mode texture is found), (b) real shadow maps (L:
  needs the per-pixel scene path, 2.1), (c) light list for dynamic lights (HitmanDlc has only 2 "ZLight" mentions **[seen]**; muzzle
  flash / lamps are probably vertex colour or sprite tricks).
- Cheapest next step: in a game slot, trace which texture / blend the "shadow" mode binds (c47gfx `trace.rs` exists for that), then
  try `GL_LINEAR` + a blurred copy. Payoff med, risk low-med. **OD:** shadow style (soft blob vs real); real shadows are a project.

### 1.5 Destructibility ideas (SPEC_BEST_OF_IOI item 6/4.2: pillar chipping, shootable lights)
- Known: broken glass pieces are quasi-rigid bodies (FIXES.md:1213-1221); `bullethole` draw mode exists **[spec/seen]**; the engine
  has cloth (`CCloth2`, `ConstrainedParticleSystem`) and a fluid particle counter (HitmanDlc ~0xfe4xxxx) **[seen]**. These are physics /
  scripting, not renderer work.
- Left: the visual half is cheap once the logic exists: shot-out lamp = swap the lamp's material to its "off" lightmap/colour,
  chipped plaster = spawn existing debris objects + a decal. All logic (HitmanDlc / scripts / hit events) is another session's area.
- Cheapest next step: a design note listing which object classes have a "damaged" geometry variant in the packs. Payoff high (feel),
  effort M-L, risk med; not a graphics-pipeline task. **OD:** which level to prototype in (suggest C1_2 restaurant).

## 2. Hook points in the render path not used yet

What c47gfx uses today: present (`call [glFinish]` at 0xfb74902), BeginView slot 0x30 (0xfb98a40), the first `glFrustum`, trilinear (0xfb83214).
c47menu: the `SwapBuffers` IAT, a camera hook, anisotropy.

| Hook | Where | What it gives | Cost / risk |
|---|---|---|---|
| **State re-apply / state cache** 0xfb72640 and cache variables `DAT_0fbbd5c8..0fbbd6a8` (blend src/dst, alpha test 0xbc0, depth test 0xb71 / func / mask, per-unit enable, bound texture `+0x24`, env mode, wrap) **[seen]** | the engine caches GL state and re-applies it after context switches; every draw mode ends up as writes to these cells | A single table that says which "mode" (additive, alpha-test, opaque lightmapped...) is active at each draw; basis for "alpha-to-coverage on foliage", sharper alpha-test, per-mode post masks | Low risk if read-only (like trace.rs); writes need care |
| **DrawGeom 0xfb76590 / InitDrawGeom ~0xfb76400** **[seen]** | the geometry submit for flagged objects: matrix setup (`glMultMatrixf` is called here, the camera object had none), `glDrawElements` | Per-object hook: object pointer (+0x68 texture rec, +0x60 colour) is in hand: object-level masks (hero / props), a stencil-less hero mask by drawing the hero twice, per-object texture swap | Medium; hot path |
| **Texture upload 0xfb83700** **[seen]** | signature `(this, texrec*, flags, w, h, ?, pixels, palette?, name?, mip, ?, limit)`; the size cap, the MiniFont flag, palettised vs RGBA vs DXT, `wglMakeCurrent(share DC/RC)` | Texture-replacement hook keyed by pixel hash or by the name string (param 8 is the name, used by the MiniFont compare) | Medium; on a worker/share context; the replacement must be the right format |
| **Texture record lookup 0xfb82aa0** **[seen]** | index to record (GL name at +0x24) | Maps engine texture ids to GL names: lets c47gfx identify "this texture is the shadow / the skybox" at draw time | Low |
| Pixel format 0xfb71ff0 [spec] | choose 24-bit depth, 8-bit stencil; add MSAA via `wglChoosePixelFormatARB` (dummy context first) | Removes depth banding for SSAO, enables MSAA, opens stencil (shadow volumes, hero mask) | Medium: window gets recreated on size switches |
| glFogf / glFogfv sites (0xfb728e0, 0xfb73xxx 3 sites each) **[seen]** | fog colour/near/far per frame | Engine-fog-aware depth haze; the post layer could **read** the same fog colour to blend consistently; a light "height fog" | Low |
| `glClearColor` / `glClear` (2 sites, ~0xfb73xxx) | sky / background clear | Tint the sky clear; show a gradient behind the skybox | Low |
| **BeginScene 0xfb73210 / EndScene 0xfb73290** [spec] | start / end of the window context; VAR/NV fence setup | Per-frame setup (clear cached targets); a safe place for non-draw GL | Low |
| `glReadPixels` sites ~0xfb7xxxx (line 1482, 1623 of the file) **[seen]** | the engine's own back-buffer reads (screenshots / save thumbnails / mirror?) | Useful to know: saves thumbnail path; do not break it | n/a |
| Particles / decals | No particle code in RenderOpenGL at all (0 hits); `GeomParticle` (0xfe37f60) and `RegParticle` (0xfe45e20) are HitmanDlc **objects**; `bullethole` is a draw mode. **[seen]** | Sprite / smoke / spark rendering is ordinary quads through the same state cache (modes `trans`, `pointmul`...), so no special hook: a "bigger / softer particles" tweak is a draw-mode tweak | Unknown; needs a trace session |
| Vsync `wglSwapIntervalEXT` (0xfb71c40.. ext init) **[seen]** | the only swap control | Frame-cap / adaptive sync option | Low |
| Mip / sampler: `glTexParameteri` sites (13), per-unit wrap in 0xfb72640 | filtering, anisotropy | Already used (trilinear, 16x); LOD bias for sharper textures (negative bias on the ratio of the HUD/overlays) | Low |

No GLSL scene path: nothing in RenderOpenGL touches `glUseProgram` (entry points are loaded by c47gfx itself), and no `glNormal` is
sent, so **per-pixel lighting needs normals from somewhere else** (geometry data at upload: the vertex arrays at +0x19 / +0x22 offsets of
the draw object are positions / UVs; normals would have to be derived from face data).

Things that make a modern-looking jump cheaply, by hook: the post layer is already the cheap route (grade, bloom, AO, FXAA).
What is left on the cheap list: **24-bit depth** (better AO, enables depth haze and DOF), **sharpen**, **MSAA through the pixel format**,
**fog-matched haze / sun glow**, **per-level LUTs**.

## 3. Top 5 next features, ranked by payoff per effort

1. **Presets, sharpen, vignette, per-level LUTs and the "Original / Modern / Custom" Graphics row (S, low risk).** The effects exist but
   are all default-off and invisible to players. Add a sharpen pass (CAS-style, after FXAA), a mild vignette, three authored LUT
   presets chosen by level name (c47menu already derives it; c47gfx would read it from the same object-name trick or from an exported
   static), and the Options > Graphics row with Modern = {grade, bloom, FXAA, SSAO, sharpen} at the values judged best on playtest
   screenshots. Test: extend the post tests (one frozen frame, effect on/off, `--stock` FAIL). Owner decision: the look of "Modern".
   This turns four finished features into a visible release feature and is the cheapest step with the biggest first impression.
2. **24-bit depth + stencil pixel format, then better SSAO normals (S-M, low-med risk).** Change the format chooser at 0xfb71ff0 to ask
   for 24-bit depth and 8-bit stencil when available (log which format was chosen; keep the engine default as a fallback). Then
   reconstruct SSAO normals from three depth taps to remove the wall banding, and use the larger depth range for depth haze (fog colour
   read from the engine's `glFogfv` state). Opens the door to MSAA (item 4) and a stencil hero mask. Risk: the format is picked once at
   window creation and re-picked on size changes, so test windowed / fullscreen / resolution switch (c47gfx has resolution tests).
3. **Texture replacement hook + one proof texture (M code, L art).** In the share-context upload 0xfb83700, key on the texture name
   (param 8) or a hash of the pixels, look for `Textures\<name>.dds|png` next to the game, upload that (lifting the 256 compare to
   1024 for the replaced path only, expanded mips), fall back to the original on any error. Prove it on one wall and one floor
   texture, with a log of uploads (so the owner can see what is being loaded and the hook can be debugged without game slots). This is the
   highest payoff for close-ups and the prerequisite of everything texture-variety-related; keep it default off ("Original" = no folder).
   Risks: palettised/DXT assumptions and memory counters; owner decision on AI upscales and licensing.
4. **MSAA (a): WGL_ARB_pixel_format multisample, with alpha-to-coverage for alpha-tested foliage (M, medium risk).** Depends on item 2's
   format work. It gives the real anti-aliasing the GL path never had (FXAA is the substitute). Check the dummy-window dance, the window
   recreation on resolution change, and the post layer's FBO resolve (blit the multisampled back buffer into the FBO texture before
   AO). Keep FXAA available for low-end. Payoff medium-high on edges, thin geometry and fences; risk: driver behaviour with the
   engine's share context (`wglShareLists`).
5. **Soft shadows and a draw-mode trace (S-M).** Use `trace.rs` to record, per frame, which textures / blend factors the "shadow"
   draw mode and the "mirror"/"refrac" modes bind (via the state-cache cells in 1.4 and the texture record +0x24 name), then feather the
   shadow texture (blur + linear filter) and/or darken-by-distance. This is the cheapest real lighting improvement, it also produces the
   missing map of the engine's draw modes (needed for any later per-pixel path, water, or particle tweaks), and it never touches the
   scene code beyond the existing trace points. Risk low-med: only if the shadow texture can be isolated; otherwise fall back to
   post-layer contact shadows (SSAO with a smaller radius, masked by the ground).

Not ranked (projects, not features): per-pixel lighting (needs the unresolved geometry submit path of 1.4 and normals), real shadow maps,
planar / screen-space reflections, rain (post-layer rain = S-M, a good *Hong Kong* add-on after item 1), true destructibility (scripts +
physics, not the renderer).

## 4. Owner decisions needed (short list)
1. What "Modern" means (grade look, bloom/AO strengths); per-level LUTs or one look.
2. AI texture upscales: allowed for the local/release builds? first surfaces?
3. DOF at all (stealth game) or only for the scope/cutscenes?
4. Is water worth any effort (which levels)?
5. Shadow style: softened blob (cheap) vs real shadow maps (project).
6. Which destructibility prototype level (suggest C1_2) and whether it belongs to graphics or the gameplay sessions.

## 5. Open questions the decompile did not settle
- How lit character / vertex-coloured geometry is submitted (no second vertex array site in RenderOpenGL; `glVertexPointer` appears once).
- Whether unit 2 (third texture) is usable (GL_MAX_TEXTURE_UNITS is read but the draw paths look two-unit).
- Where the "shadow" draw mode's texture is bound (needs a runtime trace).
- Which `DAT_0fbbd5d*` cell is which blend preset (needs a trace of the cache writes).

---

# Follow-up 2026-12-02 (after the owner's decisions)

## 6. Status of the five features (all on branch `graphics`, one commit each, each with a test written, NONE RUN: no game slots yet)
1. Modern preset: sharpen, vignette, per-chapter grade, Original / Modern / Custom row (`post.rs`, `modern.rs`, `options.rs`; `test_post_modern.py`).
2. Better pixel format (`pixfmt.rs`, `[Render] BetterDepth=1`; `test_pixfmt.py`).
3. Texture replacement (`texrep.rs`, `png.rs`, `tools/c47_textures.py`, feature `hd_textures`; `test_texrep.py`). The owner's upscales:
   `J:\GameDev\C47\source-art\textures\upscaled` (Upscayl 4x outputs, about 1100 PNGs, 168 MB, some in `C1_4`, `C3_1` sub-folders);
   815 distinct names gathered into `mod/assets/textures/` (git-ignored).
4. MSAA (`pixfmt.rs`, `[Render] MSAA=2|4|8`; `test_msaa.py`).
5. Soft shadows, steps 1 and 2: `[Render] SoftTextures=` (blur by texture name) and `[Post] AOContact` (`test_soft_shadows.py`). Stopped there as asked:
   the engine's shadow texture name is not known yet, so the first game slot is: `TextureLog=1`, read `c47gfx_textures.log`, put the
   name in `SoftTextures=`, take F12-style before / after shots, send them. Stencil projected shadows are not started.

Things that need a game slot first (in this order): `test_texrep` (it also shows the engine's real texture name format), `test_pixfmt`,
`test_msaa`, `test_post_modern`, `test_options_pages`, `test_soft_shadows`, `tools/re/probe_glcount.py`.

## 7. How are lit characters drawn? (the open unknown from section 5): partly answered, probe ready

> **CORRECTED 2026-12-02 (see section 12 and `tasks/notes/re-lighting.md` on branch re-objectives):** the statements below that say there is no lightmap, no multitexture, no second texture-coordinate set and no per-vertex colour hold ONLY for the DrawGeom path (0xfb76590). The main draw path is 79 immediate-mode polygon rasterisers keyed by the face flags; lightmaps (Pack.LGT), multitexture and per-vertex colours exist, lights are level objects, characters are vertex-lit on the CPU (CalcLight, vfunc 0x38c) and shadows are CPU silhouettes (ZOutlineObj). Ghidra missed the GL calls made through register-held pointers.
What is established (decompile + disassembly of `RenderOpenGL.dll`, 2026-12-02):
- ALL 3D geometry submission is in RenderOpenGL: `glDrawElements` has exactly two call sites, both in `DrawGeom` 0xfb76590 (device vtable slot
  0x13c; `InitDrawGeom` 0xfb76270 = slot 0x134 sets matrices / state, 0xfb76550 = slot 0x138 undoes it). No other DLL (HitmanDlc,
  EngineData, system, Globals, hitman.exe) calls any GL draw function. `glBegin` / `glVertex3f` are only in the 2D / HUD functions
  (0xfb75300, 0xfb75a10, 0xfb75f20: they all load `glOrtho`). There is no `glNormalPointer`, `glNormal` or `glLight` anywhere.
- `DrawGeom` first reads the geometry object's flags (`[obj+0x40]->vfunc 0x14`) and returns unless flag 0x200000 or 0x4000000 is set; the
  draw block itself needs 0x200000 and a vertex array. It builds a WHITE colour array (floats 0.996) for all its vertices, binds ONE
  texture (record +0x24 of the texture at obj+0xaf4), enables the vertex, colour and texture-coordinate arrays and draws triangles (mode 4)
  and quads (mode 7) from index lists it converts to 16-bit. So the geometry this function draws is lit by the texture alone: no
  per-vertex lighting and no lightmap unit.
- Therefore one of two things is true, and the probe decides: (a) `DrawGeom` is a debug / "show geometry" path (its profiling markers are
  gated by the console var `ip_debug`, +0xa75, like the other debug code) and the shipped scene is drawn by code that the decompile
  keeps as `thiscall` virtual methods of the geom classes (vtable 0xfb9f600, 0xfb8d360 and the 0xfb9axxx / 0xfb9bxxx group) in a form we did
  not match, or (b) the scene IS drawn here and the lightmap / vertex-light passes (multitexture: the `glActiveTextureARB` pointer
  0xfbbd6a8) happen in sibling draw routines.
- Hypothesis for lit characters (NOT verified): characters are drawn with a per-object colour (`glColor4ub` from object +0x18, cached in
  `DAT_0fbbd5d9`) modulated with the texture, i.e. flat CPU lighting per mesh, which is also how Hitman 1 characters look.
How to settle it with one game slot: `python tools/re/probe_glcount.py` (new: `plugins/c47gfx/src/glcount.rs`, env C47GFX_GLCOUNT=1; counting
wrappers on RenderOpenGL's GL imports, read per frame). Read the counters in a level with guards in view: draw calls and index counts (is
`DrawGeom` the only path?), glBegin calls in 3D (should be 0), colour array enabled / disabled counts, distinct `glColor4ub` values (many
distinct values = per-object lighting colours), distinct textures. If glDrawElements counts are in the hundreds per frame, answer (b)
holds and the colours tell how characters are lit.
Consequence for a per-pixel scene shader: with no normals in any stream and one white colour array, a GLSL scene path would have to derive
normals from face data at geometry upload; that is a real project (item 11 stays "L, high risk"). What IS cheap whatever the answer: a
GLSL replacement of the fixed-function texture environment per draw call (every call goes through one function), e.g. for fog tint, a rim
light or a hero highlight.

## 8. Destructibility design note: the main restaurant of C1_4 (Lee Hong Assassination), fish tanks and tables
Note: the coordinator named C1_1 as the test level; the owner then said the area is the main restaurant of C1_4 with the shootable fish
tanks, which matches FIXES.md (C1_4 = Lee Hong's level, `Restaurant1`, the skylight). This note uses C1_4.
What the engine already does (read from the level file `C1_HongKong/C1_4.zip`, 10 327 objects, with the c47spk tools; and the decompile):
- The restaurant's fish tanks are in the sub-level `C1_4-1stFloor.zip` -> `C1_4-Aquariums.zip` (4 groups, room `C1-4_Aquarium`). Each tank is a
  set of ZSTDOBJ objects: `Aqua_Glass_NoWaterFront/Back`, `AquaPlant_0x_NoWaterFront/Back`, `AquaGlassBroken_Back`, fish (`Fish_Dragon_01`,
  `LionFish_01`), plus invisible `SoundHackGlassBreakingFront/Back` (routine `ZGEOM_RandomSound`) and `Sound_Glass_Impact`. The glass uses
  the routine `ZGEOM_MessageGeomsDuplicate` (a message shows or duplicates a list of other geoms by id: the intact tank is swapped for the
  broken / no-water variants). So "shoot the tank" is ALREADY a model swap on a message, driven by the level script; it is not physics.
- Breakable props use two more engine classes (HitmanDlc): `ZGROUP_Breakable` (templates `Default`, `Remains`, `Broken`: the intact group,
  what stays, the broken group) and `ZSTDOBJ_Shatter` (members `BrokenGroup`, `RemainsGroup` as ZGEOMREF, `SndSetRef SoundSet`, `SndRef
  Sound`; 0xfe6a900) with `ZSTDOBJ_ShatterGlass` (0xfe6a560). C1_4 uses the "DynShatter" pattern for vases, bottles and mirrors (groups
  `DynShatterVase01/02`, `DynShatterBottle01`, `DynShatterMirror01`...: 38 + 26 + 16 + 10 + 10 and more): an intact mesh plus a hidden group
  of pieces (`Vase01_Piece`, `VaseFragment`, `BottleFragment`: 171 + 130 + 96 objects) that are quasi-rigid bodies (`ZGEOM_QRigidBody`:
  580 in the level). On a shot the intact mesh is hidden and the pieces are enabled with an impulse. This is the "spawn debris" path, and
  `debris.rs` (DebrisGravity) already fixed its timing at high fps.
- Tables and chairs in C1_4 are plain `ZSTDOBJ` meshes (`Table01` 12, `Table` 20, `Chair01` 50, `Chair` 12, `TableGroup` 7) with only the
  flags `Shot` / `NoWalk` / `BlockSight` (a shot hits them but nothing happens). The `Table01` objects found under `EnemyPoses/Restaurant`
  are pose helpers, not the real furniture.
What "chunks break off tables and chairs" needs, cheapest first:
1. **Prototype 1 (S-M, level data only, no plugin code): one table and one chair become `DynShatter` props.** Copy the vase pattern: a group
   with the intact mesh plus a hidden group of pieces (table top split into 3-4 chunks and 4 legs as separate meshes via c47mesh / c47edit,
   each a `ZGEOM_QRigidBody` like `Vase01_Piece`), the hit routine the vases use (find which routine fires the swap: read the neighbours of
   the 106 `Shatter` groups in the level zip), and a sound (`SndSetRef`, already a member of `ZSTDOBJ_Shatter`). Test with the guard-shoots-X
   harness of `test_glass_gravity.py`. Risk: the pieces are the engine's simple rigid bodies (mass, collision); expect 3-4 tuning rounds.
   Payoff: the first visible "tables break" in the restaurant at the quality of the vases.
2. **Prototype 2 (M): damage states (swap model on damage).** `ZGROUP_Breakable` Default -> Broken: a table that after N hits swaps to a
   broken model (one leg gone, top cracked) through the existing `ItemState` / message routines (`ZGEOM_ItemState`: 186 in the level). Needs
   hit counting: `ZSTDOBJ` has no hit points; the cheapest counter is a script variable bumped on the shot message
   (`ZGEOM_MessageGeomsDuplicate` can already be chained: hit 1 shows "cracked", hit 2 shows "broken").
3. **Tier 1 of SPEC_BEST_OF_IOI (S-M, plugin):** every bullet leaves chips: the impact handler's class mask excludes most static furniture
   (FIXES.md); hooking it gives decals + `DebrisGravity` chips on tables and chairs without any model work.
4. **Later (L):** per-hit procedural chunking (cutting a mesh at the impact needs new geometry at run time: skip), and leaking fish tanks
   (a particle / post effect: low payoff).
Cheapest first prototype after the graphics round: Prototype 1 on ONE table and ONE chair of the main dining room (find them by position
with the c47spk viewer, `tools/c47_set.py --show`), because everything it needs (pieces as quasi-rigid bodies, the swap message, the
sound) is data the engine already runs for vases and bottles; the unknowns are only the break-apart meshes and the rigid body parameters.
The fish tanks themselves already break: to improve them, add chips and water decals later (graphics side), not logic.

## 7b. Lit characters, second static pass (2026-12-02, decompile only; no game run)

> **CORRECTED 2026-12-02 (see section 12 and `tasks/notes/re-lighting.md` on branch re-objectives):** the statements below that say there is no lightmap, no multitexture, no second texture-coordinate set and no per-vertex colour hold ONLY for the DrawGeom path (0xfb76590). The main draw path is 79 immediate-mode polygon rasterisers keyed by the face flags; lightmaps (Pack.LGT), multitexture and per-vertex colours exist, lights are level objects, characters are vertex-lit on the CPU (CalcLight, vfunc 0x38c) and shadows are CPU silhouettes (ZOutlineObj). Ghidra missed the GL calls made through register-held pointers.
New facts, all from `RenderOpenGL.dll` (nothing here needs the probe, but the probe still confirms it):
- The renderer fetches ONE multitexture entry point group (`glActiveTextureARB`, `glClientActiveTextureARB`, `glMultiTexCoord2fv/4fvARB`), but
  `glMultiTexCoord*` and `glClientActiveTexture` pointers are stored and never called anywhere in the DLL: no second texture coordinate set
  is ever sent. `glActiveTextureARB` is only used in the state-cache re-apply (0xfb72640) and when binding to unit 0. So there is no lightmap
  unit: levels and characters are drawn single-textured.
- `InitDrawGeom` (0xfb76270 region) enables the vertex, colour and texture-coordinate arrays (0x8074 / 0x8076 / 0x8078) for the whole batch.
  `DrawGeom` (0xfb76590) then fills the colour array with a constant 0.996 white for every vertex, so the per-object `glColor4ub`
  (obj+0x18, cached in `DAT_0fbbd5d9`) is overridden by the enabled colour array and has no visible effect on this path.
  Before the draw it calls the geometry object's virtual method at vtable offset 0x38c (the only place where an object can prepare
  its own state: vertex positions for skinned / animated meshes are the obvious candidate; it runs BEFORE the colour array is filled).
- The vertex positions and the texture coordinates come from arrays held by the geometry object (obj+0x64 `param_1[0x19]`, obj+0x88
  `param_1[0x22]`); the index lists are re-converted to 16-bit on every draw. There is no normal array, no `glLight`, no `glMaterial`.
- Conclusion (static): every 3D object, characters included, goes through this one draw with texture x white. Whatever shading a character
  shows is either (a) in the texture the object binds (texture record at obj+0xaf4; `glColorTableEXT` is used only when a paletted texture is
  CREATED, so a per-frame palette light is not evident), or (b) not present: Hitman 1 characters are flat-textured and the "lit" look comes from
  the texture painting plus fog. Fixed-function `glFog` IS used (state cache 0xfb72640; colour / start / end in `DAT_0fbbd64f`..`0fbbd687`),
  so distance fog is the only dynamic lighting-like term the renderer applies. Most likely answer: (b), with (a) possible for the virtual
  at 0x38c; the probe plus one screenshot of a guard under a lamp and in shade (same texture bound? same pixels?) settles it.
- What this means for a per-pixel scene shader: nothing in the renderer supplies light data, so a GLSL scene path has nothing to compute from;
  lighting would have to be invented in the shader (e.g. an ambient + one directional + the hero's torch derived from the player position
  and facing, with normals reconstructed per triangle from screen-space derivatives: `dFdx/dFdy` of the interpolated position, which needs
  no normal array). That is feasible in a GLSL 1.20 fragment shader replacing the fixed texture environment for ALL DrawGeom calls (one
  function), and it is the cheapest honest route to "lit characters", but it is new look, not recovered data.
- Probe still queued: `python tools/re/probe_glcount.py` (confirms: glDrawElements only from DrawGeom, glBegin = 0 in 3D, colour array always
  on, `glColor4ub` values irrelevant). Its distinct-`glColor4ub` counter would show whether anything feeds per-object colours.

## 9. Destructibility prototype plan for C1_4's restaurant tables and chairs (2026-12-02)
Inventory (tools/c47_furniture.py, reads the clean C1_4.zip, read-only): the main restaurant is the two rooms `C1-4_Restaurant1`
(5 `Table` + 18 `Chair` + 1 `Chair_Zun`) and `C1-4_Restaurant2` (6 `Table` + 21 `Chair`), plus `CenterRoom` (2 `Table_Round`, 6 `Chair`) and
the booth rooms `C1-4_Booth01`, `.0`, `.1` (each 1 `Table` + 2 `Bench`). All are plain `ZSTDOBJ` with `Shot=1` and `CastShadow=0`
(`ReveiveShadow=1`); the `Restaurant` / `RestaurantGuests` groups under `EnemyPoses` hold pose helpers only (no mesh).
The vase template (same tool, group `DynShatterVase01_00`, room `C1-4_Lobby`): a `ZGROUP` with a `Broken_01` child group whose members
`Vase01_Piece01..09` are `ZSTDOBJ` with routine `ZGEOM_QRigidBody` (Create=1, Shot=1, RealtimeLight=1, CastShadow=0) and the group
property `test 666`, `PFResMultiplier 1.0`. The intact mesh is a sibling object of the group; the shatter logic is the engine's
`ZSTDOBJ_Shatter` / `ZGROUP_Breakable` pair (BrokenGroup / RemainsGroup refs + sound refs; see section 8).
Steps (each ends in a test; none needs plugin code except step 4):
1. **Pick the first victims: one `Table` and the two nearest `Chair` of `C1-4_Restaurant1`** (find them with `c47_furniture.py` then
   `c47_set.py LEVEL --show Table`; positions are in the object's geometry data, read with the c47spk viewer).
2. **Make the pieces.** With `tools/c47mesh.py` / `c47_glb.py` cut the table mesh into 4 legs + 3 top chunks and the chair into seat, back, 4 legs
   (a Blender step; pieces keep the original texture, so no new texture is needed). Export as the engine's mesh format used by
   `c47_transplant.py` (it already moves meshes between levels).
3. **Build the group** by copying `DynShatterVase01_00` with `tools/c47_transplant.py` (group + pieces) and re-pointing the piece
   meshes; copy the intact table's `Shot` handling: set the intact object's routine to the Shatter one (`ZSTDOBJ_Shatter`: `BrokenGroup` =
   the new Broken group, `RemainsGroup` = empty, sound = the glass-less wood sound set already used by `Chair`s in other levels:
   `c47_set.py LEVEL OUT Table "SoundSet=..."`).
4. **Test**: extend `test_glass_gravity.py` (a guard shoots the object) as `test_furniture_break.py`: shot object hidden, pieces appear,
   each piece falls (DebrisGravity already scales pieces at high fps), the guard survives. Stock level = FAIL.
5. **Scale up** only after it plays right: Table x11, Chair x39 in the two dining rooms by script (a `c47_furniture.py --apply` that
   clones the group per object; the mesh pieces are shared, the groups are per object).
Unknowns to answer in the first run: does `ZSTDOBJ_Shatter` accept an object whose Broken group has pieces of a different mesh; are pieces
without collision (`Coli3=0`) acceptable on furniture; does the engine cap simultaneous rigid bodies (580 vase/bottle pieces already exist).
Graphics side (cheap, independent): chips = existing impact decals; `CastShadow` is a per-object level flag: flipping it to 1 on tables
and chairs in the restaurants is a level-data change the soft-shadow work can use (test in the shadow before/after shots).

## 10. Tests to run when the game slots are free (queued; nothing below has been run)
1. `python tools/tests/test_texrep.py` (hook installed, names seen, replaced >= 5, `filtered` = replaced count = the trilinear + aniso fix, and
   `max anisotropy`), keep `c47gfx_textures.log` to read the real texture name format.
2. `python tools/tests/test_pixfmt.py`, `test_msaa.py` (MSAA 4, then check window / WGL share lists survive).
3. `python tools/tests/test_post_modern.py`, `test_options_pages.py`, `test_soft_shadows.py`.
4. `python tools/re/probe_glcount.py` (lit characters; the answer in 7b should be confirmed or corrected).
5. Eyes-on, C1_4 entrance dirt (high-res replaced texture): walk 20 m away at a grazing angle with `TextureReplace=1`: before the fix it
   shimmers, after (`TextureFilter=1, Aniso=8`) it should be stable; compare with `TextureFilter=0`.
6. After the above: first `TextureLog=1` run in a level with guards to find the shadow texture name for `SoftTextures=`; before / after shots.

## 9b. Prototype 0 is in code (2026-12-02): `furniture_physics = yes` (features.ini, default NO)
`tools/rr_furniture_break.py` (called from `build_mod.patch_level` for C1_4): the 46 chairs of `C1-4_Restaurant1/2` and `CenterRoom` get the routine
`ZGEOM_QRigidBody 0` (entry 0 of the DBL), `Create=1` and the routine's `<end>` entry, i.e. exactly the vase pieces' layout. Pitfall found:
c47spk shares one DBL between objects that had the same one (the 46 chairs share it with the dyn-plant pots and others) and writes back only the
first sharer, so the chairs get a new DBL offset of their own (`lv.dblbuf` extended). Static test `tools/tests/test_furniture_break.py`
(runs now, no game): 46 chairs rigid, no other object changed, same object count; `--stock` FAILS.
Unknown until a game slot: does a rigid chair settle at load without scattering or falling through the floor (Coli3 / collision flags), does a
bullet knock it over, do guards still path around / sit on them (the restaurant guests and `Chair` pose helpers are separate objects).
If chairs misbehave: set `Create=0` (the pieces' Shatter-group trigger path) or restrict ROOMS to one room first.
Tests to run (add to section 10): item 7: `python tools/tests/test_furniture_break.py` (static, already passes); item 8: build with
`furniture_physics = yes`, load C1_4 headless, step 300 frames, check no chair moved > 0.3 m from its start (settle) and that a shot moves one.

## 11. Owner look decisions as opt-in switches (2026-12-02): depth haze, tonemap; stencil shadows not feasible compile-only
Both new looks are OFF in Original AND in Modern (the preset clears them); the owner turns them on one by one under **Options > Graphics > Post FX**
("Depth haze (test)" Off / Light / Medium / Heavy, "Tonemap (test)" Off / Soft / Medium / Strong) or in `c47gfx.ini [Post]`
(`DepthHaze=1 HazeStrength=0-100`, `Tonemap=1 TonemapStrength=0-100`). They work like the other effects (live, mask bits 0x200 / 0x400,
`c47gfx_post_param` 9 / 10); a single change flips the preset to Custom. Code: `post.rs` (the composite shader FINAL: `haze()` then `tonemap()` after the bloom),
`options.rs` (PAGE_POST now 11 rows; Camera sway moved from row 8 to row 10 and test_options_pages follows), `tools/build_mod.py` (ini defaults + comments).
- **Depth haze:** the scene depth buffer (already copied for AO; now also when only haze is on) gives the eye distance; beyond 5 m surfaces fade
  toward a cool grey-blue: `f = (1 - exp(-strength * (z - 500) / 4300)) * 0.85` (units are cm; strength 1 = about 50 % at 30 m, 0.5 = about 30 %); the sky (depth 1) is untouched.
  The haze colour is a fixed tint mixed with the pixel's own grey, so dark rooms stay dark-ish. Needs the post layer's FBO + a 3D view with depth (not menus / cutscene views).
- **Tonemap:** the frame is already 8 bit LDR, so this is a soft highlight shoulder (`c (1+k) / (1 + k c)`, 1 stays 1) plus a gentle S-curve (contrast),
  both scaled by the strength. **Superseded 2026-12-02:** the shoulder brightened mid-tones; the curve is now `c (1 + k/2) / (1 + k c)`, k = 0.8 x strength (highlights down, mids unchanged, no S-curve). It is a look change, not HDR: do not expect eye adaptation or glare.
- **Stencil shadows: NOT implemented.** Reasons (all from section 7 / 7b): (a) no light data exists in the renderer (no normals, no `glLight`), so there is no
  light direction to extrude a volume from (it would have to be invented, e.g. a fixed sun); (b) the volumes need the characters' silhouettes: that means
  hooking `DrawGeom` (0xfb76590), telling character objects from the level (the object flags 0x200000 / 0x4000000 are not yet mapped to meaning),
  and building edge lists from the vertex / index arrays at draw time; (c) the stencil bits exist only with `BetterDepth` / `MSAA`. None of that can be
  checked without game runs, so a speculative hook would only add risk. Stepping stones for a game slot: run `tools/re/probe_glcount.py` (which objects go
  through DrawGeom per frame), log `[obj+0x40]->vfunc 0x14` flags per drawn object, then try planar projected shadows (a flat darkened copy of the
  character squashed onto the ground plane: needs no light data beyond a direction constant and no stencil if drawn with blending off + depth bias).
  The cheaper route already built is the soft blob shadow (`SoftTextures`) + `AOContact`.

### What to look at (one playtest; turn the switches on one at a time, compare with Original)
**C1_1 (Lee Hong's yard / the city streets: long sight lines)** - Depth haze: far buildings and the skyline should step back, the near ground and 47 stay crisp;
the sky must not turn grey; Light = hardly there, Heavy = a visible mist at the end of the street. Walk toward a wall at the far end: the fade must be smooth,
no bands, no halo around 47's silhouette against distant walls. Tonemap: bright windows, lamps and the sky keep their shape (no flat white patches), shadows slightly
deeper with Medium; the HUD (health, item icons) and menus must look the same as before.
**C1_4 (the restaurant; interior, many small lights)** - Depth haze Light must not wash the restaurant out (distances are short: it should be almost invisible
inside, visible only through the skylight / outdoor views); look at the long corridors for a faint depth cue. Tonemap Soft vs Medium on the red / gold decor and
the fish tanks: highlights on the glass should not clip, dark corners should not crush to black. Then both together plus Modern's grade (Custom preset).
Also check on both: frame rate (the haze reads the depth texture once per pixel), the in-game menus, a cutscene, and Original / Modern still look as before.
Report: which looks are worth keeping, their default strengths, whether any belongs in Modern.

### Tests to run when game slots are free (additions)
`python tools/tests/test_post_look.py` (written, not run: both shaders compile, off returns to plain, haze changes the frame but not the HUD, tonemap darkens the
brightest 10 %), `python tools/tests/test_options_pages.py` (row indices changed), `test_post_modern.py` (Modern must still be unchanged). A GLSL error would show in
`c47gfx_post_count(3)` (the shader log: plumbing_ok checks it): the shader code was compiled by nothing here, so this is the first thing to run.

## 12. The rasteriser table: probe, character light, shadow softening (2026-12-02; compile-only, nothing run)
Based on `re-lighting.md` (branch re-objectives), re-checked in the clean RenderOpenGL.dll: the table `{key, function}` x 79 at 0x0fba2df8; 0xfb828c0 copies it
into a lookup array (size = next power of two above the largest key 0x2101: 16384 entries, pointer at device + 0xa0a); the per-polygon call at 0xfb74480 is
`call [array + key*4]` with ecx = polygon record, edx = "state already set"; all 79 functions end in a plain `ret` with no stack arguments (fastcall (ecx, edx)).
Polygon record: +4 vertex count, +8 packed ARGB (flat keys 0x6 / 0x800: glColor4ub), +0xc texture; vertices in the scratch buffer (pointer at 0xfbb2df8) with stride
0x3c: +0 position, +0x10 UV0, +0x20 UV1, +0x28 RGB(A) floats (checked in 0xfb788a0, the textured + vertex-colour rasteriser).
New module `plugins/c47gfx/src/rast.rs`: one wrapper per key (const-generic fastcall function, 79 of them) stored into the device's lookup array; before any write it checks
that the table in the DLL has exactly the 79 expected keys and that the array holds the table's functions at three keys (else nothing is touched); it reinstalls every
watcher tick (a device restart rebuilds the array). It needs the device pointer: post.rs's BeginView hook passes it (rast asks for the hook with no effect enabled).
- **P0 probe** (`[Light] Probe=1` / env C47GFX_RASTPROBE=1; `tools/re/probe_rast.py`): per key polygons, vertices, colour min / mean / max of the colour keys, alpha of the flat keys;
  export `c47gfx_rast(i)` (status bits: 1 table ok, 2 device seen, 4 array verified, 8 wrappers in; 15 = working).
- **P1 character light** (feature `char_light`, default OFF; `[Light] CharLight=0|1|2|3`; Options > Graphics > Post FX "Character light (test)": Original / Soft / Bright):
  the CPU-lit polygons (colour key 0x100 without lightmap bits 0xC0 and without the 0x8 variants: 0x100, 0x101, 0x120, 0x121, 0x1120, 0x1121, 0x320, 0x327, 0x1320, 0x1327)
  get their vertex colours remapped in the scratch buffer before the real rasteriser runs: soften toward the polygon's own mean, saturation, an ambient floor, gain.
  Soft = floor 15 %, soften 50 %; Bright = floor 30 %, gain 1.15, soften 30 %; 3 = custom (CharAmbient, CharGain, CharSoften, CharSaturation).
  Alpha is never touched. Not done: the ZENVIRONMENT ambient colour as the floor (needs the zone lookup), and making lit-by-texture props vertex-lit (key 0x20 -> 0x120).
- **P2 shadow strength** (`[Light] ShadowSoft=1`, `ShadowAlpha` percent; env C47GFX_SHADOWSOFT=1; Options > Graphics > Post FX "Character shadows (test)": Original / Lighter 60 % / Faint 30 %).
  What the decompile of the shadow code showed (HitmanDlc, read 2026-12-02; this settles re-lighting.md RE item 4): `0xfd8d260` ("Shadow2" / "Shadow3" profiler markers) takes a light
  (param_1: its position comes from vfunc 0x194), the receiver and the caster geometry, tests each caster triangle for facing the light (a plane test against the light position,
  DAT_0ff0477c.. ) and calls `0xfd8d9e0` to project the triangle onto the receiver's polygons; `0xfd8ec30` then builds the resulting shadow polygons: polygon records with
  **flags 0x2321**, the shadow texture (caster param +0xc4), a flat grey colour 0xa0a0a0 and a per-vertex **alpha = intensity x the shadow opacity** (DAT_0ff04730 = the call's last argument).
  So character shadows are already directional per light (projected away from each light, not a blob) and drawn as polygons through rasteriser key **0x2321** (0xfb81d70: Color4fv + UV0 + vertex);
  key 0x2101 is a stub (a bare ret), 0x6 / 0x800 are other flat polygons. The lever is therefore the alpha of key 0x2321 (+0x34 of each vertex in the scratch buffer): scaled to ShadowAlpha %.
  Softer EDGES (a blurred projection) would need the shadow texture or the projection changed (the texture is the caster's `param_1[0x31]`-style handle: blur it through texrep's SoftTextures once its
  name is known); lighter shadows are what this lever gives. Probe check: key 0x2321 should show polygons whenever a guard is lit by a CastShadows light, with alpha 0..1 in the stats.
- Risks that only the game can settle: the device pointer from BeginView is the object whose +0xa0a holds the array (the verification step makes a wrong guess harmless: nothing
  is installed); wrappers on the hottest call in the renderer (79 keys x thousands of polygons per frame): without the probe a wrapper costs one atomic add + the CHAR / SHSOFT tests
  per polygon (negligible), the probe adds a vertex loop; callers keep esi / edi / ebx across the call (the fastcall ABI preserves them).

### Tests to run when game slots are free (additions)
`python tools/re/probe_rast.py` (the P0 table: status 15, the key list per level; also in C1_4 and C3_1), `python tools/tests/test_rast.py` (written, not run: probe installs, frame
unchanged by the probe, CHARLIGHT=2 changes the frame and remaps polygons, CHARLIGHT=0 equals plain), then eyes-on in C1_1 / C1_4: Options > Graphics > Post FX > Character light
Original / Soft / Bright on a guard under a lamp and in shade (should look flatter / brighter, never glitchy); `test_options_pages.py` (Camera sway is now row 12).

## 13. Destructibility stage 1: restaurant tables and chairs break into pieces (2026-12-02; offline tool + build feature, nothing run in game)
Feature `furniture_break` (features.ini, **default no**), tool `tools/c47_furniture_break.py`, static test `tools/tests/test_furniture_shatter.py` (passes; `--stock` fails).
**How the engine's own break set is defined** (read from C1_4 with c47spk; the vases / bottles / mirrors, 53 `ZSTDOBJ_Shatter` objects):
a group `DynShatter<X>_NN` holds (1) the intact prop `Default0N`: a ZSTDOBJ whose routine is `ZSTDOBJ_Shatter 0`; after the usual ZSTDOBJ members it carries
**BrokenGroup (T_REF), RemainsGroup (T_REF), SndSetRef (T_SND), SndRef (T_SND), <end>**; (2) `Broken0N`: a ZGROUP (Create=1) of piece objects, ZSTDOBJ with routine
`ZGEOM_QRigidBody 0` (the 580 pieces of the level), each with its own small mesh in the PROP's local frame and the prop's position (pieces are not re-centred); (3) `Remains0N`: a ZGROUP
(the static rest; a bottle leaves one fragment). On a shot the engine shows the Broken group's bodies and hides the intact mesh: the swap is the engine's, there is no script
(the groups' ZGeomScript DBLs are empty) and no plugin code is needed for it. `debris.rs` (DebrisGravity) already fixes the pieces' fall at high frame rates.
**What the tool builds** for each table / chair of C1-4_Restaurant1 / Restaurant2 / CenterRoom (59 props: 13 tables, 46 chairs; all have Shot=1, all faces are flag 0xa0 = textured + lightmap, 22-24
faces and 29-36 vertices each, so splitting is cheap): the mesh is cut into pieces (connected components: a table = top + 4 legs = 5, a chair = 2 groups; then median cuts of the biggest
piece along its longest axis until 5 / 4 pieces, never more than 8), each piece gets its own mesh arrays (appended: REVP / CAFP / XTFP / CVUP) and becomes a `ZGEOM_QRigidBody` object
(DBL copied from `Vase01_Piece01`) under a new `Broken_<name>_NNN` group; an empty `Remains_<name>_NNN` group is added; the original becomes the Shatter object with refs to both groups
and the sound refs of the vase template (`Vase01_00`: ceramic; the wood sound set is not identified yet: change `TEMPLATE_SHATTER` or set the two T_SND values when it is).
249 pieces, +367 objects in total (10327 -> 10694). **Lightmaps:** the pieces drop the lightmap bit (and have no UV2) because the lightmaps (Pack.LGT) belong to the original object;
a piece is therefore drawn plain textured (brighter than the lit prop) the moment it breaks, the same trade as c47_transplant's drop_lightmaps. Each converted prop gets a DBL of its own
(c47spk shares one between equal objects and writes back only the first sharer: the 46 chairs shared theirs with the plant pots). Ids shift as for any insert (c47spk remaps every reference,
Pack.LGT included); the static test re-reads the written pack and checks refs, faces, lightmap bits and that nothing else changed.
**Interplay:** `furniture_physics` (rigid chairs) runs after `furniture_break` and skips converted props (their routine is no longer empty), so switch on only the one you want to judge.
**Save / restore:** unknown. The vases' state after a shot is whatever the engine's Shatter routine keeps; the converted props use the same routine, so they behave like the vases on a
save / load (check once: break a table, quick-save, quick-load, look at the table). The tool is build-time only: a level without the feature loads exactly as before, so old saves of a
build with the feature would not match a build without it (object ids shift): note it in the feature's changelog line.
**Explosions:** the engine's Shatter routine reacts to whatever damage message the vases react to (shots; whether a grenade / bomb damage reaches it is unknown). Listed as a test, not a promise.
**Not done / open:** the plugin side is deliberately absent (the engine swaps by itself); a one-time-per-object guard is inherent (a broken prop stays broken for the level); wood sounds; the pieces'
rigid-body parameters are the vase's defaults (mass, bounce): tune after the first run; pieces keep the prop's origin as pivot (as the vase pieces do).

### Tests to run when game slots are free (queued)
1. Static now: `python tools/tests/test_furniture_shatter.py` (passes), `test_furniture_break.py` (chairs physics, still passes).
2. Build with `furniture_break = yes` (and `hd_textures` off, nothing else needed), load C1_4 headless 300 frames: no crash / INT3 (an object-count or ref error shows at load).
3. Break test (clone `tools/tests/test_glass_gravity.py`: a test copy of the built C1_4 whose script makes the restaurant guard walk to a table of C1-4_Restaurant1 and fire at it, as that test
   does for the skylight): expect after the shots (a) the intact table's mesh is gone, (b) 5 QRigidBody objects near it (read from memory like that test: vtable 0x0fece324 within 2 m of the table),
   (c) they settle on the floor (none above the table height after 10 s at 60 and 165 fps), (d) the game is alive, the guard is not stuck. Chairs the same (4 pieces).
4. Screenshot recipe (headless, tools/re/headless.py `shot`): same copy, camera by the console command used in the other restaurant tests; take `shot` before the first bullet, 1 s after the
   break and 6 s after, from 2.5 m away at 30 degrees; also the same three shots with `furniture_break = no` (control). Look for: pieces visible and plausible, no pieces inside the floor, brightness
   jump (the lightmap trade), no leftover intact mesh.
5. By hand: shoot a table, a chair, a chair next to a guard, a table with 47 standing on a booth bench; quick-save / quick-load after a break; throw a grenade near a table (explosion check).
**Stubs not added (not cheap):** "props 0x20 -> 0x120 vertex-lit" needs per-vertex light colours that only exist after the engine's CPU light pass has run on a mesh (CalcLight, vfunc 0x38c): a 0x20 prop has none, so the plugin would have to compute lighting from the light objects itself; "ZENVIRONMENT ambient floor" needs the zone lookup of the polygon's object (the per-object tag from the vfunc 0x38c wrapper, re-lighting.md section 4). Both wait for the probe data (probe_rast.py: which keys the props use, the colour ranges) and the object-tag hook; nothing was left half-wired for them.

## 14. "Increase polygons" for weapons and props: does the HEAD-block approach apply? (2026-12-02, static measurements)
**The HEAD-block tool (c47skin.py) does not apply to weapons: they have no HEAD block** (the skin data belongs to characters: LCHE / HPTS / HPVD / VRMP / HPMO). Weapons and props are plain static
ZSTDOBJ meshes (routine ZGEOM_ItemState; the slide of a pistol is a second mesh moved by ZGEOM_MatPosAnim). So there is nothing to remap and no 4096-point limit; the subdivision CORE (`c47_smooth_head.subdivide`:
butterfly, quad triangulation, green refinement, per-corner UVs) would apply unchanged with identity stencils and REAL vertex positions (no HPVD), plus a crease filter, and the mesh arrays written back like c47_transplant does.
**But the gain is small, which is why it was not built.** Measured on the clean C1_1 (interior edges whose two faces differ by less than 35 degrees = the only edges a smoothing may touch):
| mesh (stock) | verts | faces | smooth edges |
|---|---|---|---|
| Hardballer | 32 | 27 | 14 % (7 of 50) |
| Beretta92 | 33 | 27 | 11 % |
| Beretta92 slide / Hardballer slide | 20 / 12 | 22 / 11 | 26 % / 0 % |
| M60, R93 tactical, Kolbe (stock) | 57 / 106 / 92 | 73 / 159 / 145 | 30 % / 51 % / 52 % |
| knife (Oyabun), ammo boxes | 18-22 | 20-29 | 34-47 % |
Stock guns are boxes: nearly every edge is a hard edge, a crease filter leaves them alone (nothing to subdivide) and an unfiltered butterfly would turn a pistol into a lump. Flat subdivision (more faces, same shape) adds nothing in an
unlit-by-vertex, texture-shaded renderer (the shading is in the texture; there are no normals): more faces only help silhouettes that are CURVED, i.e. barrels, grips, the R93's stock (50 % smooth edges): a handful of meshes.
**What already gives real fidelity:** the owner's handmade models (the Silverballer pipeline: Blender -> glb -> `c47_glb`): `mod/handmade` C1_1 has Hardballer 555 verts / 925 faces, its slide 280 / 450, Beretta92 1078 / 1957, slide 329 / 594 (the "hires_weapons" feature),
while the other stock weapons (M60, R93, Kolbe, knives, ammo) are still 20-160 faces. The right way to "increase polygons" is therefore REMODELLING those with the same pipeline (art work), not a generic subdivision.
**If a subdivision is still wanted later** (cheapest useful variant): a `tools/c47_smooth_static.py` that smooths only the meshes in a short list (R93 tactical, Kolbe, M60 barrel / stock, knife blades) with the crease filter at ~35 degrees, writes the arrays like c47_transplant, and a static test of the same shape as test_smooth_head
(no cracks via the topology check, volume / bounding box within 3 % of the original); estimate half a day, visible gain small. Not queued for in-game tests.

## 15. Stencil shadow volumes (P3 of re-lighting.md): design only (2026-12-02; nothing built, nothing run)
Goal: add real volume shadows from the level's lights to the engine's hard projected character shadow (key 0x2321 polygons), so a guard's shadow also falls on walls and stairs.
Sources: `re-lighting.md` (branch re-objectives) sections 3-6; our own findings in sections 11, 12 and 14.

**1. Pixel format (stencil bits).** The engine's own pick can lack stencil. `pixfmt.rs` (`BetterDepth=1` / `MSAA=n`) already asks `wglChoosePixelFormatARB` for 24-bit depth + 8-bit stencil (attributes 0x2022 / 0x2023), so P3 requires `BetterDepth=1` (or MSAA, same bits). At start `c47gfx_pixfmt(0)` is read; if its stencil field is 0 the feature stays off and logs why. Post.rs currently disables `GL_STENCIL_TEST` in its capability list (harmless). The post layer's FBOs have no stencil attachment, so the volumes must be drawn into the window's default framebuffer **before** the post pass: in the BeginView pre-HUD hook, run P3 first, then post (so haze / AO see the darkened picture). With MSAA the stencil is multisampled too, which is fine for volumes.

**2. Polygon capture.** Characters are CPU vertex-lit polygons through the key-0x100 family (section 12), so the existing wrappers `rast::w::<I>` already see every character polygon: record +4 = vertex count, vertex positions in the scratch buffer (`[0xfbb2df8]`, stride 0x3c, position at +0). Plan: in the wrappers of keys 0x100 / 0x101 / 0x108 / 0x120 / 0x121 (guards and 47, not props 0x20), copy the vertex positions into a per-frame static ring (cap about 20000 triangles, fan to triangles) and call through. Never keep the scratch pointer (the buffer is reused). Which space the positions are in (world with the camera in the modelview, or eye space) is not yet known (re-lighting RE item 2): read `GL_MODELVIEW_MATRIX` at the first 3D polygon and do the extrusion in whichever space the positions are in.
 The engine's own 0x2321 polygons (built by HitmanDlc 0xfd8ec30 from 0xfd8d260 / 0xfd8d9e0) are already projected on the ground away from a light, so the silhouette cannot be recovered from them; they only tell where the engine thinks the shadow is (and which light direction it uses: RE item 4). Two light sources for the volumes:
 - **A, first picture:** a fixed direction (down and slightly away from the camera), no light parsing. Engine shadow turned off (ShadowAlpha 0, section 12 P2) while the volumes are on.
 - **B, proper:** ZLIGHT objects with `CastShadows=1` read from the object table at mission start (position from the matrix, FarRange); extrude from the nearest per caster. Needs a ZSysMem object walk (a new piece).
 Per-object grouping (one silhouette per character, not one per frame): the CalcLight virtual 0x38c as a marker (re-lighting section 4, unconfirmed: RE item 5), or for a prototype start a new group whenever a polygon's first vertex jumps outside the running bounding box.

**3. Volume construction (CPU, each frame).** Per caster group: triangle list, edge map (hash of the two positions quantised to 1 cm), silhouette = edges whose two adjacent triangles face the light differently (or are used once). Each silhouette edge becomes a quad extruded away from the light (to FarRange, or 20 m for a direction). Use z-fail (back faces INCR_WRAP, front faces DECR_WRAP on depth fail; `glStencilOpSeparate` or two passes with flipped culling) so a camera inside a shadow still works; that needs the caps: front cap = the caster's triangles, back cap = those extruded. Budget: a guard is about 600-1500 triangles (stock meshes, section 14), ten visible characters about 10k triangles in and 1-2k silhouette edges out: trivial.

**4. Stencil pass (end of the 3D view, before the HUD).** Save the GL state as post.rs does (`glPushAttrib`). Colour mask off, depth write off, depth test LESS (the scene depth is complete), stencil test ALWAYS; draw the volumes; then a full-screen quad, depth test off, stencil NOTEQUAL 0, blend dst * (1 - a) with a = the existing ShadowAlpha option; then clear the stencil. A flat multiply also darkens surfaces that are already dark (lightmapped interiors): limit with a per-light strength and distance fade.

**5. Minimal prototype (each step can fail on its own).**
 1. `BetterDepth=1` and a debug export `c47gfx_stencil_ok` (stencil bits of the chosen format; the format code exists).
 2. Capture ring in the 0x100-family wrappers plus an export of the triangle count (expect hundreds per visible guard); fixed light direction.
 3. Draw the extruded volumes as a visible wireframe (no stencil) to see the position space and extrusion direction on screen; one screenshot per level. This settles RE item 2 more cheaply than more reading.
 4. Turn the wireframe into the stencil pass and darken quad (flat 40 %); test in C1_1 with a guard under a lamp, then in a corridor.
 5. Light from ZLIGHT (B), per-object silhouettes, distance fade; Options row "Character shadows" gets a Stencil (test) choice, ini key `[Light] ShadowVolume=1` (same pattern as ShadowSoft).
 Estimate as in re-lighting.md: 1-2 weeks of in-game iteration, at least three game slots (steps 2-3, step 4, step 5). **Nothing after step 1 can be verified without the game.**

**6. Risks.** (a) Scratch buffer reuse: copy at wrapper time. (b) Eye-space positions on the non-DrawGeom path: transform the light by the same modelview. (c) MSAA: the darken quad runs per sample (the default), volume edges are antialiased per sample: fine. (d) No stencil in the post FBOs: draw before the post pass (item 1). (e) Characters seen in cutscenes or through glass use other keys: ignore in the prototype. (f) Open meshes (hands, coats) leak light at silhouette edges: accept, clean up later. (g) Cost is small next to the post layer; fixed rings only, no per-frame allocation.

**Status 2026-12-03 (prototype built, `plugins/c47gfx/src/stencil.rs`):** steps 1-4 of the plan above in a first form: BetterDepth gives 24 + 8 (tested), the capture sits in the rasteriser wrappers of the CPU-lit keys (replayed through the matrices saved at capture time, so the position space needs no knowledge), the volume pass runs in the BeginView pre-HUD hook before the post pass (z-pass, fixed light direction, extrusion 300 units, 45 % darken); wire mode shows triangles and volumes. Not done: ZLIGHT parsing, per-object grouping, z-fail, key 0x2321 engine shadow switch-off (the key never appeared in the probes). Details and numbers: graphics-test-queue.md F3.
