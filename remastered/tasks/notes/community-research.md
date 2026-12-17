# Community research: Hitman reverse engineering (2026-12-17)

Read-only survey. Nothing was run, built or installed. Clones live in `J:\downloads\hitman-research\<name>\` (shallow, untrusted).
Search was GitHub topics/org pages plus web search; VOGONS, PCGamingWiki, Nexus and Steam guide pages returned 403/429 to the
fetcher, so BurntShrimp's ASI and nemesis2000's fixes are known only from search snippets (see "Not verified").
No Codename 47 (2000) engine hooking project exists besides ours: everything else is Silent Assassin, Contracts or Blood Money.

## Quick table

| Project | Game | What | Licence | Activity |
|---|---|---|---|---|
| VictorG238/Hitman2Enhanced | Hitman 2 | d3d8.dll proxy fix pack, very well documented RE | MIT | 1 star, 5 commits, Nov 2026 |
| VictorG238/ContractsEnhanced | Contracts (Steam 1.0.0.175) | same author, engine-camera widescreen/FOV, timer | MIT | Nov 27 2026 |
| ReGlacier/ReHitman | Blood Money (Gen 1) | full source-level decompile, 76 stars | none in repo (treat as all rights reserved) | active, Dec 2 2026 |
| Stenda-Group/Requiem | Blood Money | remaster mod: fps fix, gamepad, post FX, tint | none in repo | 2 stars, Dec 8 2026 |
| bassobr/ReContracts | Contracts (GOG build) | dinput8.dll mod, Vulkan, gamepad, widescreen; HOOK_INVENTORY.md | MIT | Dec 7 2026 |
| AdrienTD/c47edit | Codename 47 | scene editor; `classes.json` = C47 class/property DB | GPL-3 | last commit Mar 2025 |
| Teariok/unity-hc47 | Codename 47 | Unity SPK importer (tree, names, positions, meshes) | GPL-3 | 2020 |
| AlexKimov/hitman-file-formats | C47 / H2 | 010 Editor templates ANM, SPK, DXT, LGT, PAL, WAV, LOC, TEX | MIT | archived 2024 |
| ReGlacier/BMEdit (+HBM_GMSTool, HBM_PRPTool, GlacierPropertiesExtractorIDAPlugin) | Blood Money | level editor, GMS decompiler | MIT (BMEdit) | Dec 2025 |
| pavledev/GlacierTEXEditor | H2, Contracts, BM | TEX import/export (DXT1/3, RGBA, PALN, I8, U8V8) | none | 2021 |
| minexew/Freedom | Freedom Fighters | python dumpers: BUF, GMS, LOC, PRM, TEX, ZGF | none | 2018 |
| x1nixmzeng/Hitman2Loc | Hitman 2 | LOC converter (C#) | none | old |
| Darithos/h2sa-arsenal-editor | Hitman 2 | weapon/ammo table editor, byte-exact in-place edits | MIT | 0 stars |
| heaven-hm/GameReComp | generic | AGPL PE-to-C recompiler pipeline; "verified playable games: 0"; targets BM issue #21 | AGPL-3 | skip |

## Hitman2Enhanced (https://github.com/VictorG238/Hitman2Enhanced)

What: fix pack for Hitman 2 (Steam 1.0.0.277 and retail 1.0.0.265). Fixes: custom fullscreen resolutions, 640x480 menu scaling, frame
limiter, game-clock fix, F10 settings overlay (resolution, FOV 70-130%, fps cap), HD fonts rebuilt from the user's own TEX/PRM/ZGF,
experimental keyhole mouse look and fire-axe fix. Heavy documentation discipline (CONFIRMED / INFERRED / OPEN tags, function registry,
EXP-nnn experiment logs). The repo has CLAUDE.md/AGENTS.md: it is AI-assisted, same as ours.

How: a `d3d8.dll` proxy (not an ASI). Code patches are done in memory with exact byte-context checks and a SHA-256 gate on the exe, so unknown
builds stay untouched. Addresses are ported between builds by masked-signature search (rel32 and absolute operands masked, unique hit required).
Hooks are `WriteCall` redirects of single call sites. Same family of tricks we use.

Useful for us:
- **Game clock truncation (the fps decoupling lesson).** Per-frame timer (thiscall on the sys-interface object, H2 0x4179F0): QPC delta / freq,
  clamped to 1.0 s, smoothed `0.7*old + 0.3*new`, clamped to 0.1 s (so below 10 fps the game runs slow-mo), times a time-scale field, stored as float
  dt at `[sys+0x2C]`; then `[sys+0x28] += _ftol(dt*1024)` (integer clock in 1/1024 s). `_ftol` truncates, so ticks/frame = trunc(1024/fps): 99.6% speed at
  60 fps, 98% at 144, 70% at 360, and the clock STOPS above 1024 fps (menus/Esc/cutscenes break at 3000 fps). 139 of 649 `_ftol` calls in the exe convert
  `x*1024`, so other consumers truncate too (running animation breaks above ~1024 fps). Fix: keep the fractional remainder between frames
  (`acc += dt*1024; n=floor(acc); acc-=n`). Contracts has the identical code (0x41E1F0, field offsets +0x28/+0x2C/+0x50 freq/+0x1951 scale); both repos
  confirm it at 30/60/144/240/1500 fps to within 0.1%. ACTION: check whether C47's engine (EngineData / System.dll) has the same
  `trunc(dt*1024)` clock; if so the same accumulator fix applies, and it explains drift at 144+ fps. Our own tests at 30/120/165 fps would show it as a
  clock rate below 1.0.
- **Present-paced frame limiter** (QPC deadlines + waitable timer, reset schedule after an overrun). Their note: it paces frames but does not fix simulation.
- **Frame-rate issues are in the sim, not just the clock**: they list unresolved per-frame conversions in animation, audio and input.
- **Intermittent scene-load crashes in the engine, same family as ours.** GB-008/009/011/012: crashes ~3-5 s into a mission or save load, also in the
  UNMODIFIED game (0xC0000409 fast-fail in ntdll, AV at hitman2.exe+0x212645 `cmp ebp,[ebx+9]` on an invalid object, int3 at +0x1B8B5E in an
  "engine container consistency check"). Never root-caused; one hypothesis was a memory scan allocating huge buffers (our "ds free ok" then
  EngineData+0xc1e1 crash is a use-after-free-looking object, which fits "method on an invalid object"). Lesson: ReadProcessMemory-style
  scans and big heap buffers during a load are suspect; keep scene-load hooks allocation-free.
- **Config keys the renderer reads** (H2 RenderD3D): RefreshRate, GammaValue, DisableVSync, Antialias, Anisotropy.
- **File formats (docs/FILE_FORMATS.md, H2 scenes):** scene `.ZIP` members `.ZGF .SUP .BUF .GMS .TEX .SND .LOC .OCT .SGP .RMC .RMI .PRM`. `.GMS`/`.ZGF` are
  compressed as `u32 inflated, u32 stored, u8 0, raw deflate`. `.TEX`: u32 offset to a 2048-slot u32 entry table; entry = u32 size, reversed 4-char tag
  (`NLAP`=PALN, `1TXD`=DXT1, DXT3, RGBA), index, w, h, mips, name, mip data; palettised end with ARGB palette. `.PRM` font tables with 20-byte glyph
  records. Matches AlexKimov/Freedom/GlacierTEXEditor findings. H2 differs from C47 (C47 uses SPK, LGT, PAL, DXT) so do not assume equality.
- **Gamepad/keyhole**: H2 mode-3 scope camera only rotates when `UseGameController` is set (a config flag at sys+0x60), i.e. the PC engine has a
  half-dead console controller path. C47 notes (re-controller.md) say C47 has no joystick code at all, so nothing to reuse.
- ZWINDOWS is a window-list class with get/set slots; menu centering in ~15 places; menus are a fixed 640x480 box. Same ZWINDOWS family as our UI work.

## ContractsEnhanced (https://github.com/VictorG238/ContractsEnhanced)

Same author, Steam Contracts 1.0.0.175 (exe SHA-256 189f8ce2..cd702). Very detailed FIXES.md. Interesting parts:
- **Widescreen the right way.** Matrix-only Hor+ at SetTransform failed: culled scenery appeared at the edges, skinned bodies were not corrected, 3D menu logo
  cropped. They patch the engine camera instead: camera packet ctor 0x623A50 copies angle `[cam+0x58]` to `[packet+0x104]` (patched at 0x623A81), aspect helper
  0x6CEC10 returns `0.75*w/h`, packet `+0x124` is a vertical scale, frustum builder at vtable slot 0x720934 (0x4378F0) is wrapped to widen the camera's own
  clip planes, level-of-detail half-angle constant 0.588176 rad at 0x73D920 is scaled, and the portal (room gate) screen-to-camera calls (0x6C22E0) are
  widened. HUD is drawn with the gameplay camera, so it needs the stock lens: they draw identity-world, ZFUNC=ALWAYS draws with the stock projection.
  Lesson for C47 FOV 125: culling planes, LOD angle and room-portal clipping all read the authored FOV; widening only the projection leaves holes
  at the edges (sky/fog where walls continue). Check that our FieldOfView=125 path also widens C47's clip planes and portal tests.
- **Contracts projection**: gameplay camera 67.4 deg horizontal, vertical derived (Vert-). `m11=1.499437`.
- **Contracts resolution plumbing**: `Resolution` key parsed into sys+0x71/+0x75, window setup 0x6D1380, CreateDevice params copied at 0x5E3BF8. Both
  renderers are linked into the exe (CreateD3DDll / CreateOGLDll), the DLL names are stale strings.
- **Timer** at 0x41E1F0 identical to H2 (see above).
- **Gotchas**: Windows `apphelp.dll` shim can sit between the caller and a module named d3d8.dll, so return-address checks must skip it.
- Settings overlay (F10) is GDI text into a power-of-two texture drawn in the D3D8 proxy. Useful pattern if we ever want an overlay without hooking the engine UI.

## ReGlacier/ReHitman (https://github.com/ReGlacier/ReHitman)

Blood Money (build `blood-build3-20060616-26123`), full decompile into C++ using IDA/Ghidra plus PS2 debug info (.mdebug symbols from the PS2 build; this is
why the names exist: ZSTL, ZSysInterface, ZGEOM, ZROOM, ZCAMERA, ZRender*, ZSysInput, ZEngineDataBase...). 76 stars, active. No LICENSE file in the clone,
so read it for facts, do not copy code. Engine-wide structures usually carry `RE_VERIFY_SIZE/OFFSET` checks: field layouts are reliable.
Useful for us, with the warning that BM is a later Glacier (D3D9, different layouts); names and concepts carry over to C47/H2 but offsets do not:
- **Fog.** `ZCAMERA` has `BackCol`, `m_fFogNear`, `m_fFogFar`, `bFogEnabled`. `ZCAMERA::PostLoad` calls `ZROOM::SetFogColor` which re-reads the scene
  value `CameraBackgroundColor` (GetSceneCom()->GetVal) and swaps R/B into the room fog colour. Render side: `ZRenderWintelD3D::SetFog(near, far, color)`
  stores globals g_dwFogColor/g_fFogNear/g_fFogFar and sets linear table fog (legacy render states 36/37). `CCameraFog` event samples fog at a position. So in
  Glacier the fog colour is NOT an independent level setting: it is the camera BackCol / scene `CameraBackgroundColor`. For our per-level fog colour:
  setting the camera BackCol (or scene value) and letting the engine call glFogfv may be cleaner than overriding glFogfv, and would also tint the clear colour
  so the sky/void matches the fog. See c47edit entry for the C47 equivalents.
- **Gamepad**: `ZGameControlWintel` uses DirectInput (DIJOYSTATE2), range -999..999, axes scaled 0.001001, radial dead zone 0.3 (device default 0.27):
  `if mag < dz: 0; else scale = (mag-dz)/((1-dz)*mag)` with `scale = 1/mag` when mag>=1 (radial, rescaled, clamped). Compare with our broken left stick:
  apply the dead zone to the vector length, not per axis, rescale so output starts at 0 at the edge of the dead zone.
- **Animation**: `Header::TIME_SCALE = 0.04` (25 anim frames/s), blend time = BlendFrames*0.04, header flags ZHM_HAS_BONES/STATE/QUATS, `StreamPacker` for
  packed quats, `ZKeysDepack`, bone IDs EBoneID, `ZHumanState`, `ZPoseCollection`, IK. Good vocabulary for our ANM port (anm_crouch_port.py), but the BM `.anm`
  layout differs from C47's; the forum thread says ANM covers Codename 47 and BM with different versions.
- **Debug console**: `CConsole` with command completion, history, `ZDebugCommand`, `ZDebugFloat/Int/FloatRef/IntRef` (named tweakables), `ZMemReadOut`.
  C47 may have the same debug registry; search System.dll/EngineData for "disableCUI", "enableCUI" and ZDebugCommand names (ReContracts calls console
  `disableCUI` / `enableCUI` to hide the HUD in Contracts: if the same command string exists in C47, it is a free "hide HUD" switch).
- **Platform/time**: `ZSysInterface` fields `m_fRealTime`, `m_pEngineData->m_pRoot`; `ZEngineDataBase` owns scene com, root, paused flag (H2: `IsPaused` mov al,[ecx+0xB9C]).
- **Docs of properties**: `GlacierPropertiesExtractorIDAPlugin` (ReGlacier org) extracts RTP property declarations from the exe. Idea: the same trick on C47
  would yield the full property tables that c47edit's `classes.json` only partly has.
- Third-party code bundled (STLport 4.6.1 as `stlp::`, zlib, libvorbis, ImGui): shows the original STL was STLport, relevant when reading containers in memory
  (std::map/vector layouts in C47 follow STLport 4.x, not MSVC).

## Requiem (https://github.com/Stenda-Group/Requiem) - Blood Money remaster, closest in spirit to ours

No LICENSE file in the clone: read for ideas only. Not affiliated, Steam build 26089. Contains a mod SDK and launcher.
- **fps fix, collision-step cancel** (src/requiem/Movement.cpp): the engine cancels the player's step when collisions let him cover < 1/5 of the wanted step;
  part of the collision push-back is step-length independent, so at >60 fps (smaller steps) the ratio drops below the threshold and 47 sticks in doorways.
  Fix = scale the threshold with dt (`BLOCKED_RATIO * max(0.9, dt/STEP)`), only for the player. Lowering it further let him clip through elevator hatches and window
  sills. Worth testing for C47 at 165 fps (our "movement-020" notes already saw 5.5x faster turning at 165 fps; similar dt coupling in collision).
- **Gamepad** (src/requiem/Gamepad.cpp): left stick -> 8 digital keys (key per axis beyond 22.5 deg, dead zone 0.3 in missions / 0.6 in menus, run at magnitude > 0.92);
  right stick -> synthetic mouse counts: `Shape(v, dz=0.2) = sign * ((|v|-dz)/(1-dz))^2` times speed*dt, and **Y is scaled to 0.75 of X**. ReContracts uses the
  same ideas: look dead zone 12%, squared curve (exponent 2.0), Y factor x0.04 vs x0.05 deg (0.8), aim slow 40%, move dead zone 25%, run threshold 90%.
  Directly addresses our oversensitive right-stick Y (use 0.75-0.8 Y factor + squared response) and the broken left stick (radial dead zone + digital 8-way or
  true analog if the engine reads analog).
- **Post FX grade** (src/requiem/Post.cpp `Grade()`): lift shadows `0.025*(1-l)^3`, roll off highlights above l=0.6, saturation 1.06, shadows cooler `(0.985,1,1.025)`,
  lights warmer `(1.025,1,0.975)` blended by smoothstep(0.15,0.75,l). README claims "each level's dull tint can be toned down" (we want the opposite: more tint).
- **Instinct** (grey world, outlines through walls), **photo mode**, free camera/noclip with the view clamped to the level, "never in the white void" (so a void colour
  exists), wireframe developer view.
- **Pattern.cpp**: pattern scan with `??` wildcards, so mods survive across builds; falls back to disabling features that cannot be located (and logs which).
- **Suspicion/trespass UI** as in later games, guards walking 47 out, live Silent Assassin rating with per-cause display: design reference for our badass-rating and notoriety work.

## ReContracts (https://github.com/bassobr/ReContracts) - Contracts GOG build, MIT

dinput8.dll proxy with MinHook. `docs/HOOK_INVENTORY.md` is the most useful single file: ~43 hooks with Contracts GOG addresses (exe `0x4091141b`), grouped as
Import / Data / Patch / Before / After / Gate. Highlights:
- Hook forms to adopt: **Gate** (feature off -> original path bit for bit, feature on -> reimplementation), explicit trampolines (MinHook/HDE32).
- **Draw distance**: `ZCAMERA_MainCameraControl::Update` 0x4C18A0 far plane multiplied by `DrawDistanceScale`; README says it scales "the main camera's far plane and with it
  the fog". LOD thresholds table 0x73DA50 scaled once at start. Matches our re-draw-distance.md idea: far plane and fog are tied.
- **Shadows**: caster limit `mov dword [esp+0x18], 8` imm patch, shadow map size push 0x80 imm patch (128 -> N).
- **FPS**: at 120 fps (VSync) enemies "shot wildly past the player", at 60 they aimed again; the package ships FpsLimit=60. Supports our rule: old games cap at 60 (30 for C47?),
  but C47 must work at any fps.
- **Gamepad** via SDL3 on the game's own action map (before/after `ActionMapUpdate` 0x408AA0), rumble from `ZSysInput::PadEffect*`, gyro aim, inventory ring on left/right.
- **Saves** are `Save\<slot>.blap` with sections `.1 .. .3`; save backup rotation by hooking SaveGame's first write. (Fits our saves work; `.blap` is the same name as H2's.)
- Post filter: weapon depth fix (first-person weapon blurred into sky by DOF: overlay depth quad 0.95 -> 0.9999). Relevant if we do DOF on C47 first-person.
- Note it only supports the GOG 2004 build; Steam is a different (2013) build. Same story as C47 GOG vs older builds.
- Contains `LEGAL.md` with a sane "no game files, build check, in-memory only" statement we can mirror in our release notes.

## c47edit (https://github.com/AdrienTD/c47edit) - the C47 scene editor, GPL-3

Only C47-specific open tool. Parses a level ZIP's `Pack.SPK` into chunks (`KPS` header; chunk tags PSCR, PROT, PCLP, PVER, PFAC, PFTX, PUVC, POSD, PMTX, PEXC, PNAM, PHEA,
PDAT, PDBL, ANDS, WAVC, SNDC, SETC, MTLS, MMPS, ROMS, SNDR, MATL, MTLV, PTXI, PZFI, DLCF), has an object tree, ZGEOM matrix/position editing, textures via libsquish, audio.
**`classes.json` is a database of 74 C47 geom classes** (name, base, id, byte size `num1`, flags `num2`, property string):
- `ZGEOM` (84 bytes): `double Position[3]; double Matrix[3][3]; char* Routs; enum Create={ROOT,CLIP}; Script ZGeomScript`. (C47 uses doubles; BM uses floats.)
- `ZCAMERA` (482 bytes, base ZGEOM, id 3): `double Near=0.1; double Far=3000; long BackCol[3]; double m_TargetLen; double FOV; long TargetWindow; long TargetSubWindow;
  long WindowListPri=1000; enum Aspect={NORMAL,WIDESCREEN}; BOOL bFogEnabled=true; float fFogNear=0; float fFogFar=0`.
- `ZENVIRONMENT` (160, base ZLIGHT): `float AmbientColor[3]; bool AmbientEnable; bool FogEnable`. `ZLIGHT`: FarRange, NearRange, Color, Multiplier, CastShadows, Local, ParentBound.
- Also ZROOM, ZPICOBJ, ZSNDOBJ, ZGATE, ZCHAROBJ, ZITEM*, ZWINDOW*, ZPathFinder, ZSTDRIGIDBODY, camera classes (CSniperCamera, CBinocularCamera, ZMIRRORCAM, ZREFRACCAM).
Useful for us:
- Our tasks/notes grep found no mention of `BackCol`, `fFogNear` or `bFogEnabled`: the **per-camera fog near/far and BackCol (RGB, long[3])** are level data
  properties of ZCAMERA. With the BM logic (fog colour comes from the camera/scene background colour) this is the likely source of the white jungle fog:
  a green BackCol (and possibly `fFogNear/fFogFar`) in the level's camera object, or an override at the glFogfv site fed from it. A build-step edit of the camera
  BackCol per level is zero-risk compared with an engine hook, and our level editor/handmade pipeline already edits SPK values.
- Class sizes (`num1`) give instance sizes to sanity check our hook structs (e.g. ZCAMERA 482 bytes).
- GPL-3: reading and porting knowledge is fine; do not paste code into our no-licence/our-own plugins without deciding the licence consequence.

## Teariok/unity-hc47 and the Medium write-up (page blocked, 403)

Unity importer for C47 SPK: object tree, names, positions, meshes. Missing: texture/UV, orientation, character meshes. Tip from README: hide objects named
"insidebound", "gate", "backdrop" to see a level (these are the invisible room/gate/backdrop geoms). The search snippet says the author used c47edit's header
parser to name flags. Mostly overlaps with what we already do.

## Format tools worth knowing (all read-only for us)

- **AlexKimov/hitman-file-formats** (MIT, archived): 010 templates for C47 `ANM` (header `MNA` sig, tables of 4-char animation names with two positions each,
  7 groups of 133/189/153/142/193/66/65 + small groups), `SPK` (`KPS` header, chunk table), `DXT`, `LGT`, `PAL`, `WAV`; H2 `LOC`, `TEX`, `SGP`. Incomplete (uses
  hard-coded counts) but useful cross-check for tools/anm_crouch_port.py.
- **Freedom (minexew)**: Python dumpers for Glacier GMS/PRM/TEX/LOC/ZGF/BUF; notes that GMS holds entities and function names for script; ZGF is a compressed font collection (matches H2E).
- **GlacierTEXEditor (pavledev)**: C#, TEX <-> DDS/TGA/PNG for H2/Contracts/BM, includes a stock DirectXTex wrapper; good reference if we upscale Contracts TEX (not C47's DXT/LGT).
- **Hitman2Loc**, **BM LOC tools** (archive.org): LOC conversion; **HBM_GMSTool / BMEdit**: GMS scene decompile/compile, PRP; BM only.
- **h2sa-arsenal-editor**: H2 weapon/ammo templates are stored per level ZIP (27 weapon templates x 8 stats, 15 ammo x 5), ammo shared per calibre, reload time baked into animation
  keyframes, penetration depends on a calibre enum plus door bitmask plus exe logic, float 0.01 stores slightly under 0.01. Writes in place, same size, with .bak and JSON presets of
  only the changed values: a good safety model for our own tool edits.
- Forum thread (hitmanforum "Classic Hitman Modding Thread"): format table: ANM (C47, BM), AMS (Contracts, unknown), GMS, LOC, MAT, OCT, PRM, PRP (BM), RMC/RMI (room collision/inside trees),
  SGD, SGP (sound graph), SND, SPK (C47), PAL/LGT/DXT (C47), SDL (C47 scripts), SUP, TEX, ZGF; tools: Glacier TEX Editor and LOC tool for Contracts at
  download.elberethzone.net/hmc/, Ingvar's in-progress "Codename 47 modding guide", AkaneTutszulor's stopped Contracts free-camera mod, Ingvar's C47-vs-H3 fog test.

## Not verified / blocked

- BurntShrimp's Contracts DirectX fix ASI (PCGamingWiki file 3537, VOGONS threads 1346338/1274968/1364362): from snippets only. It scans memory and patches two byte sequences
  (NOPs) so OpenGL-only effects (fog under lamps, moving sea water, sky, waterfall in the menu) work on the DX renderer. Source reportedly in the 7z. Defender flagged some builds.
  Needs a manual download; it is the best lead for "why Contracts effects exist only in GL" (the D3D path has code that skips them; likely a flag/branch in the same renderer
  functions Contracts Enhanced documents).
- nemesis2000's widescreen fixes (h2w/h3w) and ThirteenAG Ultimate ASI Loader: not fetched. ContractsEnhanced's notes say Contracts Enhanced replaces the "matrix" approach those use.
- Others seen but out of scope (Glacier 2 / Hitman 3 / Absolution): RPKG-Tool (81 stars), Hitman-Hashes, io_scene_glacier, G2WwiseDataTool, HitmanAbsolutionSDK, praydog/GlacierGenny,
  Peacock (724 stars), ZHM Mod SDK. No decompile of Silent Assassin / Contracts / C47 exists publicly.
- hitman-blood-money-vr (andreystashev) and Hitman-BloodMoney-utf8 mod: BM only.

## Risks seen

- No malware flags in any clone: no executables except test fixtures and vendor DLLs (GameReComp test PE fixtures, ReHitman d3dx9_27.dll, GlacierTEXEditor NuGet packages). Nothing executed.
- GitHub search surfaced `Caveunderstare19/Hitman-Woa-2026`, a "Silent Installer / Mega repack": avoid (classic malware pattern). Not downloaded.
- BurntShrimp's ASI: some earlier builds triggered Defender; latest said to be clean. Inspect source (included) before use, and ours must not bundle it (AGENTS rule 6: link instead).
- Licences: GPL-3 (c47edit, unity-hc47): do not copy code into our plugins; AGPL-3 (GameReComp): ignore. No licence file (ReHitman, Requiem, GlacierTEXEditor, Freedom, Hitman2Loc):
  all rights reserved by default, facts and ideas only. MIT (H2E, ContractsEnhanced, ReContracts, hitman-file-formats, BMEdit, arsenal editor): reusable with attribution, but still different game builds.
- H2E/ContractsEnhanced/ReContracts are AI-assisted; their CONFIRMED tags are mostly backed by logs, but some addresses are provisional (marked with `?`). Treat as hypotheses until tested on our build.
- Do not upload game data: none of these projects needs it and ours must not send any.

## Ranked ideas to try

1. **Per-level fog colour via ZCAMERA `BackCol` (and `fFogNear/fFogFar`) in level data** (c47edit classes.json + BM `ZROOM::SetFogColor`). Make the jungle camera BackCol green, rebuild, check the GL fog colour
   follows. Hook-free; falls back to the glFogfv override only if the engine ignores it. Also check scene value `CameraBackgroundColor` in the scene db.
2. **Check C47's frame clock for `_ftol(dt*1024)` truncation** (H2E/CE timer). Find the QPC caller in C47's System.dll/EngineData, measure the clock rate at 30/60/120/165/240 fps in headless runs (value should
   be 1.0). If it is low, apply the fractional-accumulator patch at that one call site; also look for the other 139-style `x*1024` conversions (animation, input).
3. **Gamepad shaping from BM/ReContracts/Requiem**: radial dead zone with rescale (0.3 move, ~0.12-0.2 look), squared look response, right-stick Y at 0.75-0.8 of X, left stick either 8-way digital with
   run threshold 0.9 or true analog via the engine's walk-speed input, speed scaled by real dt. Fixes both current complaints.
4. **Widen clip planes, LOD angle and portal tests along with FOV** (ContractsEnhanced `aspect`). At FOV 125 verify edge pop-in (missing walls/sky at screen edges) and find the C47 equivalents of the
   camera frustum builder, LOD half-angle constant, and portal screen-to-camera.
5. **Player collision-step cancel is frame-dependent** (Requiem Movement.cpp): test C47 doorway sliding at 165 fps vs 30 fps; if it sticks, scale the "blocked" ratio threshold with dt for the player only.
6. **Hide-HUD / debug console**: look for `disableCUI`/`enableCUI` (ReContracts) and ZDebug* named tweakables in C47's strings; a free screenshot/video mode and possibly runtime fog/FOV tweakables.
7. **Hook hygiene**: SHA-256 gate + masked-signature search + "Gate" pattern (original path bit-exact when a feature is off) + Pattern scan fallback that disables the feature and logs (H2E, ReContracts, Requiem).
8. **Scene-load crash**: keep all load-time hooks allocation-free and avoid scanning process memory during loads (H2E GB-009 hypothesis); log first-chance exceptions with module offsets (H2E proxy does, up to 24).
9. **Grade pipeline**: adopt Requiem's lift/rolloff + shadows-cool/lights-warm structure as a base, but multiply our per-level tint with a user "strength" slider allowed above 100% (Requiem only tones down).
   For jungle, apply the tint in linear before saturate and tie it to the fog colour from idea 1 so far haze and grade agree.
10. **Contracts effect restore (GL vs D3D)**: when the BurntShrimp ASI source is obtained, diff its two patches against the GL effect code to learn which branch the D3D renderer skips; relevant to any Contracts
    animation/effect port and to our fog work. Needs a manual download (blocked here).
11. **Save/backup patterns**: ReContracts rotates save backups on first write of a slot (`.bak1..3`), h2sa-arsenal-editor keeps `.bak` + same-size in-place edits. Both fit our saves-solid goals.
12. Optional: publish our own RE notes in the same CONFIRMED/INFERRED/OPEN style; the community (ReGlacier Discord, hitmanforum, VOGONS) would be the audience for C47-specific structures
    (nobody else documents the 2000 engine's runtime).
