# re-nonlethal: knockout syringe + Contracts takedown animations, feasibility (2026-12-02)

Owner's idea (IDEAS INBOX line 15): a 2-use syringe that knocks someone out for the rest of the mission, using
Contracts' syringe takedown, and as many Contracts melee takedowns as possible. Game-free study: decompile
(`J:\Tools\ghidra_projects\decomp\HitmanDlc.dlc.c`; ReVa not available), the clean install's level packs
(`tools/c47spk.py`), animation sets read with the repo's own decoder (`tools/anm_decode.py`; name lists from
`J:\Tools\re_scratch\anm_names.py`, outside the repo), Setup/locale.zip. Addresses at HitmanDlc 0x0fcc0000.
**V** = read in code/data, **I** = inferred, not yet run.

## Short answer

- The syringe already exists: item `PoisonInjection` ("Syringe", C5_1 and C5_2 packs only). It's a melee
  "Hands 5" weapon that shares one engine path with the fibre wire. 47 walks up, plays `UB_Prepare` -> `Poison`,
  and the victim gets a `ProjectileHit` and dies playing `Die_Poison`. Lethal today.
- **C47 has no "unconscious" state** for NPCs (no string, state or script for it; sleeping guards are just a
  `Sit_On_Chair_Sleeping` loop in their script). Dragging, taking clothes and guards finding a body all work on
  DEAD characters. Contracts doesn't have a separate unconscious pose for regular NPCs either (its victim clip
  is `Kill_Syringe` + the floor). **Recommended design:** the knocked-out character is engine-dead (corpse:
  draggable, clothes can be taken, guards who find it raise the alarm, as in H2/Contracts), and the mod marks
  it "sedated", so the rating counts it as non-lethal and objectives/mission-fail scripts can treat it
  differently. A truly alive "sleeping" NPC would need a new script state in every character script, wouldn't
  be draggable and guards wouldn't treat it as a body: not worth it.
