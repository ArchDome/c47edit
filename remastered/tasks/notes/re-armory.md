# Armory - research + plan (A2, 2026-12-10; static only, nothing built)

Owner's wish: every weapon from every mission can be bought in the shop, but each one unlocks only when 47 ENDS a
mission carrying it. Plus the owner's "secret" weapons. Sources: GOG FRESH level zips + HitmanDlc (scripts used:
J:/tmp/a2_armory_scan.py, a2_listed.py, a2_hands.py, a2_knife.py; findings below are what they printed).

## How the shop decides what it lists (needed for everything below)
- HitmanDlc item table 0x0feb63b0: 63 rows {flags 0xTTSS_bbbb, name, hires name, f32, ptr, u32} (+ our rows,
  shop_rows.rs). SS = section: 0x01 close combat, 0x02 pistols, 0x04 SMG, 0x08 sniper, 0x10 rifles, 0x20 shotguns,
  0x40 heavy, 0x80 equipment. bbbb = the item's bit inside its section (16 per section).
- Each laptop's StateEquipment (after `<end ZWINGROUP_StateEquipment>`): 3 numbers (money / tier thresholds), then
  24 masks = 3 TIERS x 8 sections in the order close combat, pistols, SMG, RIFLES, SNIPER, shotguns, heavy,
  equipment. The fill code (0xfd30c19..0xfd3133e) reads them one by one and calls AddAvailableEquipment 0xfd316e0
  (row, tier) for each row with (mask & flags) and the section bit.
- Tier: a row shows only if its tier <= state+0x46. +0x46 = 3 if a profile number >= state+0x42, 2 if >= +0x3e,
  else 1 (2 with no profile) (0xfd30b6d). Most likely the bank balance vs the laptop's two thresholds: richer = more
  guns. (Inference; a game check would confirm.)
- AddAvailableEquipment finds the item GROUP in the LAPTOP level by name; missing -> "WARNING: Unable to find item %s"
  and no row. The PRICE comes from that group's `Price` property (0x100066), NOT the table's float. The 3D preview
  is the laptop's `<X>_Hires` group (table hires name); the row's small picture is the item's own.
- So a weapon is buyable in a mission only if: it has a table row, its bit is in that laptop's mask, its group is in
  the laptop zip (price/preview), and its group is in the MISSION zip (the level start hands it over by template).

## 1. Weapons per mission that the shop does NOT list today
(stock masks, all tiers; "no row" = no table row at all)

| Mission | In the mission, not in its shop |
|---|---|
| C1_1 | Beretta92, M60, Uzi |
| C1_2 | Pentagon knife, Beretta92, Persuader, R93, MP5, Uzi |
| C1_3 | Kitchen knife, Beretta92, Sawn-off |
| C1_4 | **Chinese sword (no row)**, Kitchen knife, Meat cleaver, **Derringer**, Sawn-off, M16A2, Persuader |
| C2_1 | Beretta92, Sawn-off, AK103, Persuader, Uzi |
| C2_2 | M16A2, Persuader |
| C3_1 | Kitchen knife, Meat cleaver, Oyabun, **Derringer**, **Luger P08**, Persuader |
| C4_1 | **Blowgun**, AK103, R93 |
| C4_2, C4_3 | laptop masks are all 0: nothing for sale there today (check in game) |
| C5_1 | laptop lists equipment only (masks 0 for weapons - check in game); mission has Stungun, Poison injection, wire, pistols, Franchi, M16, Persuader, WA2000, MP5, Uzi |

Shop data per weapon (row / picture / 3D preview):
- Every weapon has a table row EXCEPT the Chinese sword. (Row 7, flags 0x01010080, is a nameless close-combat row
  priced 140 - a free slot the sword could take.)
- Price: every group carries its own `Price` (sword 0, blowgun 0, poison 0 - would need a price set).
- 3D preview `<X>_Hires` groups exist only in some laptops: KnifePentagon (C1_2, C2_1, C4_x), KnifeMeatCleaver
  (C1_3), SawnOffShotgun (C2_1), Blowgun (C4_1, C4_2), Stungun (C5_1), plus the usual guns. NONE exists anywhere for
  the **Derringer**, the **Kitchen knife**, the Chinese sword (needs one made, like the Silverballer preview:
  rr_laptop_silverballer).

