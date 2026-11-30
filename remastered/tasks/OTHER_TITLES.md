# The later Glacier games as reference (2026-11-30)

The owner's own copies (Steam) are in `C47/other hitman titles/` - LOCAL ONLY: git ignores the folder, the fork
backup never walks it, nothing from it is ever uploaded or shipped. Don't extract their files into tools/ or tasks/.

## What's there

| Game | Exe | Code readable? | Level data |
|---|---|---|---|
| Hitman 2: Silent Assassin (2002) | hitman2.exe, 0.9 MB, sections `.text`+`.rsrc` only = packed/protected | No (not unpacking DRM). RenderD3D/RenderOpenGL.dll are separate, like C47 | Scenes/*.zip |
| Hitman: Contracts (2004, exe rebuilt 2013) | HitmanContracts.exe, 3.8 MB, normal sections | Yes | Scenes/Cxx-y/*_MAIN.ZIP |
| Hitman: Blood Money (2006) | HitmanBloodMoney.exe, 1.4 MB, `.text`+`.rsrc` only = packed/protected | No | Scenes/Mxx |

GOG versions of these games are DRM-free if code reference for H2SA / Blood Money is ever needed.

Contracts vs C47 code: 1047 shared strings, 68 identical engine message names (MSG_ADDITEMTOINVENTORY,
MSG_CHANGECLOTHES, MSG_CANPICKUPITEM, ...) and 21 class names (ZCHAROBJ, ZExtCharObj, ZActionArbiter, ZOMNILIGHT,
ZWINDOWS, ...). Same lineage; Contracts' exe has no source paths (stripped). Useful for: how later Glacier does
things C47 does crudely (head look / turn threshold, crouch, body handling) - read the Contracts code for the
matching message / class, then implement in C47.

## Contracts level format (C02-1 = Beldingford Manor)

`C02-1_MAIN.ZIP` (20.8 MB): one file per kind, unlike C47's single Pack.SPK + .sdl scripts:
- `.TEX` 30 MB - textures; entries tagged `1TXD` (DXT1, reversed tag), names like `HMC_C02_Wood`
- `.PRM` 11.6 MB - geometry (mesh / vertex buffers)
- `.GMS` 0.5 MB - scene tree (compressed; header = unpacked size 0x1bcd18)
- `.ANM` 3.3 MB (`MNA` header), `.BUF`, `.OCT` (octree), `.LOC` (action / text names), `.SND`, `.ZGF`, `.SGP`,
  `.AMS`, `.RMI/.RMC`, `.SUP`
No plain-text AI scripts: the AI / mission logic is in the exe + data, so it cannot be "converted" - it has to be
written as C47 .sdl scripts.

## Porting Beldingford Manor (daytime) into C47 - plan

Rights: Contracts' assets can't go into the Nexus upload. Shippable route: the C47 installer BUILDS the level from
the player's own Contracts install ("requires Hitman: Contracts"), like other cross-game mods do.

1. Readers (Python): TEX (DXT1/3/5 + palettes -> PNG), GMS (scene tree: object names, transforms, mesh refs),
   PRM (meshes). Check by rebuilding the manor in Blender (headless, J:\GameDev\Blender) - renders = proof.
2. Daytime: relight in Blender (sun + sky), bake to the textures / C47 lightmaps (Pack.LGT).
3. C47 level: geometry into a new SPK (c47_transplant / insert_object), collision, rooms / culling, Pack.LGT,
   pathfinder boxes, 47's start, items, exits. Milestone 1 = walk around a static daytime manor in C47.
4. Mission: NPCs (C47 characters / skins), patrols and AI in .sdl, targets, objectives, briefing laptop page.
Size: weeks; step 1 is a few sessions and tells how hard the rest is (C47 engine limits: object / texture counts,
polygon budget of a 2000 engine).

Also worth a look: Contracts has a crouch (C47 has none; parked in FIXES "Crouch-walk") - its animations, if the
skeletons match, could feed that feature (again built from the player's own copy, not shipped).