- **Contracts animations:** the codec is shared and already decoded; the 47-side retarget is proven
  (`tools/anm_crouch_port.py`, crouch shipped as an install-time conversion from the player's Contracts copy).
  About **9 paired takedowns** fit C47's two existing hero takedown paths with no new engine code: syringe x1,
  fibre wire x4, knife-from-behind x3, meat cleaver x1 (the item exists). Katana, pool cue, rifle butt, club, axe
  need new items AND new hero action code: a later stage.

## (a) The syringe in C47 (V unless marked)

**Item data** (C5_1 Pack.SPK via c47spk): objects `PoisonInjection` (class 105 = ZITEMGROUPWEAPON): `Hands=5`,
`LocaleID=PoisonInjection`, `HeroCanPickup=1`, `Price=0`, `ProjectilesPerMagazine=10`, `Ammo=0`,
`CanFireProjectiles=0`, `NearRange 50`, `DamageMul 1`, pointer pictures 1715/1716; an inventory list entry
(class 51, ZWINGROUP_ZInvListItem, `PoisonInjection`); item states `PoisonInjectionFull` / `PoisonInjectionEmpty`
(class 2, ZGEOM_ItemState). Locale: Items `PoisonInjection` = "Syringe" (long text "Syringe with poison").
Not in any other level's pack (counted: PoisonInjection only in C5_1 and C5_2).

**Hero side** (player class, init 0x0fdddc60 maps animation names to handle fields with hero vfunc 0x690 / 0x47c):
`UB_Hold_Poison` +0x17b1, `UB_Prepare` +0x1669, `UB_Poison_Miss` +0x170d, `Poison` +0x2e25 (the jab); the fibre
wire uses `UB_Hold_Carrot` +0x1291, `UB_Tighten_Carrot` +0x1521, `UB_Carrot_Miss` +0x15c5, `Carrot` +0x2e21; knife:
`Stabbing` +0x2e29, `Cut_Throat` +0x2e41.
- 0x0fde8280 = **prepare** (button down): item name matches `"*Poison*"` (string 0x0feed7b0, wildcard compare
  0x0fe81e50, 0 = match) -> play `UB_Prepare`; else `UB_Tighten_Carrot`. Sets +0x78b (armed), time stamps
  +0x781/+0x785.
- 0x0fde7db0 = **strike** (button up): finds the character in front (hero vfunc 0x8c4 box 40x40x60 at -60), needs
  it facing away within a threshold (`_DAT_0feca8c8`); moves the victim in front of 47 (victim vfunc 0x5a0,
  offset -50, or -60 for the wire); plays `Poison` (syringe) or `Carrot` (wire); sends **`ProjectileHit`** to the
  victim (victim vtable +0x270). Nobody there -> `UB_Poison_Miss` / `UB_Carrot_Miss`.
- So **an item gets the syringe behaviour just by having Hands=5 and a name containing "Poison"**. A new
  "SedativePoisonInjection" item behaves exactly like the syringe with no code change.

**Victim side:** hit-animation chooser 0x0fd9c1f0 reads the attacking item's type at +0xd9 (= `Hands`): 5 +
`*Poison*` -> `"Die_Poison"`, 5 otherwise -> `"Die_Carrot"`; 6 + flag -> `Die_Carrot` too (I: 6 = another melee
type); else the hit-zone tables (`_HitShoulderLeftBackSmall` ...). **`Die_Poison` exists only for Skeleton 07 and
Skeleton 10** (C47 sets; `Die_Carrot` is in nearly all). On any other skeleton the syringe victim has no
matching death clip (I: falls back or plays nothing): copy `Die_Poison` to the other NPC skeletons with the same
technique as `tools/rr_frisk_anim.py` (same 25-bone biped, scale hips/root).

**Uses / empty state:** the `Full` / `Empty` ZGEOM_ItemState children and the ItemState machinery (0x0fdae530 ..
0x0fdae810, message 0x80 to the state object) exist, but I didn't find code that switches the syringe to Empty
after a strike (I: in C5 it's simply kept). A 2-use limit is easiest in the plugin: count strikes that hit
(hook 0x0fde7db0 at the ProjectileHit send, or watch the victim die in the same frame), and after the 2nd
remove the item (engine messages `MSG_REMOVEITEMFROMINVENTORY` 0x0fee34bc / `MSG_REMOVEWEAPONSFROMINVENTORY`, or
the script API `Item.*` that level scripts use) or show it as empty.

**Shop (V, builds on FIXES "Silverballer as a separate shop item"):** HitmanDlc's static shop table 0x0feb63b0
(63 x 24 bytes) has a close-combat section (flags 0x0101xxxx): bit 0x01 KnifePentagon, 0x02 KnifeOyabun, 0x04
PianoWire, 0x08 KnifeMeatCleaver, 0x10 KnifeKitchen, **0x20 Shuriken** (no item in any level: cut content),
**0x40 CloseCombatStungun**, 0x80 empty slot 7 (the Silverballer plan wants it), **0x100 PoisonInjection**
(model `Weapons\PoisonInjection_Hires`). Each laptop's StateEquipment close-combat mask decides what is sold (FIXES
2026-11-29: a mask edit alone adds any existing table item to a mission's shop). So the syringe can be sold in
every mission by setting bit 0x100 in each laptop's mask, as long as the laptop and the mission level carry the
`PoisonInjection` item group + inventory entry + model (today only C5_1 and its laptop do: copy them like the
Silverballer transplant). A separately named sedative item would need a new table entry (patch HitmanDlc.dlc on
disk, slot 7 is the only free one and the Silverballer wants it). **Simplest:** make `PoisonInjection` itself the
sedative everywhere (rename the locale to "Sedative syringe"; in C5_1/C5_2 the story doesn't need it lethal).

**Strike timing (V):** 0x0fdb2800(frames, callback) / 0x0fdb2740 schedule a hero vfunc after N animation
frames (player vtable 0x0fec9eb4): after a syringe strike +0x894 = 0x0fde7d70 runs after **40** frames (wire:
100). It clears the busy bit 0x8000000 in hero +0x3034 (set in the strike), so the player gets control back. 20
frames after "prepare" with the wire, +0x890 = 0x0fde8260 calls item vfunc 0x4a8(6, 0) (prepare called it with 5
and 0xc: item animation states, I). +0x8ac = 0x0fde7c20 = the wire on the training dummy (`Carrot_Dummy`). None
of these switch the syringe to Empty. A longer Contracts clip means patching the 40.0 float (pushed at
0x0fde7db0's poison branch) or keeping the jab part only.

**What happens to the body today (V from earlier work):** the base LevelControl ActorDeadRef handler 0x0fd07180
counts the body and sets scene bool `b<name>`; guards are told "ActorDead"; Guard.sdl `ExamineBody` reacts
(rr_stats.py counts body finds there). Drag (`Drag_*` hero clips, carried body `UB_Carry_Body` +0x10a5) and
take-clothes (hero fn 0x0fdd99d0, `Hitman_ChangedClothes`) work on corpses: a sedated corpse keeps all of that.

**Stun gun (for reference):** item `Stungun` (Hands 1, `HeroCanPickup=0`, range 2-3 m) is an NPC weapon (training
C0_1 `Personel01.sdl`, C5_1 `SP_Guard.sdl`, C5_2 Ort-Meyer: `Use_StunGun`); 47's reaction clip `HitStunGun`
(+0x2e39, used in 0x0fddf9f0). Not a player tool.

## (b) Contracts takedowns -> C47 (V for names/formats, I for effort)

Formats: both games use the same ANM chunk container and keyframe codec (tasks/OTHER_TITLES.md "Keyframe codec",
`tools/anm_decode.py`). C47 = per-skeleton sets (`Worlds\Characters\Anims\Skeleton NN\Skeleton_NN.anm`; 01 = 47,
07 = guards, 03 = pimp, ...; 25-30-bone 3ds Max biped with Bip01); Contracts = per-character-type sets
(`_Anims\Hero\Hero.anm` 258 clips, `_Anims\Reg_Male\Reg_Male.anm` 275, `Female_Reg` 142; 52 bones, no Bip01,
5 fingers). Mapping proven for 47 (anm_crouch_port: Bip01 = PELVIS x inverse(Pelvis rest), Neck/Head constant
correction, fingers 0-2). For NPC victims the same map onto Skeleton 07 (guards) then rr_frisk_anim's copy to the
other skeletons.

Paired clips found in Contracts (47 side / victim side), and where they fit in C47:

| takedown | Contracts 47 | Contracts victim | C47 slot it can replace | engine work |
|---|---|---|---|---|
| syringe | `Kill_Syringe` (+`UB_Hold_Syringe`, `UB_Tighten_Syringe`) | `Kill_Syringe` (Reg_Male, Female_Reg) | `Poison` / `UB_Hold_Poison` / `UB_Prepare` on 47, `Die_Poison` on the victim | none: same names or swap the handle (hero +0x2e25, like the crouch handle swap) |
| fibre wire x4 | `Carrot`, `Carrot_Quick`, `Carrot_Quick_High`, `Carrot_Regmale_Alternative_01..03` | `Die_Carrot`, `Carrot_Quick`, `Carrot_Regmale_Alternative_01..03` | `Carrot` / `Die_Carrot` | none for one variant; random variants = plugin picks a handle per strike |
| knife from behind x3 | `Knife_Regmale_Alt_01..03`, `Cut_Throat` | `Knife_Alt_01..03`, `Die_Throat_Cut`, `Die_Throat_Cut_Alt_01` | `Cut_Throat` (+0x2e41, knife fn 0x0fde8750 already cycles 3 stab ranges by a counter +0x2e99 % 3) / `Die_Throat_Cut` (only Skeleton 07 today) | small: per-strike handle choice |
| meat cleaver behind | `Meatcleaver_Behind` | `Meatcleaver_behind` | the item already exists: `KnifeMeatCleaver` is a Hands-6 knife, so it takes the knife path (`Cut_Throat`). C47's 47 set also has a `Stab_MeatCleaver` clip (and `Ub_Stab_Injektion`) that no code or script names (I: cut content) | small: plugin picks the clip by item name on the knife path |
| katana / pool cue | `Stab_Katana_Regmale`, `Stab_Pool_Cue_Regmale_01`, `UB_Tighten_Katana(_Behind)`, `UB_Tighten_Cuestick_Behind` | `Stab_katana`, `Stab_Pool_Cue` | none | new items (models too) + hero branch |
| rifle butt | `Punch_Rifle_01`, `Punch_Rifle_Close` | `Punch_Rifle_01/02/Close` | none | new action |
| club / axe swings | `UB_Swing_Club(_Low)`, `UB_Swing_Axe`, `UB_Miss_*`, `UB_Tighten_*` | generic `Hit*` reactions | none | new melee system |
| chloroform (non-lethal) | `UB_Hold_Chloroform`, `UB_Tighten_Chloroform` | (none; uses the floor/dead pose) | could be a 2nd sedative item on the `*Poison*` path | as syringe |

**Melee classes = the item's `Hands` value** (all 13 levels, c47spk survey): 0 = misc items, 1 = pistols (+ the NPC
Stungun), 2 = rifles, 3 = SMGs, 4 = carried objects (suitcases, pig, flower box), **5 = PianoWire, PoisonInjection**
(wire/syringe path, 0x0fde8280 / 0x0fde7db0), **6 = KnifeKitchen, KnifeMeatCleaver, KnifeOyabun, KnifePentagon**
(knife path 0x0fde8750), 7 = Compass, 8 = Franchi shotgun.

Clip lengths (decoded): C47 47 `Poison` 65 frames, `Ub_Hold_Poison` 51, `Carrot` 146, `Cut_Throat` 27; victims
`Die_Poison` 52 (Sk07) / 50 (Sk10), `Die_Carrot` 121-146, `Die_Throat_Cut` 57 (Sk07 only). Contracts `Kill_Syringe`
is **281 frames** on both sides (11 s; 47's root moves (-45, 0, 67) by the end, the victim's not at all) -> trim it
to the jab + fall, or the strike delays (40.0 / 100.0 passed to 0x0fdb2800) and the player's lock-out won't fit.

Count: **9 drop-in pairs** (1 syringe + 4 wire + 3 knife + cleaver) on today's engine paths; katana and pool cue
need new items (models too); rifle butt / club / axe need a melee system. All shipped only as an install-time conversion
from the player's own Contracts copy (same rule as the crouch).

Converter needs (beyond anm_crouch_port): the victim (Reg_Male / Female_Reg) -> C47 NPC skeleton map (measure
like anm_walk_cmp on a shared clip, e.g. Walk_Forward / Die_Forward); the RELATIVE placement of the pair (C47
places the victim itself in 0x0fde7db0 / 0x0fde8750 at a fixed offset, -50/-60 units; Contracts' pair has its own
root offset: read both GROUND tracks at frame 0 and bake the difference into the victim's root, or tune the
offset); clip length agreement (the engine's strike timing via 0x0fdb2800(time, callback) uses fixed delays:
40.0 / 100.0 for poison/wire, so a longer Contracts clip may need those floats patched).

## Staged plan

1. **Sedative syringe, data only** (C47 tools, no engine RE left): shop = close-combat mask bit 0x100 per laptop; copy `PoisonInjection` (item + inventory entry +
   Full/Empty states + model) into the levels that should have it (c47_transplant technique) as
   `SedativePoisonInjection` (name must contain "Poison"), locale "Sedative syringe", shop entry (`tasks/` shop
   format notes). Copy `Die_Poison` onto every NPC skeleton (rr_frisk_anim technique). Test: headless strike on a
   guard -> victim dead with Die_Poison.
2. **Sedated, not killed:** c47menu hook at the strike (0x0fde7db0 ProjectileHit send, or the item check at
   0x0fde8280) records the victim; rating.rs counts it as "sedated" (no SA loss for the kill itself; body found
   still counts); 2-use counter removes the item after the second hit. Mission-fail scripts that fire on
   OnDead (C1_4 HerbShopOwner, C2_1 Ivan ...) still fire: decide per level (probably keep: the mission needs them
   awake).
3. **Contracts syringe clip:** port `Kill_Syringe` (47 + Reg_Male victim) with the crouch converter extended to
   victims; play it via the existing slots.
4. **Wire + knife + cleaver variants** (8 pairs): port, then a per-strike random handle in the plugin.
5. Later: new melee items (cleaver/katana/pool cue), rifle butt, chloroform.

Open (needs a game run): what the syringe does on a skeleton without Die_Poison; whether any engine code empties
the syringe; the exact ProjectileHit damage struct (local_58 in 0x0fde7db0) if a "no kill" variant were wanted.
