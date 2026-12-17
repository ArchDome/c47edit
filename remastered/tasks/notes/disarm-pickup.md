# Disarm by shooting, weapon pickup AI, brave civilians (branch `disarm`, 2026-12-06)

Owner request (playtest 016): shooting a guard's gun / hand / arm makes him drop it, and he must pick it up before he
can fight again; guards pick up dropped weapons the way Blood Money's do; now and then a brave civilian picks one up
and fights back. Addresses: C47 = HitmanDlc at its preferred base 0x0fcc0000; BM = the unpacked exe
(`HitmanBloodMoney.exe` memdump, base 0x400000) and the mission script DLL M11 (`Scriptcs/_gamerelease/M11.dll`).
Tools: own pyghidra project `J:\Tools\reva\work\disarm` (a copy of the knives project, fully analysed), HitmanDlc
decompile export, C47 scripts from `tools/scratch/c1_4src`. V = verified in code, I = inferred, ? = open.

## 1. Short answer
- **C47 already tells the script which limb a bullet hit.** being.sdl's SE_ProjectileHit handler stores
  `ev.LinkNum` in `iLastHitLink` (1 head, 2 torso, 3 left arm, 4 right arm, 5 left leg, 6 right leg) but nothing
  uses it. So "hit in the arm -> disarm" is a script decision; only the drop and the pickup need plugin code (there is
  no script native to drop or take an item). **V**
- **The gun drop already exists:** a dead guard's gun is released from his hand by the TLO frame update
  (0x0fdf6550) with the same steps as 47's own drop. The plugin can run those steps on a living guard. **V**
- **The pickup needs care:** `PullWeapon` gives a guard a NEW gun from his Weapon item group whenever his hand slot
  (TLO +0x7d2) is empty. A disarmed guard must not call it until he has his gun back, or he gets a second gun and
  the dropped one stays on the floor (the duplicated-weapons risk). Re-arming = put the picked-up item back into
  +0x7d2, then `PullWeapon` re-attaches that same item (its other branch). **V (code), ? (live)**
- **Blood Money:** actors have a real pickup action (`ZActionPickupItem`) with a turn and an angle-picked pickup
  animation; hits carry a body-part code that has separate **hand** codes (0x11 / 0x15). I found no
  "shot in the hand -> drop the gun" rule in BM code: the one hand-code check found makes a hand shot on a guard
  crouched in cover count as a head shot. BM's disarm is the close-combat move (ZHitmanActionCloseCombatDisarmTarget).
  The brave-civilian odds are a difficulty setting, `CivilianAttackHMPercentage` 0.5 / 0.7 / 0.75 / 0.9
  (Rookie..Professional). The AI decisions themselves (when a guard goes for a loose gun, when a civilian fights) live
  in the mission-script coroutines and were not decoded. **V for what is listed; the decisions are ?**

## 2. C47: how a hit is located (V)
- SE_ProjectileHit builder = track-link 0x0fdfe170 (re-weapons.md). For each bullet hit:
  1. char vfunc **0x6c0**(out, &hitpos, &dir) = 0x0fd9c130: vfunc 0x57c gives the hit link (bone) index, vfunc
     0x69c(1 << bone) maps the bone mask to a **zone**, and a dot product with the facing sets a front/back byte.
     Out = {zone u32, front u8}.
  2. vfunc **0x6c8**(zone) = 0x0fd9c3d0: the damage factor per zone = `SetDmgMult(la, ra, ll, rl, torso, head)`
     stored at TLO +0x1fa / +0x1fe / +0x202 / +0x206 / +0x20a (x a constant) / +0x20e (x a constant).
  3. vfunc **0x6c4**(&zone, big, weapon) = 0x0fd9c1f0: the hit animation name (`HitShoulderRightFrontBig`, ...).
  4. zone -> LinkNum: 1 -> 3 (left arm), 2 -> 4 (right arm), 3 -> 5, 4 -> 6 (legs), 5 -> 2 (torso), 6 -> 1 (head).
  5. Posted to the NPC's brain ([[sysi]+0x38fd] vfunc 0x64(brain [tlo+0xa43], id, &event)); event fields
     px py pz, vx vy vz, damage, owner, hitAnim, ammoType, linkNum (StdEvents.sdl).
