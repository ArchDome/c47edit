# Blood Money: blood splatter on walls and floors, pools under bodies (re-bm-ai, 2026-12-05)

Owner request: "blood splatter on walls". How Blood Money (BM) does it, from its code (ReVa on the unpacked exe,
addresses at base 0x400000) and from the running game on the hidden desktop (tools/re/bm_repl.py + bmlib.py: in-process
key / mouse feed, swap-chain screenshots kept local in J:\GameDev\HBM-shots). Companion of re-bloodmoney-ai.md.

## 1. Spawning (code)
- **Bullet hits an NPC** -> ZHM3Actor 0x63c6d0 (only if blood is on: engine +0x77, the NoBlood / ShowBlood options):
  1. finds the decal resource "BloodSplatter" and the holder geom "rBloodSplatters";
  2. casts a ray from the hit point **along the bullet direction, 350 cm** (0x435a60(350.0)) and puts a splatter where
     it meets a wall (0x639570);
  3. if nothing was hit, tries again **1 m lower**;
  4. always also casts **straight down** (-200 cm; the record stores -150) for a floor splatter.
- **Size** (0x639570): the hit body part's size x (1/78), x10 for part 7, clamped **10 .. 100**, then shaped by the
  ray's distance; 0x4f54c0 forces at least 15. Live: 15.0 for torso hits, 25.5 and 32.8 for others.
- **Pools under bodies** (0x63bbc0): a dead/dying NPC casts a ray down from 1 m above himself and grows a
  "BloodStain" decal (holder "rBloodStains") of size 80 (0x4f5ab0(..., 80.0)).
- **Drag trails**: ZBloodTrail / "rBloodTrails" (drag marks, m_fTrailMarkSize / Angle / Position arrays).
- **Every new blood decal is also an AI stimulus**: 0x4f54c0 registers it with the visibility manager as object
  type 2 (0x52e0f0), which is how NPCs "SeeBlood" (voice folder Visuals/Interesting/SeeBlood).

## 2. Limits, lifetime, saving
- One holder per decal type (ZBulletMarks, ZBloodSplatters vtable 0x76ce14, ZBloodStains 0x76d00c, ZBloodTrails
  0x76cc04). Each is a **ring of 32 records** (capacity at +0x14 = 32 live; next index +0x3c; the index is ANDed with
  capacity-1 in 0x4f4cd0, so **the oldest is overwritten**; records of 10 dwords at +0x304: start pos, direction x
  length, -, size, ...).
- **Lifetime: no timer** in the placement path; a decal lives until the ring wraps (33rd splatter of that type).
  Flags m_bSlide / m_bFadeDown / m_fSlideCount mean a splatter can **run down the wall and fade** (animated, not
  removed).
- **Saved**: the holder's serializer 0x4f60d0 writes all 32 records (m_vStartPos, m_vDirAndLength, m_bSlide,
  m_bFadeDown, m_fSlideCount, m_fSize ...), and ZBloodTrail saves m_bActiveTrails / m_bActiveElements / decal
  indices (0x5dc070). So blood survives save / load.

## 3. In game (M01, hidden desktop)
- Fresh level: all three holders capacity 32, count 0.
- 47 shot a guard from 6.5 m (pistol fired with the mouse feed; aimed with mouse deltas): the hit made exactly **2
  splatter records**: wall ray (dir 271, -26, -220) and floor ray (0, -150, 0), both size 15 (screens b_aim4 before,
  b_fire1b / b_fire2 after; the guard was wounded and ran).
- In an earlier run the guard shot 47 (who stood 3 m away with a gun out): 8 hits -> **16 records** in wall + floor
  pairs, sizes 15 / 25.5 / 32.8; the death camera (blood_shot1) shows the splatter on the wall behind 47.
- Colours in the screenshots are wrong (the hidden-desktop texture workaround), shapes are right.

## 4. For C47 (blood splatter on walls)
- Same recipe: on a bullet hit, ray from the hit point along the bullet direction (350 cm), wall decal if hit, retry
  1 m lower, plus a floor decal below the victim; pools grow under bodies (80 cm). Size from the body part, 10..100.
- Keep a 32-entry ring per decal type (oldest replaced), no timer; optionally let wall splatters slide down a little.
- Save them with the level state (C47's saves already snapshot level objects; the ring is 32 x ~40 bytes per type).
- Register each blood decal as something guards can notice (C47: a suspicion / body-found stimulus at that spot).
- C47 engine side (decal support in RenderOpenGL / HitmanDlc) still has to be researched; this note is the BM model.

## 5. C47 side (HitmanDlc, static, 2026-12-05)
C47 has no decal manager like BM's; it spawns **textured quads as level geoms**:
- **Bullet holes** 0x0fdd76d0: on a bullet impact the surface's impact material names a "BulletHole" ZSTDOBJ
  (material record `ZGEOMREF DebrisEnter; ZGEOMREF DebrisExit; ZGEOMREF BulletHole; float HoleSize=10`); the code
  builds a 4-corner quad of +-HoleSize around the hit point in the hit surface's frame and adds it to the level group
  `rBulletHoleGroup` (`ZGEOMREF rImpactGroup; ZGEOMREF rBulletHoleGroup;`, 0x0fdd66b0). Skips targets named "Target".
- **Blood pool under a dead NPC** 0x0fdfdb20 (character, once per body: +0x7a6 caches the group): texture
  `BloodStain_06_nomip`, a 100 x 100 cm quad (+-50) at the body's position in its frame, object name "BloodPool",
  added to the group `rMarkGroup`. `_ZGEOM_HideBloodInDeathSequence` hides blood in cut-scene deaths; system.dll
  reads the NoBlood option.
- So the pieces for BM-style wall + floor splatter exist: a quad builder on a hit surface (bullet hole), a blood
  texture, and level groups to hold the quads.
**Port sketch (c47menu, new module):** hook the NPC bullet-hit (damage.rs already hooks the damage path) ->
(1) ray along the bullet direction 350 cm from the hit point (the impact code's collision query, same one the
bullet-hole path uses), (2) on a hit, build a quad like 0x0fdd76d0 but with the BloodStain texture and size 15..100
from the body part, into rMarkGroup; retry 1 m lower; (3) one quad straight down on the floor. Keep our own ring of
32 per type and delete the oldest geom (C47 groups have no cap that I found - open). Save: C47's saves already
snapshot level geoms (re-saves-engine.md), check that runtime-added quads survive (open). Open next steps: find the
collision ray-query function used by 0x0fdd76d0's caller, and how many quads a group tolerates before the renderer
slows.
