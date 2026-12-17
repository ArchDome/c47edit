# bm-throw: Blood Money's throwing system -> C47 (branch `bm-throw`, 2026-12-06)

Owner design (FIXES "Owner playtest 017", Throwing): hold G = 47 raises the item in his hand, release G = throw.
Any item. A thrown knife sticks in the person: head/chest = lethal (the knife stays in the body, can be taken back),
arm/leg = damage only. Thrown items make a sound on landing and distract. A guard who sees a loose gun picks it up
and takes it to the nearest secure storage. Replaces the scripted "T kills the guard you face" knife throw.

Sources: BM unpacked exe (`J:\Tools\reva\work\bm-throw\bins\BM.exe`, base 0x400000; my own copy of the knives
session's analysed Ghidra project, outside every checkout) and the full dump
`J:\Tools\ghidra_projects\decomp\HitmanBloodMoney.exe.c`. Static reading only; nothing run in BM yet.
Earlier BM findings this builds on: tasks/notes/throwing-knives.md (knife flight 0x5be470 / 0x5be5a0, collision
damage 0x5ba8f0, Eve), tasks/notes/disarm-pickup.md (hit limbs, ZActionPickupItem), tasks/notes/re-bloodmoney-ai.md
(hearing table, visibility manager, AI in mission DLLs).

## 1. Blood Money, player throw (V = read in code)

**Input (V).** `ThrowItem=holddown(kb,g)`, `DropItem=fasttap(kb,g)` (key map string 0x792bd0). The same key: a tap
drops, holding throws.

**The action: `ZHitmanActionThrowItem`** (name 0x7907f8, RTTI 0x800c34), ctor **0x605e60** (action id 0x10000004,
vtable **0x7907ac**). Its sibling DropItem is ctor 0x605cb0 (id 0x10000001, vtable 0x7906cc; drop = 0x605d20, which
tells the mission controller GameData+0xa48 vfunc 0xe0). Throw vtable slots used:
| slot | fn | what |
|---|---|---|
| +0x08 | 0x60e160 | start: item = hero vfunc 0x4c4 (right hand) or 0x4c0 (left, flag +0x46); clears state; must be an item class |
| +0x10 | 0x60e240 | per-frame update (below) |
| +0x14 | 0x605eb0 | end (restores upper-body state) |
| +0x48 | 0x60e630 | **release / launch** (below) |

**0x60e240 per frame (V):**
1. **Hold phase** (flag +0x44 = 0) while the key is still held (hero +0x779 && +0x776) or on the first frame: play
   the **tighten** clip (+0x24) on the upper body (hero vfunc 0x204(clip, t)) with t = held time / (clip frames x
   0.04 s), capped at **0.99988**. That t is kept at **+0x48 = charge** (0..1): holding longer = a harder throw,
   full charge after one play of the tighten clip. Release before then = a weaker throw.
2. **On release** (once): choose the release clip: **straight (+0x1c)**, or **down (+0x20)** when it exists and the
   camera/aim pitch value < **-0.2** (0x761e14). The clip's animation events: **event 1** = start fraction (+0x30),
   **event 5** = the release fraction (+0x34) (0x58bb20 looks events up). Left-hand items: hero vfunc 0x4e8(0),
   0x510(item, 1) first. If hero vfunc 0x2f0 (a wall in front?) and 0x605fc0 (two ray casts 50 / 20 units ahead at
   chest height via scene vfunc 0x264) say blocked -> 0x600a20(0) and **no throw** (+0x70 = 1): the item is not
   thrown into a wall you stand against.
3. Play the release clip; power = (**4.5** if the item's template vfunc 0x284 == 1 else **6.5**) x charge x
   (30 x GameData+0x50 + 0.125). At the start fraction a check 0x605ef0 (a ray 100 units ahead, 0x1f mask) and at the
   release fraction -> vfunc 0x48 = launch. Clip done -> action ends.

**0x60e630 launch (V):**
- the item leaves the hand (0x5ff3a0, item vfunc 0x27c(0,1,1), 0x25c(1)), its transform read (vfunc 0x98);
- **knives (template type 0x2b4 == 8) or items whose material 0x64ca70 is 0xc9 / 0x13c** with a
  `ZGEOM_KnifeThrower` component: aim point = GameData+0xa40 vfunc 0x3f0 (the aim / crosshair point); if it is
  farther than sqrt(**490000**) = **700** units it aims at a point 700 ahead instead (0x442f0000); launch 0x5be470
  (flat fast arc, see throwing-knives.md 2b); the "stick" items (material case) get the knife's orientation (+0x60 = 3);
- **everything else: `ZGEOM_QRigidBody`**: `Activate`, `SetVelocity` (direction x power), `SetMaterial`, and
  `SendImpactEvent` unless the template's +0x70 flag is set (zhitman3actions.cpp lines 0x42c..0x443). So a thrown
  coin / gun / bottle is just a physics body with a velocity; the impact event on landing is what AI hears.
- then **GameData+0xa48 vfunc 0xb4(item)**: the mission controller is told "item thrown". In the exe this slot is
  the empty stub 0x57b600 (base vtable 0x7ab9b4, set in 0x6ae530); the mission scripts handle it. Same for drop (0xe0).
- `ItemWatch` property -> 0x5db910 (the watch item), upper body back to normal 0x6600d0(0, 0xffffff).

**Animations (from throwing-knives.md):** `/Weapon/UB_Throw_Item_Tighten`, `UB_Throw_Item_Release_Straight`,
`UB_Throw_Item_Release_Down`, `UB_Throw_Knife_Tighten`. UB_ = upper body: 47 keeps walking while he winds up.

## 2. Blood Money, hit, stick, lethal zone
- **Knife in flight (V, 0x5be5a0):** sweeps a ray each frame; an actor hit -> `ProjectileHit` with damage =
  weapon +0xd4 x **2.5** and the hit point/direction; the actor's damage handler (0x63e630 -> 0x63cc50: vfunc 0x328
  -> **body part 0..9**, hand codes 0x11 / 0x15, disarm-pickup.md 4) applies it. Soft geometry (materials 0xc9, 0xeb,
  0x13c, 0x13f) -> the knife sticks (0x64d9b0 attach); a body that dies takes the knife stuck in the bone it hit.
- **Lethal rule:** BM has no explicit "head/chest = lethal" table that I found; lethality is damage vs health (a
  knife's x2.5 damage kills normal NPCs) and mission scripts turn head hits (code 1) into damage 1000 (M11). The
  owner's zone rule is ours to define (C47 being.sdl already knows the limb: section 3).
- **Other thrown items** hit actors through the collision-damage component (0x5ba8f0): damage = base + |v| x factor,
  kills only if health < damage, then `ProjectileHit` (kind 10). So a thrown gun/bottle knocks or hurts, rarely kills.

## 3. Blood Money, noise and "secure the weapon" (partly ? - needs a BM run)
- **Noise (V):** the rigid body's `SendImpactEvent` on landing -> hearing table (re-bloodmoney-ai.md 1.3): the coin
  is **DISTRACTION 6 m, priority 3**; BulletImpact 4 m. A guard who hears turns, and walks over for louder events.
- **Loose items are seen (V):** an item lying in the world registers with the visibility manager as object **type 1**
  (0x52e720 -> 0x52d250(item, pos, 1); item +0x54 = in-world flag, +0x78 = slot, re-registered every few s while it
  moves: 0x50e430; unregistered when picked up: 0x510ba0). Voice folder `FindWeapon` (Interesting level).
- **Weapon storage (V for the classes):** levels have **`ZWeaponStorage`** geoms (`ZGEOM_ZWeaponStorage`, factory
  0x656ac0, vtable 0x79ccc4) linked from **`ZHitmanWeaponStorage`** (47's checkpoint locker, `UseHMWeaponStorage`;
  0x6560f0 resolves +0xe0 -> the ZWeaponStorage, 0x656560 gives its position; 47's deposited items are laid out on a
  grid 0x6566b0). So "storage spots" = level objects placed by the designers, one per checkpoint.
- **The guard's decision (?):** the actor pickup is an action by id (0x51af90 case 3/4 -> ZActionPickupItem
  0x51f720), started by the mission script; the "see a loose gun -> pick it up -> carry it to storage" behaviour is in
  the mission DLL coroutines (not in the exe, not decoded; M11 has no storage strings). **To verify in BM** (when the
  coordinator gives the slot): drop a pistol in sight of a guard in a level with a checkpoint (M02 / M10), log the
  guard's position and the item's parent over time: does he carry it to the ZWeaponStorage spot, and does the item
  appear in 47's checkpoint locker?

## 4. What C47 already has (reuse)
- **knives.rs** (feature `knives`): T throw, target = nearest character in a cone with line of sight (scene ray
  vfunc 0x3c0), the knife kill through the TLO message handler 0x0fdf34d0 with a ProjectileHit block (being.sdl
  instant death -> ragdoll, kill credit), knife leaves the hand (MSG_DROPITEM) and drop_spot puts it by the victim,
  47's knife-swing clip as the throw animation. No flight visual, no sound yet.
- **being.sdl** stores the hit limb `iLastHitLink` (1 head, 2 torso, 3/4 arms, 5/6 legs) from ev.LinkNum.
- **disarm.rs** (feature `disarm`): drop a gun from a living guard (death-drop steps), guard runs to it and picks it
  up (item back into TLO +0x7d2, then PullWeapon re-parents it); PullWeapon on an empty hand creates a NEW gun.
- **coin.rs**: a spot ahead of 47, a flight time, then `Msg_Sound` type 21 to every brain within RadiusCm;
  Guard.sdl (rr_coin.py) walks over to look unless he saw 47 throw.
- **drop_spot.rs**: places a dropped item at a chosen transform.

## 5. C47 design (feature `throw_any`, ini `[Throw]`, default off; module `plugins/c47menu/src/throw_any.rs`)
- **Input:** G (`[Throw] Key=71`). Tap (< `TapMs` 200) = the stock drop. Held = wind-up: charge 0..1 over
  `ChargeMs` (BM: one tighten clip, ~0.8 s). Release = throw. The key is eaten while held so the stock drop does not
  fire. Old T throw and coin key stay as they are when `throw_any` is off; on, knives' T path is disabled.
- **Raise:** C47 has no upper-body throw clip. Stage 1: 47's knife-swing clip frames as the release (knives.rs
  ThrowAnim) for knives; other items no clip. Later: port `UB_Throw_Item_Tighten / Release_Straight` (anm tools).