- An arm zone covers the whole arm (the hand is in it; there is no separate hand zone in C47). A bullet does not hit
  the held gun itself: guns in hands are item geoms, and the hit test runs on the character's links. "Shooting the
  gun" can be approximated in the plugin: hit point within ~15 cm of the item in the right hand (I, not measured).
- Guns are carried in the RIGHT hand (UB_Hold_Gun / UB_Shoot_Gun_RightHand; rifles use both hands), so: LinkNum 4
  always, LinkNum 3 only for two-handed weapons (or always, simpler; owner said "hand/arm").

## 3. C47: an NPC's weapon (V)
TLO (ZTrackLnkObj, vtable 0x0feca998) fields: **+0x7d2 = the ZITEM in his hand** (0 = none), **+0x7da = weapon
drawn**, +0x7d6 = an inventory item, +0x44 = his group (the item's owner when held), +0x76e = 1 when dead.
Natives (registration at decomp line ~240600): PullWeapon 0x0fdff720, HolsterWeapon 0x0fdff880, PullLargeWeapon
0x0fe011a0, DoesObjectCarryWeapon 0x0fe01660, GetRightHandRef 0x0fe018c0, GetLeftHandRef 0x0fe01860, SetDmgMult
0x0fdfeb00, Die 0x0fe009c0, BecomeRagDoll 0x0fe009f0.
- **PullWeapon 0x0fdff720:** if +0x7d2 == 0: resolve the TLO's `ZGEOMREF Weapon` property (0x0fdf3380), check it is a
  ZITEMGROUP (vfunc 0x324(0x100066)), **create an item from it** (group vfunc 0x4a0(owner, "", "ZITEM")) -> +0x7d2,
  attach it (item vfunc 0x4c4(tlo, owner, 1)). Else (he has an item): if item vfunc 0x208() (not in his hand) then
  owner vfunc 0x43c(item, 0, 0) re-parents it to him; then TLO vfunc 0x7c4(item) puts it in his hand. Then (not drawn)
  TLO vfunc 0x6cc(item) draws it, +0x7da = 1.
- **HolsterWeapon 0x0fdff880:** vfunc 0x6cc(0, 1), +0x7da = 0, vfunc 0x75c(0, 0, 0).
- **Death 0x0fe007a0** (from Die and BecomeRagDoll): if the gun is out, remember it at +0xa94 with its hand transform
  (+0xa98.., +0xaa4..); clear +0x7d2; time of death +0xa90; MSG_ADDITEMTOINVENTORY for +0x7d6; "InventoryOwnerDied".
- **The death drop, TLO frame update 0x0fdf6550** (vtable slot at 0x0fecac38), while dead and +0xa94 set: for a
  short time the gun follows the hand (item vfunc 0x190), then: TLO vfunc **0x7ac**(); item vfunc **0x4a8(7, 0)**,
  **0x4c4(0, 0, 1)**, **0x120()**; rb = item vfunc 0x248("ZGEOM_QRigidBody", 1); rb vfunc 0xc(1,0,0), 0xc(2,0,0),
  0xc(0x80, 0, msg "Activate"), "SetSndInfo", "SetVelocity" (the hand's velocity); +0xa94 = 0. Same sequence as
  47's drop 0x0fd9e2a0 (re-weapons.md section 3), so a dropped guard gun is an ordinary world item (47 can pick it up,
  saves.rs witems sees it).
- **No pickup behaviour in C47's AI:** no native picks up an item; Guard.sdl / Armed.sdl only PullWeapon / Holster.
  Being.sdl offers WalkToAbsolute / RunToAbsolute(x, y, z), GetObjectPos(ref), PlayAnim (Crouch_Down / Crouch_Up are
  in every character's ZANIMBODY list), so the walk-and-crouch part can be pure script.

## 4. Blood Money (V unless marked)
- **Hit -> body part:** actor damage handler 0x63e630 -> 0x63cc50: actor vfunc 0x328(&hitpos, &dir) -> part 0..9;
  damage x table 0x51cb40 (floats 0x7fb98c..): part 0 x1, **1 torso x4, 2 / 3 head x10 / x15, 4 x1, 5 x2, 6 x2,
  7 x1, 8 x2, 9 x2**; hit animation 0x634000 (4/5 and 7/8 = shoulders, 6/9 = legs); part -> script code 0x633f80:
  1 -> 2, 2 -> 1, **4 -> 0x11, 5 -> 3, 6 -> 5, 7 -> 0x15, 8 -> 4, 9 -> 6** (C47's LinkNum numbers plus two hand
  codes). Posted as actor message **0x921** (0x5c68f0, event +0x24 = the code).
  So parts 4 / 7 are the hands (x1 damage, own codes), 5 / 8 the arms.
- **Script use of the code (M11):** every hit handler turns code 1 (head) with damage > 0 into damage 1000; the
  crouch-in-cover behaviour (0x1003224d) turns a hand hit (0x11 / 0x15) into a head hit when its flag bit 4 is set
  (shooting the hand that pokes out of cover kills). No hand-hit -> drop rule found in the hit handlers read
  (0x1000b548, 0x1002e6c3, 0x1003224d). **So "shoot the gun to disarm" is new design, not a BM port.**
- **Actor pickup = ZActionPickupItem** (class check 0x51f780, ctor 0x51f720 (actor, slot, anim), vtable 0x7748e4,
  serialised fields pItem / m_pAnimPickupItem). Made by the actor action factory 0x51af90: action 3 = pick up with
  the left hand (/PickPut/Left), 4 = right hand (/PickPut/Right); 5 / 6 holster, 7 / 8 pull gun, 9 = drop
  (/PickPut/UB_DropItem_Left). Start 0x520110: the actor aligns to the item and plays the pickup clip chosen by the
  angle to it (sectors 45 / 90 / 135 / 180 deg). Grab 0x520240: if the item is free, its QRigidBody is removed, it
  is attached to the hand bone; a weapon is equipped (item vfunc 0x25c(2, 0), actor vfunc 0x27c), anything else goes
  to the hand slot (actor vfunc 0x4e0).
- **Script imports:** M11 exports ScriptImports at 0x10080e80; an import `DAT_x` = engine function at
  `[0x7f1d20 + (x - 0x10080e80)]` (checked: +0x298 -> 0x6a7810, re-bloodmoney-ai.md). Import 0xa20 = 0x59d220
  (used as a random roll).
- **Civilians:** difficulty settings (0x69e470 property reader) `CivilianHideTime` at block +0x54 = 9 / 6 / 3 / 3 s,
  **`CivilianAttackHMPercentage` at +0x58 = 0.5 / 0.7 / 0.75 / 0.9**. Its reader was not found (no direct
  `[+0x1ac]+0x58` load; it is copied somewhere first), so whether it is a chance per civilian, a share of civilians,
  or a health threshold is **?**. The name and the rising values say "more civilians fight back at harder levels".
- **Not found:** the guard / civilian decision to go for a loose weapon (it is in the mission-script coroutines,
  which call the factory through imports; the imports are thin wrappers without names). Asking more of BM costs a lot
  (no in-game BM runs yet: re-bm-ai's D3D9 hidden-desktop problem), so the C47 design below does not wait on it.

## 5. Port plan
### Stage 1 (first prototype): an arm hit drops the guard's gun; he runs back and picks it up
Feature `disarm` (ini `[Disarm] Enabled=0` default off; one key per line in build_mod).
- **Script (tools/rr_disarm.py, patches being.sdl + Armed.sdl/Guard.sdl in every level, like rr_door_notice):**
  - being.sdl SE_ProjectileHit: after the damage, if still alive, `iLastHitLink == 4` (or 3), not already disarmed
    and a scene-int gate allows it (`RR_DisarmOn`): `bRRDisarmed = true; Com.SetSceneInt("RR_DisarmReq", iRefThis)`.
  - Armed.sdl `drawWeapon()`: does nothing while `bRRDisarmed` (so PullWeapon can't make a second gun).
  - Guard: new state `RRDisarmed`: wait until the plugin answers (`RR_DisarmItem` = item ref, `RR_DisarmX/Y/Z` floats),
    RunToAbsolute to the spot, PlayAnim Crouch_Down, `SetSceneInt("RR_PickupReq", iRefThis)`, wait for
    `RR_PickupDone`, `bRRDisarmed = false`, drawWeapon(), back to AttackTarget. If the gun is gone (47 took it:
    plugin answers -1): flee / hide like a civilian (Neutral's hide) or call for help (BroadcastHelpRequest).
- **Plugin (c47menu `disarm.rs`, game thread from ov_swap like knives/coin):**
  - RR_DisarmReq: resolve the ref (0x0fdf3380), take item = TLO +0x7d2; run the death-drop steps on it (vfunc 0x7ac,
    item 0x4a8(7,0), 0x4c4(0,0,1), 0x120, rigid body 1 / 2 / Activate, optional SetVelocity); clear +0x7d2 and +0x7da;
    write the item's ref and, a moment later (it falls), its resting position to the scene values.
  - RR_PickupReq: if the item is still a level item within ~1.5 m of him (its parent is a level group, like saves.rs
    level_parent): put it into +0x7d2 and let the script's drawWeapon -> PullWeapon re-parent it (owner vfunc 0x43c)
    and put it in his hand (0x7c4); answer RR_PickupDone = 1. Else answer -1.
  - One request at a time (scene ints are global; same rule as knives' RR_KnifeThrower); a queue of 4 in the plugin.
- **Test `test_disarm.py`** (muted, headless, user32 guard): C1_1 or C2_1 (an armed guard in sight): make a guard hostile,
  post an SE_ProjectileHit with linkNum 4 and damage 1 to his brain from the plugin's test export (like knives'
  test thrower), then check: +0x7d2 == 0 within 1 s; a new level item of his gun's template exists (witems_now count
  +1); within 20 s the guard stands within 1.5 m of it; then +0x7d2 == that same item and the level item is gone (no
  second gun: count back to the start); `--stock` = FAIL (nothing drops). Prints the numbers.
### Stage 2: any guard picks up a loose gun he comes across
- Plugin scan every ~0.5 s: level weapon items (witems_now + template is a gun), and for each living unarmed or
  disarmed guard (TLO +0x7d2 == 0 and his Weapon property set, or bRRDisarmed) within ~8 m with line of sight
  (knives' scene ray) -> scene int `RR_PickupOffer = ref` + the spot; Guard.sdl takes it in idle / alert states.
  This is where BM's ZActionPickupItem flow is copied: turn to the item, a pickup clip chosen by angle (C47 has no
  pickup clip: Crouch_Down / Crouch_Up now; port BM's /PickPut/PickUp* clips with the anm tools later).
- Guards who see 47 drop / leave a gun: no extra rule (the scan finds it).
### Stage 3: brave civilians
- Civilians (Neutral.sdl) who hide/flee from 47 and are within ~6 m of a loose gun: roll once per incident against
  `[Disarm] BraveChance` (default 10%; BM's setting 0.5 - 0.9 is too high for C47's crowds until its meaning is
  known; per difficulty later) -> RR_PickupOffer path, then a small combat state in Neutral.sdl: AimWeaponAtThreat,
  FireWeapon in bursts, flee when hit. Natives are on every TLO; civilians have no Weapon property, which is fine for
  the +0x7d2 path (PullWeapon's create branch is never taken).

## 6. Risks
1. **Duplicate guns** (the Uzi bug family): any PullWeapon / drawWeapon while +0x7d2 == 0 creates a new item. The
   script block in drawWeapon must cover every caller (Guard.sdl, per-level guard scripts that call
   `TrackLinkObj.PullWeapon()` directly: LeeHong, TowerGuard, RedDragonMemberRoof, TriadLeaderGuard...). rr_disarm
   must patch those direct calls too, or gate them on the same flag.
2. **Saves (saves lane 2):** a dropped guard gun is a world item and is saved; on load the replay rebuilds the guard
   with his gun (PullWeapon creates one) -> one gun on the floor + one in his hand. The disarmed flag must be saved
   (scene ints RR_* are saved, but per-guard flags need a per-ref key that survives the replay) and the load must
   clear the guard's re-made gun. Coordinate with saves lane 2 before stage 1 merges; stage 1 test covers no save.
3. Script size: being.sdl / Guard.sdl patches need `script_size_limit` like the other guard patches; GSC: separate
   ifs, no else-if chains (rr_door_notice notes).
4. The drop runs on a living, animated character: the hand/arm animation may still hold the item's slot; vfunc 0x7ac
   is what the death path calls first to detach it (not tested on the living).
5. Item ownership: 47 picking up the gun while the guard walks to it must cancel the guard (plugin answers -1).
6. Hit rate: arms are big; every arm hit disarming may make fights trivial. Ini `[Disarm] Chance=100` and only on
   the gun arm by default; owner tunes in a playtest.
7. Knives session (knives.rs) shares the ref-resolve / brain-post helpers; disarm.rs uses its own copies (no edit to
   knives.rs) to avoid merge conflicts.

## 6b. Prior art: SoldierEPilot's Hardcore mod (archive/mods/Hardcore-5-1-0-1705460981; read locally, never bundled)
- Readme: "A bullet to the right arm can disarm guys with handguns or uzi." Pure script, in man.sdl HitByWeapon
  (alive branch): `if (iLastHitLink == 4)` -> `iGun = Item.GetRef(iRefThis, "SubUzi") + ...GunBeretta92 /
  GunDeserteagle / GunHardBaller / GunSawnOffShotgun`; `Item.DetachRHand(iRefThis, iGun); Item.SetOwner(0, iGun);
  Item.SetPosRel(iRefThis, iGun, 0, 0, 0.3, 1, 0, 0)` (placed 30 cm off him, no fall). Every right-arm hit, no chance,
  only those five guns, no pickup, nothing stops a later draw or shots. Same mod: leg / torso hits slow people
  (`ReplaceMove("Walk", "Run")`, `SetMovementControl(0)` when badly hurt) - a BM-like injury idea for later.
- **What it taught us:** gsc.dll has a script `Item` interface (Z:\Engine\GSC\Source\ItemScript.cpp): CreateItem,
  DestroyItem, GetRef(rActor, name), GetName, SetOwner / GetOwner, SetPosRel, AttachRHand / DetachRHand,
  AttachLHand, AttachItem, IsItemAttached, TransferItem, Contents, **PickUpItem(rActor, rItem)**. Not used by stock
  scripts. Stage 2 / 3 candidates: a civilian taking a loose gun (PickUpItem / AttachRHand) may need less plugin code;
  compare with disarm.rs's re-arm (QRigidBody removed, re-parented, +0x7d2 set) in a test before switching.
- Ours vs theirs: any gun (not a name list), the [Disarm] Chance knob, the gun really falls (physics), the guard
  fetches and re-arms with the SAME item, no second gun (drawWeapon / fire blocked while disarmed), he stays unarmed if
  47 takes it, headless-tested. Theirs needs no plugin.

## 6c. 47's pick-up on the NPC skeletons (owner 2026-12-09, branch disarm-021)
**Skeleton survey** (every mission level's Pack.ANM, tools/scratch/skel_survey.py; bones from each set's first clip):

| Skeleton | Bones | Levels | What | Gets RR_PickUp_Gun / disarmable |
|---|---|---|---|---|
| 01 | 29 (Biped, 3 fingers a hand) | all | 47 (the source) | - |
| 02, 03, 05, 07, 08, 09, 10, 11 | 25 (the same Biped, 1 finger a hand; 10 lists Head after the fingers) | 07: all; 10: 10 levels; others 1-5 | guards, civilians, targets | **yes** |
| 15 | dog (Ub_Bark, Attack_Short, ...) | C2_1, C2_2 | guard dogs | no (not humanoid, no gun) |
| 16 | 29 incl. 4 tail bones (Pelvis_1..) | C4_2 | jaguar (Lay, Eat, Jump_Wall, Attack) | no |
| 17 | 23 (no fingers) | C4_2 | a jungle body with walk / turn / die only | no |
| 18 | 14 (upper body) | C0_1 | training dummies (Die_Carrot, Ub_Hit*) | no |

None of the refused bodies carries a gun, so no armed character loses disarming today; the refusal is the safety net
for any level / character without the clip.
- **47's clip:** Skeleton_01 `Pick_Up_RightHand` (243 frames) holds four reaches in a row (floor, low, waist, high);
  the floor reach is frames 0-45 (hand at the floor at frame 20, back to the start pose at 45;
  tools/scratch/pickup_timeline.py). The NPC sets also have their own unused `PickUp_Floor_Left/Right` (07, 10),
  `Pick_Up_Floor_Right` (08), `Pick_Up_Floor_Left` (11), never played by the stock scripts; the owner asked for 47's.
- **Port** (tools/rr_pickup_anim.py, build_mod with `disarm`, after the frisk step): those frames copied onto every
  25-bone set as `RR_PickUp_Gun`, rr_frisk_anim's way (rotations as they are: same Biped axes; 47's Finger1 / Finger2
  dropped; bone lengths from the target's Stand_Relaxed; hips and root scaled by hip height 0.79-1.02; target bone
  order). Check at build: originals decode the same, and on every set the right hand reaches -6..-27 cm (at / under the
  floor plane: the clip reaches a little below where 47's hand meets an item) 32-54 cm in front of the hips at frame
  20-21, unit quaternions. A failed check stops the build. Full disarm = yes build: all 13 missions, 1-7 sets each.
- **Play:** rr_disarm's RRFetchGun plays `RR_PickUp_Gun`, asks for the gun at 0.8 s (hand at the floor), RRRearm waits
  1 s for the clip's stand-up before drawing. Stage 1's fallback `Crouch_Down` is in **no** guard set (handle 0): stage
  1 played nothing at all - he just stood over the gun.
- **Refusal:** disarm.rs asks the character for the clip (character vfunc 0x690(name), 0x0fda5e60, ret 4 - the same
  function crouch.rs uses for 47) before dropping anything; none -> Msg_Sound type 25 -> the script prints RRNODISARM
  and goes back to Attacked with the gun still drawn (no drop, no fetch, no re-draw).
- **Tested** (test_disarm, C1_2 door guard, disarm = yes build): 13/13 PASS incl. "he has RR_PickUp_Gun" and the
  refusal (test export c47menu_disarm_test_noclip(1): RRNODISARM, no drop, same gun in hand and drawn). `--before`
  (clip renamed in the level copy, check off) makes the old behaviour's shots: test-results/disarm_before_pick_NN.png
  vs disarm_after_pick_NN.png; side by side: disarm_pickup_before_after.png.
- **Not done / next:** the gun is re-attached at frame 20 (when he asks), not at the exact grab frame; he crouches where
  he stands when the gun fell at his feet (no step-to / turn-to the gun first, BM's ZActionPickupItem turns to it and
  picks the clip by angle - stage 2); the left-hand clip (Pick_Up_LeftHand) for guns lying on his left is unused.
  rr_secure.py (throw_any stage 4, idle guards securing loose guns) still plays Crouch_Down / Crouch_Up, which the guards
  don't have: it could play RR_PickUp_Gun too (that session's file).

## 6d. Owner bug (playtests 020 / 021, C1_4): "picks up a gun, but it is invisible and he can't fire it" - fixed
Found with test_disarm's new firing checks (shot.rs's shot hook counts shots per gun object: c47menu_disarm_watch;
47 seen, armed with the Uzi, god mode; a control window before the disarm: 12-20 shots in 8 s every run):
1. **Rigid-body flags left on the gun.** The QRigidBody of the drop saves the item's +0x3c flags at set-up
   (0x0fe66820) and sets its own bits (0x8000, 0x10, 0x8; events 0x0fe677f0); removing the component by name on pickup
   (0x284) doesn't hand them back. disarm.rs remembers +0x3c at the drop and puts those bits back.
2. **Not re-filed.** The drop calls item vfunc 0x120 (re-files the item in its room / cell lists, parent 0x434); the
   pick-up did not, so +0x3c bits 0x100000 / 0x2000 (set by the scene-list walkers 0x0fd52e90 / 0x0fd55070) stayed
   off. Now called after the re-parent: the re-armed gun's +0x3c == the drawn gun's (0x04182000) on every sample.
   (Playtest 022: after the re-parent it filed the gun at a wrong spot, and those bits turned out to be no drawn flag
   - 6e; removed again.)
3. **lState.** Re-arm restored the state the gun had when hit; a guard hit mid-burst had 12 (item 0x4a8 always
   re-applies 5 and 12) and that ended the game at 1280x960. Re-arm now always sets 4 (drawn in an NPC hand).
4. **Gone = held, not "moved".** A gun that fell into another room group (off a step) was taken for "47 took it"
   (parent changed) and the guard gave up. Now gone only if its parent is 47's or a character's group (or ROOT / Hero).
5. **He stood instead of fighting.** In a fight the guard's own reaction replaces the RRRearm switch in the same frame
   (RRRearm's print never shows in fights; the stock AttackTarget draws the same gun, hand slot already set), and
   if 47 was out of view he landed in the stock Guard.Alert.Attacked and stood "tense" through his patience (states
   printed by the test: 2 of 4 early runs, 0 shots). The re-arm answer now makes 47 his target right there (Guard.sdl
   RRRearmTarget -> NewTarget, when 47 is armed), and RRAfterRearm sends him to AttackTarget when RRRearm does run.
Result (test_disarm, default = 47 seen; final code): 3 runs in a row PASS, 30-74 shots with the re-armed gun in 20 s;
1280x960 run PASS (the lState-12 case); close-up test-results/disarm_rearmed_center.png / _zoom.png: gun in his hands,
muzzle flash. Test exports added: c47menu_disarm_handitem (TLO vfunc 0x78c), _watch / _shots, _state (script state).

## 6e. Owner bug (playtest 022, C1_4): "after the pick-up animation he turned invisible" - fixed (branch disarm-023)
Reproduced with `test_disarm --level C1_4 --post AsianBodyguardRest2NearBar2 --shoot-during` (C1_2's door guard
never showed it):
1. **The gun's local position was world numbers.** Item +8 is the position under its parent (world = parent +
   local, secure_gun.rs). The pick-up re-parented the gun from the level group to his group and left +8 = the floor
   spot, read under him = twice the spot ([502 202 9912] for a gun at [251 101 4956]: 44 m off in C1_4, near enough in
   C1_2 that its door guard never showed it), for about a second until drawWeapon put it in his hand. 6d's re-file
   (item 0x120 -> the parent's 0x434, which takes the item's bounds) then filed it there, with his group: in that sample
   his group's / TLO's +0x3c changed with it (0x0c18a002 -> 0x0c088002).
   Fix (disarm.rs pickup): after the re-parent, +8 = the spot minus his position; the gun is his again the way
   PullWeapon hands a guard a new gun (item 0x4c4(his ref, his group, 1), 0x0fdff7e0; the drop had cleared it with
   0x4c4(0, 0, 1)); and the re-file is gone (6d's guess - the real 6d fix was the rigid-body bits).
   Note: +0x3c bits 0x100000 / 0x2000 are NO drawn flag: they are 0 on guards that are drawn and fighting before any
   disarm (C1_2's street, C1_4's restaurant) and come and go by place; tried as a check and dropped.
2. **Under fire he never got there.** Every hit (and Guard.sdl's redirect out of his fight reaction) re-entered
   RRFetchGun, which ran and crouched again from the start: playtest 022's snapshots show RRFETCH every 0.3-0.7 s for
   5 guards at once; the C1_4 test (a torso hit every 0.6 s) never picked up in 25 s. Now RRFetchGun keeps a phase
   (iRRFetchPh): re-entered while picking up, it asks for the gun right away (re-armed 0.75 s later in the same test).
- Test check "re-pickup: his gun is where he is (not filed at twice its spot)": from the first frame he holds it again
  to 7 s later, the gun within 1.5 m of him across the floor. Negative control (the +8 fix taken out, C1_4): FAIL,
  4423 cm for the first 7 samples. test_disarm --level / --post pick another level / guard, --shoot-during hits him
  in the torso every 0.6 s while he fetches.
- test_disarm also moved its refusal step after the firing check (its stock "attacked" reaction once kept the guard
  from firing for the whole window - a test artefact: only gun-less skeletons are refused in a game).
- Not done: several guards fetching at once share one RR_PickupReq scene int, so a request can be overwritten in the
  same frame; the loser retries after 3 s (3 tries, then RRUnarmed).

## 7. Session log
- 2026-12-06 (after playtest 017 held disarm back): **install clash fixed.** rr_disarm's line at the top of
  Guard.sdl AttackTarget broke rr_stats' anchor (`state AttackTarget() {\n\t\tOnAttackTarget();`), so
  patch_level asserted with disarm = yes. Disarm now runs LAST of the guard-script edits in build_mod.patch_level
  (its own anchors don't care what others added). New static test tools/tests/test_guard_patch_stack.py: patch_level
  on all 13 mission levels with EVERY feature on (+ big scripts); FAIL on main's build_mod (the same assert), PASS now
  (~7 min, C4_1 takes 4 of them). Proof: a full build_mod run with disarm = yes (exit 0, disarm in all 13 missions),
  then test_disarm on that build (C1_2 with the whole shipped script stack): 11/11 PASS.
  - **Second bug found by that run (game, not test):** the re-armed gun stayed under the LEVEL group (its hand-local
    transform then drew it near the level origin - the guard's hands were empty on screen). The item's QRigidBody,
    still active from the drop, re-parented it to the level on the next frame. Fix in disarm.rs pickup(): remove it
    first (item vfunc 0x284("QRigidBody"), as 47's own take-into-hand does at 0x0fd9ea90), then re-parent under his
    group (group vfunc 0x43c(item, 0, 0)). test_disarm now checks the parent (PASS; screenshot shows the gun in hand).
- 2026-12-06 (paused at the coordinator's order, usage): stage 1 built, WIP commit bf0997a.
  - rr_disarm.py (being / man / Armed / Guard + Personel01 / Scientist), c47menu disarm.rs (da_init / da_frame from
    ov_swap), [Disarm] Enabled / Chance / LeftArm / PickupCm in build_mod, `disarm = no` in features.ini,
    test_signatures lines (static PASS), tools/tests/test_disarm.py.
  - **In game (test_disarm, C1_2 door guard):** hit 1 -> he draws; right-arm hit -> RRDISARM, plugin drop, hand
    slot empty within 0.1 s, the gun falls 85 cm to the floor (lState 4 -> 7, level parent); RRFETCH, pickup at
    1 cm, RRREARMED ~3.5 s after the hit, the SAME item ref back in +0x7d2, drawn. All checks PASS except the
    "no second gun" count, which was wrong in the test, not the game: after re-arm the gun is parented to the guard and
    item vfunc 0x190 then gives guard-local coordinates (-17, 88, -54), so the 3 m world-distance count missed it.
    Fixed: c47menu_disarm_count also counts items parented to him (not yet re-run; the test also prints the gun's
    parent while drawn vs after re-arm, to see whether PullWeapon's re-arm path attaches it the same way).
  - Lessons: GSC - a function after a state in a script is a parse error ("Malformed global event handler
    statement"); new states go after all functions, before the script's handleEvent. Bash heredocs turn `\0` / `\t`
    into raw bytes (AGENTS rule 7): use the Write / Edit tools. Test hits: the guard's SetDmgMult factors (TLO
    +0x1fa..+0x20e) set to 0.01 so two hits don't kill him. Script log needs g.capture_log() right after boot.
    tools/scratch/disarm_compile_probe.py compiles a patched level's scripts in game and prints the compiler errors.
  - Next: re-run test_disarm (expect PASS), --stock (expect FAIL), lint, rebase on main, report the stage to the
    coordinator. Then risks 1-2 (per-level direct FireWeapon calls; saves: no disarm state saved, told saves lane 2).
- 2026-12-06: research done (this note).
