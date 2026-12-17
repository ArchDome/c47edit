# Lighting, lightmaps and shadows: where they really are (game-free RE, 2026-12-02)

Static research only: RenderOpenGL.dll (base 0x0fb70000) and HitmanDlc (0x0fcc0000) read with capstone, and level
data read locally with tools/c47spk.py. Nothing was run. It answers the graphics session's open questions
(graphics-research.md §1.4, §7, §7b, §11). **It corrects one conclusion: the renderer DOES have lightmaps,
multitexture and per-vertex colour.** Ghidra missed them because the GL calls go through pointers held in registers
(`mov ebp,[glVertex3fv]` … `call ebp`) and through `wglGetProcAddress` pointers.

## 1. The real draw path: immediate-mode polygon rasterisers, keyed by face flags

**Two submission paths exist.**
- **(A) Most of the scene:** immediate-mode `glBegin(GL_TRIANGLE_FAN)` … `glEnd` per polygon. There are 79
  rasteriser variants.
- **(B) Some objects:** DrawGeom `0xfb76590` (device slot 0x13c), `glDrawElements`, white colour array. Only objects
  whose geometry flags include 0x200000 / 0x4000000 take it; it is not the main path. **RE item:** which object type
  that is.

Evidence for (A), counted as all references (register-held calls included):

| call | references |
|---|---|
| glVertex3fv | 39 |
| glTexCoord2fv | 18 |
| glColor3fv | 8 |
| glColor4fv | 9 |
| glBegin | 48 |
| `glMultiTexCoord2fvARB` (pointer `[0xfbbd6b0]`) | called per vertex in 25 places |

**The dispatch table.** At `0x0fba2df8`, 79 entries `{key, function}` (8 bytes each, up to 0x0fba3070).
- `0xfb828c0` copies it into a direct lookup array: `[obj+0x78]` with mask `[obj+0xc]`, where obj is the rasteriser
  sub-object of the device.
- The per-polygon call is at **`0xfb74480`**: `call [[device+0xa0a] + key*4]`, with ecx = the polygon record
  (`ebp-0x64`). Key flag 0x20000 disables the depth test around it.
- It sits in the device function starting `0xfb73680`, device vtable `0xfb9f340` slot 0x2c (the highest slot start
  below it; RE item: confirm the exact function bounds).

**What the key bits mean.** Decoded from the GL calls each variant makes, and matching the level data's face flag
byte (c47mesh.py: 0x30 = textured, 0xC0 = lightmapped):

| bit | meaning | evidence |
|---|---|---|
| 0x10 / 0x20 | textured (two texture types) | BindTexture + TexCoord2fv(UV0) |
| 0x40 / 0x80 | lightmapped | UV1 → `GL_TEXTURE1` via glMultiTexCoord2fvARB; or a second pass |
| 0xa0 = 0x20 + 0x80 | texture + lightmap | `0xfb7af70`: calls the 0x20 rasteriser (`0xfb77950`), then `glBlendFunc(GL_ZERO, GL_SRC_COLOR)` (0xfb7b1c7), then the 0x80 rasteriser (`0xfb7a3b0`) = **two-pass lightmap (multiply)**. A single-pass multitexture variant exists too (`0xfb782d5` loop: MultiTexCoord(TEXTURE0, v+0x10), MultiTexCoord(TEXTURE1, v+0x20), Vertex(v)) |
| 0x100 | **per-vertex colour** (Gouraud) | glColor3fv / glColor4fv per vertex: `0x100` → `0xfb76fc0`, `0x120` textured + vertex colour → `0xfb788a0`, `0x121` with blend |
| 0x200 | alpha test | glAlphaFunc |
| 0x1, 0x2, 0x4, 0x7 low bits | blend modes (translucent, additive, …) | glBlendFunc variants |
| 0x1000 | another texture/env mode (fog or env-map, RE item) | |
| 0x800, 0x8, 0x6 | special: flat / no texture (shadow, outline?) | 0x6 → `0xfb81fe0` uses DepthFunc, no texture |

**The polygon's vertex records** (CPU buffer `[0xfbb2df8]`, stride **0x3c**):

| offset | field |
|---|---|
| +0x00 | position xyz (3 floats). RE item: world vs eye space (the 3D view sets the modelview once per view) |
| +0x0c | (w / unknown) |
| +0x10 | UV0 (texture) |
| +0x20 | UV1 (lightmap) |
| +0x28 | RGB(A) colour floats (glColor3fv / glColor4fv) |
| +0x38 | (unknown) |

**Lightmap data = Pack.LGT** in each level zip. It is loaded by the renderer itself: name "Pack.LGT" at `0xfba6c6c`,
referenced from `0xfb97b41` / `0xfb97b6f`, in the RenderBase.cpp texture loader around `0xfb97bde`.
- Format: header "TGL\0", one shared `ABGR` palette chunk, then `NLAP` chunks. "NLAP" is the renderer's PALN =
  palettised texture format; ABGR is its RGBA format.
