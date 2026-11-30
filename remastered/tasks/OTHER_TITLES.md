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

## Packers (Detect It Easy 4.0.0, J:\Tools\die_4.0.0, 2026-11-30)
hitman2.exe and HitmanBloodMoney.exe: **PECompact 2.78a** (a commercial exe compressor, not copy protection);
HitmanContracts.exe: plain MSVC 6 build (D3D8, OpenGL, EAX, Bink). None of the three references Steam (no
steam_api, no SteamStub) - Steam only installs / launches them. Clean way to read H2SA / BM code if ever needed:
let the game decompress itself and read its memory image (no unpacker tool).

## Animations: C47 and Contracts share the ANM container (2026-11-30, `tools/scratch/anm_compare.py`)
- C47: `Pack.ANM` / `PackRepeat.ANM` (+ global `Repeat.ANM`) = chunk tree (c47spk.read_chunk), root tag 'ANM'.
  `.mor` files are TEXT facial morph tracks (Blink / Talk / expressions per animation) - the engine maps a .mor
  request to .anm (ZSysFile::GetRelativePath). Full Pack.ANM exists in mod/handmade levels (c47edit saves them).
- Contracts `*_MAIN.ANM` parses with the SAME reader: root 'ANM', numeric subchunk tags.

| tag | C47 | Contracts |
|---|---|---|
| 10 | animation set per skeleton (path, e.g. Skeleton 01 = 47), kids tag 9 = one 132-byte record per animation: name inline, then numbers (0xf0 duration?, 0x1d = 29 bones, flags c001000d, offset into tag 5) | set per character (`_Anims\Hero\Hero` = 47), one kid = offset table (228 entries) |
| 4 | bone names: Ground, Bip01, Pelvis, Spine, Spine1, Neck, Head, R/L Clavicle, UpperArm, LowerArm, Hand, Finger0-2, L/R Thigh, Calf, Foot, Toe, Ground_1 (30, 3ds Max biped) | 52 bones GROUND, PELVIS, SPINE, SPINE_1, NECK, HEAD, LEFT_/RIGHT_ CLAVICLE / UPPER_ARM / FOREARM / HAND / FINGER_0..4 (x3 joints) / THIGH / CALF / FOOT / TOE, then 500+ animation names |
| 5 | keyframe data (~500 KB) | keyframe data (~500 KB) |
| 6/7/8 | 7-entry multi tables | same 7-entry multi tables -> probably the same codec |
| 11 | facial morphs | other |
The skeletons are the same body: bones map one to one (C47's Bip01 root and Contracts' extra fingers aside).
Contracts' 47 has a full CROUCH set: Crouch_Forward / Backwards / Strafe_Left / Strafe_Right / 4 diagonals /
Turn90_Left / Right, Crouch_Ambient (idle), Crouch_Rise, Pick_Up_Crouch, kneeling shooting poses (+ his Sneak_*).
CROUCH WALK PLAN: decode the keyframe codec from C47's own reader (HitmanDlc, ZStdLib Zanimfile.cpp - 13 refs to
its source path in the decompile), read Contracts' crouch clips, retarget bone by bone onto Skeleton_01, write
them as C47 animations (new records in 47's set, or replacing his Sneak_* slots - C47's player slots map: FIXES
"Crouch-walk"), then sneak = crouch. Shippable only as an install-time conversion from the player's Contracts copy.

## Saves (owner asked 2026-11-30)
Contracts' design (its exe names ZSaveGame / ZLoadGame, e.g. `?SaveZShotActivateList@@YIXAAVZSaveGame@@@Z`):
every object class writes its own state. Save slot N = files N.1 (57 B), N.2 (~10 KB), N.3 (~285 KB) + N.blap
("Header"); each = 20-byte header [compressed size, uncompressed size, 6, uncompressed, compressed] + a raw-deflate
stream at offset 21 (zlib wbits -15). N.3 unpacks to ~1.7 MB of serialised objects: actions (ZGEOM_Action, door
"Open door" / keyhole state), inventories (ZGEOM_Inventory), animation states (ZGEOM_MatPosAnim / ParamAnim /
ZSTDOBJ_VertAnim, characters' current animation e.g. Stand_Relaxed), rigid bodies (ZGEOM_QRigidBody), sounds.
C47 has NO such machinery (its "savegame" strings = the profile Hitman.sav), so C47 keeps checkpoint-by-replay
(checkpoint.rs). Contracts' list = what to add next, in order of payoff: living NPCs' positions + current state
(alerted / routine), doors (open / locked), dropped / picked-up world items, alarms.

Also worth a look: Contracts has a crouch (C47 has none; parked in FIXES "Crouch-walk") - its animations, if the
skeletons match, could feed that feature (again built from the player's own copy, not shipped).