## Owner's secret weapons
| Weapon | Item | Where | Row | Preview | Hands | Can 47 take it out? |
|---|---|---|---|---|---|---|
| Derringer (women, C1_4 + C3_1) | GunDerringer, price 800, 4 shots, range 10 m | C1_4, C3_1 (group also in both laptops) | yes 0x01020010 | **none** | 1 = one-hand: **2x box yes** | yes (HeroCanPickup 1, has a button) |
| Taser (orderlies, C5_1) | CloseCombatStungun, price 200, Operation 2, range 2-3 m | C5_1, C5_2, C0_1 | yes 0x01010040 | yes (C5_1 laptop) | 1 (one-hand; dual untested) | **no**: HeroCanPickup 0 and no inventory button in any mission -> set 1 + clone a button |
| Blowpipe (natives, C4_x) | RifleBlowgun, price 0, 2 s between shots, 30 m | C4_1, C4_2 (+ C4_x laptops) | yes 0x02080004 (sniper) | yes (C4_1/C4_2 laptops) | 2 = two-hand: no 2x | **no**: HeroCanPickup 0 (it does have a button) -> set 1 |
| Chef's knife (C1_4) | CloseCombatKnifeKitchen ("KitchenKnife" button), price 35 | C1_3, C1_4, C3_1 | yes 0x01010010 | **none** | 6 = melee | yes |

Chef's knife vs the stock knife (Pentagon): the same item class and the same numbers (TimeBetweenShot 0.5,
DamageMul 1, range 50 m, throwable via AmmoKnife). Only the model (KnifeKitchen) and the price differ (35 vs 50).
C1_4 also has the Meat cleaver (also the same numbers, price 30) and the Chinese sword (an NPC prop: no row,
HeroCanPickup 0, no button).

`Hands` = the hold type (also hero vfunc 0x790/0x794): 1 one-hand gun, 2 rifle, 3 SMG, 5 wire/syringe, 6 blade,
8 shotgun with stock. **Dual wield takes Hands = 1 only.** That's why two sawed-offs work (1) and two Uzis don't (3),
game-checked today. The 2x box should key on Hands = 1: pistols, sawed-off, Taser. (A cheap backburner experiment
for the Uzi: set its Hands to 1 in a copy and see what the poses do.)

## 2. Reading 47's inventory at mission end
- Hook: rating.rs `rt_screen_begin()`, "a mission ended WELL" (stats frozen, hero alive). profiles.rs and
  notoriety.rs already hang their end-of-mission work there. It runs only with [Menu] Rating on, so Armory needs
  Rating, or a small own call from the same place.
- Read: checkpoint.rs `inventory(nv, hero, &mut [usize; 64])` (MSG_GETINVENTORYLIST, up to 64 wrappers). Name each
  wrapper as the saves do: its model child (+0x70) -> the Items_Group child that has it ("Uzi" -> "SubUzi").
- What counts: any wrapper whose template is a weapon on the Armory list; our hidden copies (`...2`) count as their
  first copy. Weapons in hand are in the same list (the saves rebuild hand items from it; confirm in the stage-2
  test). A failed / aborted mission and a death don't count.