- Each NLAP chunk = {object id, width, height (u16 each), mip 1, format 0x11, hash, 8-bit palette indices}.
- C1_1: 785 lightmaps, 1.4 MB.
- Lit faces carry UV1 (c47mesh.py `uv2`).
- The laptop option "Detailed light maps" (`RRLightMaps`) already exists in the mod's menu.

## 2. Light sources

Lights are ordinary scene objects in the level data. Classes (HitmanDlc class info at `0xfedc77d`…):
`ZLIGHT`, `ZOMNILIGHT`, `ZSPOTLIGHT`, `ZBOXLIGHT`, `ZVOLLIGHT` (volumetric cone, its own properties: NrCones,
NrSides, Cylinder, Usegouraud), plus `ZENVIRONMENT`.

**Properties** (schema strings `0xfeec1a0` / `0xfeec1d0`, read with c47spk):
- ZLIGHT: `FarRange`, `NearRange` (cm), `Color` (0xRRGGBB int), `Multiplier=1.0`, `CastShadows=0`, `Local=0`,
  `ParentBound`.
- ZSPOTLIGHT adds `FallOff`, `HotSpot` (cosines), `TargetLen`.
- ZENVIRONMENT (a ZLIGHT subclass) adds `AmbientColor[3]`, `AmbientEnable`, `FogEnable`. These are room / zone
  ambient + fog volumes.
- Position and orientation come from the object's matrix, as for every object.

**Counts** (stock levels):

| level | ZSPOTLIGHT | ZOMNILIGHT | ZENVIRONMENT |
|---|---|---|---|
| C1_1 | 12 | 9 | 6 |
| C1_4 | 347 | 76 | 19 |
| C3_1 | 1,120 | 14 | 21 |

In C1_4, **181 of the 423 lights have CastShadows=1**. Most have `Local=1`, which RE suggests means "affects only
its own group / room" (to verify).

**Dynamic lights exist.** The weapon muzzle flashes are spotlights (`Items.zip/WeaponFlash_01 -Magnum/Spot01`:
FarRange 539, Multiplier 2, Local 1).

**How they are applied.**
- **Static world:** baked into the lightmaps (Pack.LGT), drawn with key bit 0x80. The world faces are mostly
  0xa0 / 0xa7 / 0x80 (C1_1: 64,785 faces 0xa0).
- **Characters and moving objects:** their faces are **0x20 only** (C1_1 characters: 19,499 faces 0x20, no lightmap).
  They are lit **per vertex on the CPU**: the profiler marker **"CalcLight"** (`0xfeec8d8`) wraps the geometry
  object's **vfunc 0x38c** (`0xfd85ffc`, inside the shared geom method `0xfd85fa0`, used by vtables `0xfeb4050`,
  `0xfeb49c0`, `0xfeb4eb8`, `0xfeb7188`). The result goes to the vertex colours, key bit 0x100 → rasteriser 0x120.
  DrawGeom calls the same vfunc 0x38c before drawing (§7b of the graphics notes), consistent with 0x38c = "compute
  lighting".
- **Switches:**
  - The stock laptop Display options have a **"VertexLight"** checkbox (`0xfee7a88`, StateConfigDisplay).
  - system.dll / EngineData have a **`DisableLight`** setting (`0xffda62c` / `0xff93644`).
  - RE item: the Hitman.ini key the checkbox writes and its default. If vertex lighting is off by default,
    characters render flat (key 0x20) and **turning it on is a free visual gain**.

## 3. Shadows (CPU)