- **Flight:** the item leaves the hand (MSG_DROPITEM, as knives' Visible). Distance = `MinCm` + charge x (`MaxCm` -
  `MinCm`) (default 300..1500) along 47's facing, flight time = d / `SpeedCmS`. Stage 1: the item appears at the
  landing spot (drop_spot) when the flight ends (no visual arc); stage 3: move its geom along BM's arc per frame.
- **Hit test:** at release, the first character within 60 cm of the throw line before the landing spot, with line of
  sight (knives' scene ray). Limb: choose by the hit height on the body (head > 150 cm, chest 100-150, arms by side
  offset, legs < 90) - or post a ProjectileHit with a LinkNum and let being.sdl record it.
  - **knife** (KNIVES list): head/chest -> the knife kill (knives.rs path, ProjectileHit -> instant death), the knife
    stays with the body (drop_spot at the body; later attach to the bone) and can be picked up; arm/leg ->
    ProjectileHit with `KnifeLimbDamage` (default 30), no kill, knife drops at his feet; an armed guard hit in the
    gun arm may drop his gun (disarm.rs, if on).
  - **other items:** ProjectileHit with small damage (`ItemDamage` 5) = a knock, the item drops at his feet; the
    guard reacts as to an attack (he saw it hit).
- **Noise / distraction:** on landing, coin.rs's Msg_Sound type 21 at the landing spot (radius `NoiseCm` 1500, BM's
  DISTRACTION is 6 m; C47's coin uses 15 m) -> rr_coin's Guard.sdl patch (investigate, not fooled if he saw 47).
  Landing sound: Shuriken_Throwing / a drop sound (knives' open sound problem; stage 3).
- **Secure the gun (stage 4):** disarm stage 2's scan (a loose level gun seen by an unarmed / idle guard within 8 m
  with line of sight) -> the guard walks to it and picks it up (disarm's pickup path, but WITHOUT putting it in his
  hand: the item is hidden / carried), then walks to the nearest **storage spot** and puts it down there
  (drop_spot). C47 has no ZWeaponStorage: storage spots = a per-level list in `mod/` data (a few positions per level,
  e.g. guard rooms / armouries, picked from the walkthroughs; fallback: his own spawn position). Needs a Guard.sdl
  state (like disarm's RRDisarmed).

## 6. Stages (each with a muted headless test, `--stock` = FAIL)
1. **Hold/release + throw any item** (test_throw_any): hold G 1 s with a knife / gun / coin item in hand -> item no
   longer in 47's hand, a level item of that template lies ~`MaxCm` ahead (charged) / nearer (tap-ish 300 ms hold);
   a tap (< 200 ms) still drops at his feet (stock).
2. **Hits:** knife at a guard's chest -> dead + knife lies at the body and can be picked up; at his leg -> alive,
   hitpoints lower; a gun thrown at a guard -> alive, hitpoints lower. (Test places the guard on the line as
   test_throwing_knives does.)
3. **Noise:** landing -> guards within range get Msg_Sound 21; an idle guard 10 m away walks to the spot
   (reuses rr_coin); visual arc + landing sound.
4. **Secure the gun:** a gun thrown/dropped in an idle guard's sight -> he picks it up and drops it at the storage
   spot within N s; no duplicate gun (count of level guns unchanged).

## 7. Risks
- **Key clash:** G is the stock drop key in C47 too? (check Hitman.cfg / keys_page); the tap/hold split must not
  break the stock drop or the item wheel. Hold detection needs WM_KEYUP (window.rs routing, keep the edit small).
- **Merge overlap:** knives.rs (knives branch), disarm.rs (disarm branch) and coin.rs are other sessions' modules.
  throw_any.rs calls them through small pub(crate) helpers; any edit there goes to the owning session first.
- **Duplicate guns** (disarm risk 1): picking up a thrown gun must never go through PullWeapon on an empty hand.
- **Saves:** items in flight are transient (dropped at the landing spot on load); a gun carried by a guard is
  invisible state -> stage 4 must drop it if a save happens mid-carry (saves lane 2).
- **Lethal knife = kill credit:** the ProjectileHit path gives being.sdl's own death (rating / objectives OK, checked
  by knives); a limb hit must not count as a kill for rating.
