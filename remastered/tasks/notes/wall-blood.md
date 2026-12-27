# Blood on the wall behind a man who is shot (feature `wall_blood`)

Owner, 2026-12-25: "let's add blood splatter to walls from gunshots". Older note: decals behind a hit character, like
Contracts / Blood Money. Knives, garrote and falls are not part of it.

**State: runs in the game since 2026-12-26 (see "What the game runs showed").** [code] = read from the stock files, [level data] =
measured in them, [game] = seen in a test game, [guess] = not checked.

## What the player gets
- A gun hit on a living person (47 too) sprays blood on the first solid surface behind him along the bullet's line, up to
  **2.5 m** from the hit. Nothing there, or a surface that takes none: the floor just behind him (straight down, up to 2.2 m).
- Why 2.5 m: 2-3 m was asked. Beyond that a stain stops reading as his; Blood Money uses 3.5 m (re-bloodmoney-blood.md).
- Size = body part x gun x distance x Size percent. Half width: head 19 cm, body 14, arm / leg 10, unknown 12; gun factor =
  root(damage / 4), 0.8 to 1.6 (Beretta 3, Uzi 4, M16 5, Desert Eagle 10, sniper rifle 12, shotgun 20 [level data]); 45 % smaller at full
  distance; +-12 % at random. At a slant up to 2.5 times longer, along the bullet's way.
- 1 to 6 small drops round it. Every mark has its own random turn, place and size.
- Pellets of one shot on one man are one hit.
- Nobody reacts to stains: they are not objects the guards' scripts know.
- **Save / load: stains are not saved.** A load is the game's own restart plus a replay, so they are gone after a load, a restart
  or a level change, like bullet holes (saves-design-v2.md).
- They last as long as bullet holes (EngineData's manager; with c47turn 300 s, then 10 s of fading), at most 96 marks.
- The game's own blood switch (`NoBlood`) switches them off as well.

## Hook addresses (HitmanDlc, preferred base 0x0fcc0000)
| what | where | how known |
|---|---|---|
| a bullet meets something | shot vfunc 0x468 = 0x0fdd6a70, thiscall(shot, hit record), ret 4; only reference is slot **0x0fec9db4**, which we replace | [code] |
| hit record | +0 origin, +0xc travel, +0x2c point, +0x40 polygon, +0x45 object ref | [code] |
| shot | +0xbc shooter ref, +0xc0 weapon item ref; item vfunc 0x4c0() = weapon group (vtable 0x0fec827c, type +0xd9: guns 1-4), its ammo group ref +0x134 (vtable 0x0fec73d4, kind +0xe5: 1 = DART) | [code] |
| blood switch | byte ZSysInterface + 0x4d, 0 = off; the impact function tests it too | [code] |
| bullet ray | scene vfunc 0x3c0(ray, 2, -1); the man's own Shot flag is off during it, as 0x0fdd6f50 does for the shooter | [code] |
| material of a polygon | vfunc 0x330(polygon, 1); its name +0x18; its hole picture vfunc 0xc(), 0 in C1_2, so not asked | [code] [game] |
| cut a decal out of a surface | ZSTDOBJ vfunc 0x450 = 0x0fd8c270 (surface, 4 corners, direction, middle, half, texture), ret 0x18 | [code] |
| recipe copied | the blood pool 0x0fdfdb20 (new object in the surface's own group, same place and turn, manager call) | [code] |
| decal manager | ZSysInterface+0x59, vfunc 4 (EngineData 0xff645d0) | [code] |
| picture | group in scene variable `rMarkGroup`, vfunc 0x3fc("BloodStain_01_nomip", 0); in all 13 mission levels | [level data] |

The hook only copies the hit, before the original runs (which may kill him). `wb_frame` (overlay.rs, game thread, between
two frames) makes the marks, one hit a frame; hits older than 0.5 s or from before a load are dropped.

## Right on the surface
- The builder cuts the mark out of the surface's own polygons: flat, never past an edge, with the wall's lightmap, drawn as
  bullet holes are [code]. That it does not flicker or glow, and looks right with the mod's graphics options: [guess], step 3.
- A wall of several meshes: rays at the stain's four corners, and nearer in, find the others (same way, at most 5 cm in front
  or behind), each gets its part [game: both leaves of the double door].
- Doors and other movers: the mark takes over its surface's place and turn every frame, so it swings along.
- Refused: characters and what hangs on them, invisible walls, glass, water, flesh, the material "Undefined", anything without a
  material, animated things other than doors. Bullets fly through some things (flag 4, or no BlockSight); so does this.
- **Doors** take blood although the engine puts no bullet hole on them (bit 0x10 of [+0x50]+0x14, set by the door group
  0x0fcc90e0 and by animated things): its decals stay where they are, ours follow. Known by name (door_name: "door", "gate",
  "D01"). Other animated things are refused. A door leaf without a material (C1_4: 45 of 144 counted, and all 36 lift
  leaves) is let through by its name too, if the name fits [guess, not seen in a game].
- A sedated or sleeping man counts as a body here (his flag is the same as a dead man's): no stain.

## Switches
features.ini `wall_blood`; c47menu.ini `[WallBlood]` Enabled, ReachCm 250, Size 100 (percent), Max 96 (8-256), Floor 1.

## Limits
Own ring of refs, the oldest deleted first (vfunc 0x368(1), after checking class and name). The manager's list for timed decals
has no limit of its own [code], hence ours. Cost per frame is counted (export [18], kilocycles), not measured yet.

## What the game runs showed
- **First run (trial 2026-12-26): no stain at all.** Reason, counted per condition (export `c47menu_wall_blood_why`): the material's
  hole picture was asked for, and it is 0 on the stone wall and the stone floor of C1_2. The condition is gone; the
  material's name decides. All 15 levels read have the same 18 names, among them Glass, GlassSmall, Water, Flesh, Undefined. Why
  the picture is 0 is not known; it fits test_decals_long, which never got a bullet hole in a test game either.
- The first test also shot over the man's head. It now corrects its aim by the bullet's own line.
- `near` [game]: the stain is within 0.1 cm of where the level file has the wall, flat, cut off at the pillar's edge, follows and turns
  with its surface, never more than Max marks; at most about 1100 kilocycles in a frame (injected hits, one a frame).
- `door` [game]: the guard shot in front of the big blue doors of C1_2, stain on the leaf (material Wood).
- `test_wall_blood_load` [game]: no stain left after a load, new ones in the new copy. test_signatures: 0 mismatches.
- The stain looks smaller than its square: the picture's dark middle is about half of it. Size is the owner's call (mock-up).
- The FIRST picture a test game takes shows a stray blue strip on the right, also before any blood exists: not ours.

## Still open
- By hand: a restaurant door in C1_4 that opens with a stain on it; glass; the mod's graphics plugin loaded (tests load c47menu only).
- `python tools/tests/mutate.py wall_blood`; `python tools/re/clip_wall_blood.py` last (makes no clip unless near passes).