## 3. Where to keep unlocks
- NOT in Hitman.sav: it is the engine's, encrypted, and rewritten whenever a laptop closes.
- Per profile in our own folder, `C47Saves\<profile key>\` (profiles.rs), next to times.ini / notoriety.ini /
  flags.ini. The progression spec (re-profiles.md layout) already puts "weapon unlocks" there:
  `trophies.ini [Armory] GunDerringer=1` (or flags.ini). Needs feature `profiles` on. No profile = nothing stored,
  shop stays stock.
- One-save-system rule: this is profile progress like best times and notoriety, not a save. A save/quick-load never
  rolls it back: once a mission is finished with the weapon, it stays unlocked. Saves keep only what 47 carries.
- Cheat profile "Kim Bo Kastekniv" (the devs' unlock-all profile): treat it as **everything unlocked; our Armory
  data is neither read nor written**. Detect it ourselves: `strCurrentProfile` (profiles.rs already reads it),
  compared case-blind. The engine's own check was NOT found statically: the name is not in any binary as plain
  text, UTF-16, single-byte XOR, or built byte-by-byte on the stack. It probably goes through the profile file's
  encryption or a hash; a runtime look (~1 h) only if we need to know what else it does.
- Tests: all unlock tests on a normal profile (harness `own_profile=True`), never the cheat one.

## 4. The shop list
- The equipment list is a ZScrollArea "EquipmentPanel" (builder 0xfd31840) under headers Weapons / Ammo /
  Equipment: it scrolls, there are no pages. How many rows fit before it scrolls, and whether the scroll works with
  ~30 weapon rows, needs a game check (stage 0, 15 min with a temporarily wide mask).
- Limits: 8 sections (hard: 24 fixed loops); 16 item bits per section (mask is 32-bit, high half = section bits).
  Use today: close combat 9 + the blank row; pistols 8 + 7 hidden 2x copies = 15 of 16. (The hidden copies never
  need to be listed, so they could move to a spare section if bits run out.) Table length: shop_rows.rs already
  lifts the 63-row limit (25 count compares).
- Listing an unlocked weapon: OR its bit into tier 1 of its section when the laptop fills. That means one hook on the
  fill (or on the 24 mask reads) in c47menu. No level data change is needed for the masks.

## 5. Build stages (rough sizes, agent hours)
0. Game check: the scroll list with many rows; the tier thresholds (money). ~0.5 h.
1. **Data: weapons everywhere.** A build step that copies every Armory weapon's item group (+ inventory button,
   models, sounds, animations) into every mission AND laptop zip that lacks it, with c47_transplant /
   rr_new_pistols' clone tools. This is the spec's "global templates" and the biggest part. Size depends on how much
   each group drags along. ~4-6 h + a game check per mission.
2. **Unlock store + mission-end read:** armory section per profile, rt_screen_begin hook, inventory -> names, cheat
   profile rule, a small "Unlocked: Derringer" line on the rating screen. ~2 h.
3. **Shop:** OR the unlocked bits into the laptop masks (tier 1) at fill time; feature switch `armory`, off by
   default. ~2 h.
4. **Secret weapons:** Taser + Blowgun HeroCanPickup 1 in their missions, a Taser button (clone from C0_1); the Chinese
   sword into the blank row 7 (name, price) if wanted; prices for the 0-priced ones; previews for Derringer / Kitchen
   knife / sword (made like the Silverballer preview). ~2-3 h.
5. **2x box beyond pistols:** key it on Hands = 1 (sawed-off now, Taser if dual works); hidden second copies for those.
   ~1 h.
Total ~12-15 h, stage 1 dominating. Stages 2+3 alone (unlocks among weapons a mission already has) would be ~4 h,
a useful first cut.

## First cut BUILT (2026-12-10 evening; owner: stages 2 + 3; feature `armory`, default off)
- c47menu armory.rs ([Armory] Enabled=1): the unlock at rating.rs rt_screen_begin -> C47Saves\<profile>\armory.ini
  [Unlocked] <item>=1 (2x copies count as their first copy; weapons only); the shop: StateEquipment vtable slot +0x8
  (the fill) wrapped, after it every unlocked weapon in the next mission's list is added with tier 1 (a row already
  listed in a richer tier is moved to tier 1). The next mission = the first C<d>_<d> in the store string
  strLaptopScene ("C1_Hongkong\C1_3_Laptop"). Cheat profile ("Kim Bo Kastekniv", any case): nothing read or written.
- build_mod (armory = yes): appends [Armory] Enabled=1 + one line per mission = the BUILT mission zip's weapon
  groups (tools/armory_lists.py), so only weapons the mission can hand over are offered.
- profiles.rs: + pf_current_name() (read-only accessor).
- Test: tools/tests/test_armory.py (A unlock at the mission end, B profile 1's C1_3 shop lists the Beretta 92,
  C profile 2's doesn't, D the cheat profile writes nothing) - PASS. Normal test profiles only; folders, profiles.ini
  and Hitman.sav restored.
- Rating screen: "Unlocked: Fibre wire, Pentagon knife +8 more" (amber, centred under the profile line; max 2 names:
  a line wider than the window is not drawn at all - the overlay's x goes negative).
- Full build_mod with armory = yes (+ profiles, new_silverballers, dual_pistols): clean, [Armory] lists for 13 missions.
- Not yet: weapons a mission/laptop doesn't already have (stage 1, group copying), the secret weapons (stage 4). Unlocks need profiles + the rating screen on.