- **Setting:** `ShadowDetail` (system.dll `0xffda840`, EngineData `0xff9360c`; the mod's MAX_GRAPHICS sets 2).
  The laptop slider "SliderShadowLevel" offers `Off / HMOnly / All / Low` (strings `0xfee7980`…; HMOnly = 47 only).
- **Builder:** `ZOUTLINEOBJ` (Engine `GeomsBase/Source/ZOutlineObj.cpp`, `0xfeec2e0`). Its builder `0xfd781c0` warns
  "%s casts shadows but has no faces" (`0xfd78323`) and has profiler markers Outline0 / 1 / 3 / 4 (`0xfd787f0`…).
  So it builds a silhouette ("outline") from the caster's faces, on the CPU, every frame.
- **Projection / draw:** `0xfd8d260` (markers "Shadow2" / "Shadow3"). The outline is drawn as flat polygons in the
  renderer's "shadow" draw mode (name `0xfba28e0` / `0xfba6ac4`). The flat no-texture rasteriser keys (0x6, 0x800…)
  are candidates.
- **Light direction:** each light has `CastShadows`. The engine most likely projects the outline away from the
  nearest CastShadows light (RE item: read `0xfd8d260` for the light pick). That would mean "real" directional
  shadows already exist in the data, just drawn as hard flat polygons.
- **No stencil, no shadow map:** the pixel format has no stencil (graphics notes, [spec] `0xfb71ff0`).

## 4. Telling characters from world at draw time

- **By key (cheap, per polygon):**
  - lightmap bits 0x40 / 0x80 set → static world
  - 0x20 or 0x120 without lightmap → characters / props / items
  - 0x100 → CPU vertex-lit
  - alpha / blend bits → glass, foliage, decals
- **By object (exact):**
  1. Wrap the geometry vfunc **0x38c** (CalcLight) in the vtables above. It runs per object right before its polygons
     are submitted. Record "current object" (and its owner: hero vtable `0x0fec9eb4`, the NPC vtables `0xfeca998` /
     `0xfec60e4`).
  2. Every polygon submitted until the next 0x38c call belongs to it.
  3. RE item: confirm that order (lighting computed immediately before submission, not for all objects first).
- **DrawGeom objects:** `[obj+0x40]->vfunc 0x14` flags, as already noted.

## 5. What exists for better lighting or stencil shadows

**Per-vertex lighting: already there.**
- Characters get CPU vertex colours (+0x28 in each vertex record) from the level's real lights.
- A plugin can **remap those colours** in a wrapper on the 0x100-family rasterisers by replacing entries in the lookup
  array `[device+0xa0a]`. That is a clean, per-mode hook with no code patching. Examples: a softer falloff, an ambient
  floor from the zone's ZENVIRONMENT `AmbientColor`, saturation, a rim term.
- It can also **turn lit-by-texture props into vertex-lit ones**: change key 0x20 to 0x120 with computed colours.
  That needs the lights, which are scene objects with known properties; the plugin can read them from the ZSysMem
  object table at mission start.
- Normals are not in the vertex record. They come from the polygon itself (cross product of the fan's first edges)
  or are averaged per vertex at capture.

**Stencil shadow volumes: possible but a project.** Needs:
1. Capture each caster's polygons in a frame: the per-polygon hook + the current-object hook above, i.e. positions
   (+0x00) of every fan.
2. Build the silhouette edges (shared-edge test per object; the engine's ZOutlineObj already does this, so its output
   could be reused instead).
3. The light: the nearest `CastShadows=1` ZLIGHT (position from its matrix, range FarRange).
4. A stencil buffer: pixel format with 8 stencil bits (c47gfx's `BetterDepth` / MSAA pixel-format work), then
   extrude, draw front / back faces into the stencil, darken where stencil ≠ 0.
5. Positions in the same space as the GL modelview of the 3D view: RE item (world space with the camera in the
   modelview is the likely case).

## 6. Prototype plan (in order; each step is useful alone)

| step | what | hook | data | risk | estimate |
|---|---|---|---|---|---|
| P0 probe (1 game slot) | wrap all 79 lookup-array entries with counters per key + min / max vertex colour; read per frame in C1_1 and C1_4 | `[device+0xa0a]` array (after `0xfb828c0` builds it) | none | low (read-only) | 0.5 day |
| P0b | find the Hitman.ini key behind "VertexLight" / `DisableLight`, compare on / off screenshots of a guard under a lamp | none (ini) | - | none | 0.5 day |
| P1 better character lighting | colour remap in the 0x100-family wrappers (ambient floor from ZENVIRONMENT, contrast, warm / cool) as a c47gfx option | lookup-array entries 0x100 / 0x101 / 0x108 / 0x120 / 0x121 | ZENVIRONMENT objects | low | 2-3 days |
| P2 better CPU shadows | soften the existing shadow polygons (draw-mode texture / alpha ramp), direction from the nearest CastShadows light if the engine doesn't already | shadow draw-mode rasteriser entry; `0xfd8d260` | light objects | low-medium | 2-4 days |
| P3 stencil volumes for characters | capture caster polygons per object (vfunc 0x38c marker), silhouette, extrude from light, stencil pass at the end of the 3D view | per-polygon + 0x38c + EndView slot 0x38 | lights, stencil pixel format | medium-high | 1-2 weeks |
| P4 per-pixel scene light (optional) | GLSL replacing the fixed env for the rasterisers (normals from `dFdx` / `dFdy`, lights as uniforms) | lookup array (wrap → bind program) | lights | high (immediate mode + ARB programs) | 2+ weeks |

## RE items (static or 1 game slot)
1. Bounds of the device function around `0xfb74480` (slot 0x2c?) and the polygon record layout at `ebp-0x64`
   (vertex count at +4? the 0x3c-stride records at `[0xfbb2df8]`).
2. Vertex position space (world vs eye) in the immediate path.
3. "VertexLight" checkbox → ini key; default value.
4. `0xfd8d260`: which light the shadow projection uses; which rasteriser key draws the shadow.
5. Is vfunc 0x38c (CalcLight) called immediately before each object's polygons (needed for object tagging)?
6. Which objects take DrawGeom (flag 0x200000).

## Correction for graphics-research.md
§1.4 / §7 / §7b say there is no lightmap unit, no multitexture, no second texture coordinate set and no per-vertex
colour. Those statements hold only for DrawGeom. The main path is the 79 immediate-mode rasterisers above: they use
glMultiTexCoord2fvARB (GL_TEXTURE1 = lightmap), a two-pass multiply fallback, and glColor3fv / 4fv per vertex. The
light data is in the level: lights as objects, lightmaps in Pack.LGT.
