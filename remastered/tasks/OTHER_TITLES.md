# The later Glacier games as reference (2026-11-30)

The owner's own copies (Steam) are in `C47/other ioi games/` - LOCAL ONLY: git ignores the folder, the fork
backup never walks it, nothing from it is ever uploaded or shipped. Don't extract their files into tools/ or tasks/.

## Frame rate when running these games (owner, 2026-12-08)
- **Hitman 2 and Contracts:** uncapped they run at hundreds of fps, which makes them bug out. When testing them or capturing clips, cap them at **60 fps**, or **30 fps** if 60 still misbehaves. Use a driver or tool limiter (e.g. RTSS / dgVoodoo / the GPU driver's max-frame-rate), never a patch to their exes.
- **C47 (our mod):** the goal is the opposite. It should work properly at ANY frame rate; the owner loves how smooth it feels uncapped. A frame-rate-dependent bug in C47 is a real bug to fix, not something to cap away (lockstep tests at 30 fps stay a test tool only).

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

### Keyframe codec (decoded 2026-11-30, `tools/scratch/anm_decode.py`, `anm_walk_cmp.py`)
Source: HitmanDlc sampler FUN_0fe88200 (+ key unpack FUN_0fe88730, quat-length check FUN_0fe7c720, record dump
FUN_0fe87e40); constants from .rdata via `tools/scratch/pe_const.py`.
- C47 tag-9 record (132 B): 0x00 name (rest of 0x50 is garbage), 0x50 float[3] unknown, 0x5c small int unknown,
  0x60 first / 0x64 last source frame (NrFrames = last-first+1), 0x68 NrLinks (29 for 47), 0x6c fps (25),
  0x70 float[3] total root motion (= Ground position at last frame), 0x7c flags (idle c001000d, walk c0010003,
  run c0018003), 0x80 offset of the clip's bone table in tag 5.
- Tag 5 bone table: n, n offsets (in tag 5) of 32-byte bone headers: name offset in tag 4, rot keys offset (tag 7),
  rot frame->key bit array, rot key->frame bit array (tag 6), pos keys offset (tag 8), pos frame->key, pos
  key->frame, last local frame. Tags 6/7/8 have 7 multidata entries, but the offsets index the CONCATENATION of
  all entries (set 1's clips reuse bit arrays in entry 0): append new data at the end of the LAST entry.
  All 631 C47 clips in C1_2 decode this way (no negative radicand).
- Bit array: width byte w, entries MSB-first. Frame f: k = f ? frmkey[f-1] : 0; t0 = k ? keyfrm[k-1] : 0;
  if t0 != last: blend key k -> k+1 by (f-t0)/(keyfrm[k]-t0) (slerp / lerp).
- C47 rotation key 6 B: x = ((u0&0x7fff)-16383)/16128, y = (u1-32767)/32512, w = (u2-32767)/32512,
  z = +-sqrt(1-x2-y2-w2), sign = u0 bit 15; quat (x,y,z,w). Position key 8 B (a,b): floats with 20-bit mantissa:
  x = a&0xfffff000, y = b&0xfffff000, z = ((a&0xfff)|b<<12)<<8. Every bone has a position track (its local offset
  = bone length; constant tracks have 2 keys). Checks: all quats unit (radicand never < 0), walk/run first = last
  frame, joint steps < 25 deg/frame, symmetric bone lengths, Ground end = record root motion.
- Contracts: SAME bit arrays, same tag 6/7/8 split, different record and key encodings. Set kid = dword offsets of
  40-byte records in tag 5 (u16 index, u16 ?, u16 first, u16 last, u16 ?, u8 fps, u8 ?, u16 ?, u16 ?, flags,
  bone table offset, float[3] root motion, name offset in tag 4). Bone header variable: name offset (names have a
  1-byte bone-id prefix), dword ?, dword (lo16 last frame, hi16 type: bit 4 = no rot, bit 3 = no pos, low 2 bits
  rot format 1 = 4 x s16/32512 full quat, 2 = 4 x s8 /127 renormalised), then rot (key, A, B), pos (key, A, B).
  Position keys = 3 x float32. Only GROUND/PELVIS/SPINE carry positions (bone lengths live in the skeleton).
- Skeleton match (both games' Walk_Forward share root motion -149.41): Contracts PELVIS = C47 Bip01 * Pelvis
  (0.2 deg mean), Spine/Spine1/Clavicles/arms within ~1-2 deg mean, legs 2-8 deg mean (retouched clip), Neck/Head
  ~7-11 deg constant offset. So Contracts clips port bone for bone; Bip01 = PELVIS * inverse(C47 Pelvis rest),
  Pelvis = rest, positions of non-root bones copied from a C47 47 clip; fingers: C47's 3 from Contracts' 0/1/2.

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

## Crouch (hold Ctrl) - owner's design 2026-11-30: Space = C47's stock sneak walk, HOLD Ctrl = crouch walk (two
separate modes, like Contracts; Blood Money's own control map has `CrouchSneak=hold(kb,lctrl)`). Ctrl is unbound in
the owner's Hitman.cfg (Sneak = Space / scan 78).
Engine side PROVEN (headless, `test-results/handle_swap.png`): 47's animation slots are set up in HitmanDlc
0xfdddc60 as `slot = hero vfunc 0x690(name pattern)` (Std_Pose +0xae1, Sneak_Ambient +0x1001, Sneak_Forward*
+0x2711, Sneak_Backward* +0x27b5, Sneak_Left* +0x2859, Sneak_Right* +0x28fd, ...); vfunc 0x690 works at any time
(returns the same handle, 0 for an unknown name), and writing ONLY the handle dword switches what plays (Drag_Ambient
handle in the sneak-idle slot = bent drag pose; writing the original back restores it).
Plan: c47turn (or c47menu) at mission start: crouch handles = 0x690("RR_Crouch_*"); while Ctrl is held: force the
sneak state (hero+0x3034 bit 0x40000) and write the crouch handles into the 5 sneak slots; on release restore the
sneak handles and the player's own sneak toggle. Data side: tools/anm_crouch_port.py (Contracts Crouch_* clips ->
RR_Crouch_* in 47's Pack.ANM set), built from the player's own Contracts install.

## Code of all three games (2026-11-30)
H2SA / Blood Money decompressed with `tools/re/pe_memdump.py` (the game unpacks itself on a hidden desktop; image
copied from memory; dumps in other ioi games/_dumps, local only). `tools/scratch/glacier_strings.py` surveys them.
- H2SA (closest successor of C47) exports its save serializer by name: 103 `ZSaveGame` / `ZLoadGame` symbols
  (operator<< / >> for ZGEOM, ZGROUP, ZSTDOBJ, REFTAB, LINKREFTAB, TIMETYPE, matrices ...) = the blueprint for real
  saves in this engine family. ~96 MSG_ ids C47 lacks (CLIMBWALL / CLIMBWINDOW, ACTIVATEPIANOWIRE, SAVECURRENTINV ...).
  Its ANM records are a third variant (anm_decode can't read them yet).
- Contracts: ~101 MSG_ ids C47 lacks; console has r_fog / r_fog_far / r_show_frame_rate / ip_* switches.
- Blood Money: 1344 RTTI class names (best naming map), a cheat menu (MSG_SHOWCHEATMENU), DebugAnimPack, lockpick /
  keycard / door-lock messages, a text control map (HMControl={...}), crouch transitions (Stand_To_Crouch).

## ReHitman (Blood Money reverse engineering, read 2026-12-01)
Owner's pointer: github.com/ReGlacier/ReHitman (C++, no licence = reference only, never copy its code into the mod).
Shallow clone for reading: `J:\Tools\refs\ReHitman` (outside the repo). Target build: blood-build3-20060616-26123.
It is a hand-written SDK of Glacier 1 classes (field layouts + methods for Blood Money; C47 is an older version of the
same engine, so names and roles match even where offsets differ). Most useful for us:
- `Glacier/include/Glacier/Geom/` ZGEOM, ZGROUP, ZSTDOBJ, ZROOM, ZSNDOBJ, lights, ZBOUND: object tree layouts
  (debug overlay, saves, draw distance / rooms).
- `Glacier/.../Serializer`, `EventBase` (ZEventBase, ZLnkAction, ZLnkActionQueue), `CDoorBase`, `CInventory`,
  `Items`, `Fysix` (CRigidBody, COLI, SHitInfo), `IK` (ZIKHAND, ZLNKOBJ): saves v2, doors, items, physics / ragdoll,
  hand IK for first person.
- `BloodMoney/.../Engine/ZHM3Camera*` incl. `ZHM3CameraEventCameraClass` (event / cinematic cameras) and
  `ZHM3CameraConsole`: the F2 cinematic camera mode.
- `Game/CIngameMap.h`, `SMapGroup.h`, `SIconBase.h`: Blood Money's live in-game map (the owner's map redesign).
- `Game/ZActor.h` / `ZHM3Actor.h` (442 lines), `ZGuardQuarterController`, `SDifficultySettings`, `ZCheatMenu`,
  `ZCloth` / `ZClothTracker` / `ZHM3ClothBundle` (disguises), `ZTie` (the tie physics), `ZHM3DialogControl`.
- `DLL/DebugConsole`, the ImGui backend over the renderer, `Debug/Gizmo`: how they built an in-game debug UI.