- **No upper-body clips:** C47 plays full-body clips with a lock bit (knives notes): a wind-up clip would freeze 47.
  Stage 1 keeps 47 free while holding (no clip) and plays the short release only.
- **Unknown BM AI detail:** the secure-the-gun behaviour (section 3) is not decoded; the C47 version is our own design
  until a BM run confirms it.
- **BM unit scale:** throw power 4.5 / 6.5 and the 700-unit aim limit: units (m vs cm) not confirmed live; C47 numbers
  are picked for C47 (cm) and tuned in a playtest.

## 8. Porting BM's throw clips (owner question, playtest 018) - feasibility, research only
Question: how hard is it to use Blood Money's `UB_Throw_Item_Tighten` / `Release_Straight` / `Release_Down` instead
of the knife-swing frames?
- **The data is readable in principle.** BM's level packs (e.g. Scenes/hideout/hideout_main.ANM) use the same Glacier
  `ANM` chunk container as C47 and Contracts, and the `UB_Throw_*` names are in them. `tools/anm_decode.py --list`
  prints nothing for the BM file as it is: BM's record layout or set table differs and the decoder needs adapting
  (checked 2026-12-08, nothing decoded yet).
- **Retarget:** the Contracts -> C47 converter (anm_crouch_port.py; re-animation.md 3) is proven. BM's 47 skeleton is
  probably Contracts' (same studio, next game) but that is NOT checked: compare bone names / rest poses first.
- **The real catch - C47 has no upper-body layer.** BM plays UB_ clips on the upper body while the legs keep walking.
  C47 plays every hero clip full-body (vfunc 0x52c on a clip handle, knives.md). An UB_ clip has no leg tracks, so the
  converter must fill the legs (a standing pose, as done for Crouch_Ambient), and 47 stands still while winding up
  and throwing. Walking while primed would need an upper-body blend found in (or added to) C47's animation code:
  open engine research, size unknown.
- **Shipping rule:** BM data is never shipped. Like the Contracts clips, the installer would convert from the
  player's own BM copy (install-time only); players without BM keep the knife-swing frames (Anim=1 as now).
- **Estimate:** decoder for BM records 0.5-1 day; skeleton check + converter mapping 0.5 day; clips appended under new
  names + throw_any playing them by handle (tighten looped while held = a real primed pose, release straight / down by
  camera pitch like BM's -0.2 rule) 0.5-1 day; installer step 0.5 day. About **2-3 days for a standing throw**. 47
  walking while primed: separate research, not estimated.
