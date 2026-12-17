# Throwing knives: Blood Money research + C47 port plan (branch `knives`, 2026-12-06)

Owner goal: the first original mission (an airport) has a master-of-disguise target, **Kim Bo**, who throws knives
when aggroed; the player can throw knives too. Sources: BM's unpacked exe (`other ioi games/_dumps/bm/
HitmanBloodMoney.exe`, base 0x400000) and the mission script `Scriptcs/_gamerelease/M11.dll` ("A Dance with the
Devil", base 0x10000000), decompiled locally with pyghidra (project `J:\Tools\reva\work\knives`, outside every
checkout). C47 addresses are HitmanDlc at 0x0fcc0000. Nothing here was run live in BM (static reading only).

## 1. Blood Money, player side

**Input.** The exe's default key map (string at exe 0x792bd0): `DropItem=fasttap(kb,g)` and
**`ThrowItem=holddown(kb,g)`**: tap G drops the item in hand, hold G throws it. The action class is
`ZHitmanActionThrowItem` (RTTI 0x800c34); the input name `ThrowItem` is read at 0x745321 (in 0x744e70, the action
list). The BM tutorial (M00) has a voice hint for it: `Dialog/M00/Tutorials/18_ThrowObject_PC.wav`, raised by the
hint code at 0x6b4f60 (it also knows a dev map `KnifeThrowing_TestRoom`). A contract challenge string
`CC_Knife_Throwing_01` exists too.

**What can be thrown.** Any held item can be thrown; knives are a special case:
- items in flight get the state `ZItemStateProjectile` (class registered at 0x73c7f0, `ZGEOM_ItemStateProjectile`);
- the item type checked for a knife throw is **8** (`vfunc 0x274 -> vfunc 0x2b4 == 8` in 0x6c6f20).

**Animations** (hero upper body, loaded in 0x5ef450): `/Weapon/UB_Throw_Item_Tighten`,
`/Weapon/UB_Throw_Item_Release_Straight`, `/Weapon/UB_Throw_Item_Release_Down`, and for knives
`/Weapon/UB_Throw_Knife_Tighten`. So: hold G = wind up (tighten, loops), release = release clip (straight, or
down when aiming at the ground). Suitcases have their own `/Weapon/Throw_Suitcase_Straight`.

**Damage on hit** (`hitman3\background\collisiondamage.cpp`, 0x5ba8f0): a thrown item carries a collision-damage
component. On a hit:
- damage = base (`+0x3c`) + speed x factor (`+0x40` x |v|; impacts slower than sqrt(_DAT_00755660) do nothing);
- if the victim is an actor (class mask 0x9afbe4) and his health (`vfunc 0x69c`) is below that damage, he is killed
  outright (0x6ad070(actor, 0));
- then the item sends the actor `ProjectileHit` (hit kind 10) with the damage (`vfunc 0x128`).
So a thrown knife is a fast heavy object: a one-throw kill on normal NPCs came from item data (base/factor), not a
head-shot rule. The numbers live in the level item data (not read here).

**Pickup.** A thrown knife is a normal item again after landing (it sticks in wood, see section 2, or drops),
picked up with Space (`PickupItem=fasttap(kb,space)`).

## 2. Blood Money, enemy side: Eve (M11 "A Dance with the Devil")

**Where.** The behaviour is in M11.dll, not the exe. Eve's actor class init is **M11 0x1005c17f**: it loads her
animation set, including `/_Special/Angel_Wait_Pray` (+0x378, her waiting pose), `/_Special/Combat_Ambient`
(+0x35c), `/_Special/Combat_Ambient_Juggle` (+0x35e), `/_Special/Attack_Horizontal` / `Attack_Vertical` /
`Attack_Vertical_Hack` (+0x354..0x358, melee slashes) and **`/_Special/Throw_Knife` (+0x36c)**. It then gives her
her knives: the list at agent +0x380 (count at +0x2bc), each one handed to her (script import 0x980) unless
already owned. Current knife index +0x2b8 starts at -1, so she has N knives where N = the list size from the level.

**The throw behaviour: M11 0x10061651** (a coroutine, one case per sub-state):
1. child behaviour 0x1006f8a0 with 10.0 and the hero (DAT_10081a00): get into position / face 47;
2. idle combat stance: if she still holds a knife (import 0x978 = "item in hand" == +0x2f8) and has more left,
   play `Combat_Ambient_Juggle` (she juggles the knife) else `Combat_Ambient`;
3. **throw check:** still holding a knife, knives left, and **distance to 47 > 150** (import 0x75c = exe 0x5a0100:
   distance between the two actors' positions; BM is in cm, so **1.5 m**). Closer than that she does not throw
   (state 9: the melee slashes take over);
4. play `Throw_Knife` up to its animation event **18** (import 0x68 = exe 0x59faf0 gets the event's frame), then
   **release**: import 0x8b4 = exe 0x6ab4b0 -> **0x6c6f20** with the knife (section 2b);
5. if her hand is empty after the release she draws the next knife (import 0x89c, child 0x1007b008), then the rest
   of the clip plays (from the event frame to the end);
6. loop back to the stance (child 0x1007e7c8).
So cadence = stance clip + throw clip; she throws until her knives run out, never from under 1.5 m.

**2b. The knife in flight** (`hitman3\background\knifethrower.cpp`, class `ZKnifeThrower` / `ZGEOM_KnifeThrower`):
- **0x6c6f20 release:** the knife must be item type 8; it is detached from the hand (vfunc 0x280), its
  `ZGEOM_KnifeThrower` component placed at the hand, aimed at the target actor's body point (target vfunc 0x4e4) and
  launched (0x5be470). The knife manager (GameData+0xa48) keeps **3 slots** of knives in flight (+0x670 / +0x67c /
  +0x688, cleared by 0x6c58c0) and the current target at +0x66c (set by import 0x8a4.. = 0x6ab6f0).
- **0x5be470 aim:** launch angle = 0.5 x asin(g x d / v^2) with g = **9.81** (0x788984) and 1/v^2 = **4e-6**
  (0x788980), i.e. **v = 500 units/s** (with g = 9.81 the units look like metres, but the 1.5 throw floor below reads as cm:
unit scale not confirmed live) - a nearly flat, fast arc; the time in flight is tracked
  at +0x44.
- **0x5be5a0 per frame:** moves the knife along the arc (x frame dt, sin/cos of the angle, -g/2 t^2), sweeps a
  collision query (type 0x16) from the old to the new point:
  - hits an actor (class 0x99ae8c): builds a hit (damage = the knife's weapon +0xd4 x **2.5** (0x76333c), position,
    direction) and sends him **`ProjectileHit`**; a dead body takes the knife stuck in the bone it hit;
  - hits geometry with material 0xc9 / 0xeb / 0x13c / 0x13f (soft materials: wood, etc.): the knife sticks
    (0x64d9b0 attach; `SetMaterial`, `SendImpactEvent`), else it falls as a rigid body (`Activate`, `SetVelocity`,
    0x5be2d0).
- Sounds: `KnifeImpact` / `KnifeSlash` / `KnifeSlit` events (exe 0x406192..). Death clips `/Die/Knife_01..03`,
  `Knife_Sit`, `Knife_Costume`.

## 3. What C47 already has

- **Cut throwing weapon: the Shuriken.** HitmanDlc's shop table 0x0feb63b0 has a close-combat entry `Shuriken`
  (bit 0x20, re-nonlethal.md), the model name `Weapons\Shuriken_Hires` (string 0x0fee87f0 file offset 0x2287f0),
  and every level's sound list has `Sound\AllLevels\Waves\Shots\Shuriken_Throwing.wav`. No level has a Shuriken
  item group or model, and no engine code throws anything: it was cut before code. The c47menu Quick1 default
  already lists `Shuriken*`. (re-cutcontent.md: "Kim Bo Kastekniv" = "throwing knife" was a dev note too.)
- **Knives:** `KNIVES` in build_mod (Kitchen, MeatCleaver, Oyabun, Pentagon), weapon type 6 (+0xd9). A stab hits via
  the track-link's SE_ProjectileHit builder 0x0fdfe170 (re-weapons-knife.md).
- **Thrown-thing precedent: coin.rs.** A key, a spot ahead of 47 along his facing (hero +0x8c4 row 0 = -forward,
  position +0x8e8), a flight time in game time, then script events posted to characters in range (`[[sysi]+0x38fd]`
  vfunc 0x64(brain `[tlo+0xa43]`, name, &event)).
- **Killing an NPC from a plugin:** post **`Msg_InstantDeath`** to his brain. being.sdl's handler reads no event
  fields: `iDead=1; iHitPoints=-1; TrackLinkObj.BecomeRagDoll(...); switchAbsDerivedState(Dead)` (the head-shot
  path, rr_smith_escape). Alternative: SE_ProjectileHit with damage -1 (the strangle/stab instant kill), or the Die
  native 0x0fe009c0 (no ragdoll; checkpoint.rs uses it).
- **Hurting 47:** hero +0x3024 hitpoints, +0x3028 armour; killing him = restart.rs `rs_kill` (hp 0, vfunc 0x920(1)).
- **Scene ints** (Com.Get/SetSceneInt): suspicion.rs `scene_int`, sedative.rs `set_scene_int`: the level script <->
  plugin channel used by sedative / sleep / coin.
- **No NPC throw logic or throw animation** in C47. NPC attacks are script-driven (Guard.sdl shooting states).

## 4. Port plan

### 4.1 Player (feature `knives`, ini `[Knives]`, module `plugins/c47menu/src/knives.rs`)
1. **Throw key** (default T, `[Knives] Key`): only with a throwable knife in hand (KNIVES list; later a dedicated
   `ThrowingKnife` item = the cut Shuriken slot with a knife model).
2. **Aim:** the character nearest the aim line (47's facing; camera later) within `RangeCm` (default 1500) and a
   cone (`ConeDeg`, default 8), alive (+0x76e != 1), not behind a wall (stage 2: engine line-of-sight query).
3. **Flight:** `SpeedCmS` (default 2000) -> flight time = d / v in game time. Stage 2: a visible knife moved along
   the arc each frame (the held item's geom repositioned), BM's launch angle formula.
4. **Hit:** (built: Msg_InstantDeath is posted but did not kill in game; the Die native 0x0fe009c0 does, 0.25 s
   later) head within the cone -> `Msg_InstantDeath` (one throw kills, like BM's collision damage on normal NPCs);
   `[Knives] OneHitKill=1` default; 0 = SE_ProjectileHit with the knife's damage (stage 2).
5. **Knife leaves 47's hand**: removed from inventory and dropped at the victim (MSG_DROPITEM + drop_spot's
   transform) so it can be picked up again (BM's retrieve). Stage 1 keeps it (infinite) behind a flag.
6. **Noise:** the impact posts Msg_Sound (type 8, body fall) to characters within 6 m, as coin.rs does; a witness
   who sees 47 throw = the existing "47 attacks" reaction.
7. **Animation/sound:** C47 has no throw clip. Stage 2: port BM's `UB_Throw_Item_Release_Straight` like the
   takedown/crouch ports (anm_*_port.py), or reuse 47's drop clip; sound = `Shuriken_Throwing.wav` (already in the
   sound list) via the level sound path, fallback PlaySoundA like firemode.rs.

### 4.2 Enemy thrower (Kim Bo) - the hook for the airport mission
**The level script decides WHEN; the plugin does the throwing.** In Kim Bo's script, on aggro:
```
Com.SetSceneInt("RR_KnifeThrower", iRefThis);   // start throwing at 47
Com.SetSceneInt("RR_KnifeThrower", 0);          // stop (calmed down / dead; the plugin also stops when he dies)
```
**One thrower at a time:** RR_KnifeThrower is one scene int and the plugin keeps one thrower state (knives left,
cadence, one knife in flight). The last script to set it wins; setting a different ref starts a fresh knife count.
Enough for the airport (one rolled Kim Bo out of 6-8 candidates sharing AirportPassenger.sdl, keyed by ref, not name).
Several throwers at once would need a list (e.g. RR_KnifeThrower1..4) - not built.
Optional per-mission tuning, also scene ints (0 = default): `RR_KnifeCount` (knives he carries, default 6;
-1 = endless), `RR_KnifeDamage` (hitpoints per hit to 47, default 35), `RR_KnifeCadenceMs` (default 1600).
Plugin side (every frame while the scene int names a living character):
- throws only when **47 is between 1.5 m and 15 m** (BM's 1.5 m floor; below it he should use his melee/gun
  state - his script's own choice), 47 visible to him (`bHitmanVisible` via the script, or plugin LOS), and the
  cadence timer is up (Eve: stance clip + throw clip, about 1.5-2 s);
- he turns to 47, the throw happens, after the flight time (d / 2000 cm/s) 47 is hit: hitpoints -= damage
  (armour first, like a shot), dead -> rs_kill path. Dodge chance: a miss if 47 moved more than 1 m sideways during
  the flight (a fair "dodge by moving" rule; BM's knives fly straight at where you were);
- a knife count; when it runs out he stops (scene int `RR_KnifeLeft` reports it back so his script can switch to
  melee / a gun);
- tests export: throws, hits, misses, last distance.
Animation: no NPC throw clip in C47. Stage 2: port BM's `/_Special/Throw_Knife` (and `Combat_Ambient_Juggle` for
his idle) via the anm tools, played from the script on the plugin's cue (scene int `RR_KnifeThrowNow` = 1 for the
script to `PlayAnim`).

## 5. Risks
- **Kill credit / objectives:** a plugin-posted Msg_InstantDeath has no killer, so rating / witness / "who killed"
  logic may not count 47. Check rating.rs and the level's ActorDead per level before using it on targets.
- **No visible knife in stage 1** (prototype = invisible projectile, like the coin). Must be fixed before playtest.
- **Line of sight:** without the engine's ray query a knife flies through walls. Stage 2 needs it (the hearing /
  shot code has one: find the bullet ray in the gun path).
- **Saves:** knives in flight are transient (dropped on load, like the coin); thrower state lives in scene ints,
  which saves already keep.
- **Animations:** porting BM clips onto C47 skeletons worked for takedowns/crouch (anm tools) but takes a session.
- **Balance:** Kim Bo must be beatable: a damage per knife that kills in 3-4 hits on Normal, the dodge rule, finite
  knives.

## 6. Smallest prototypes (built on this branch)
1. **Player:** T with a knife in hand kills the NPC 47 faces within 15 m (Msg_InstantDeath after the flight time).
   Test `test_throw_knife`: C1_2, a guard placed 6 m ahead -> dead after the throw; a guard 6 m BEHIND 47 -> alive;
   `--stock` (feature off) -> alive.
2. **Enemy:** scene int RR_KnifeThrower = a guard's ref -> 47 loses hitpoints at the cadence while 3-15 m away,
   none under 1.5 m or when the int is 0. Test `test_knife_thrower`.
