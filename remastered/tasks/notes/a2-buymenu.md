# a2-buymenu (for 023)

Owner (playtest 021): Silverballer + Silverballer SD as NEW shop items (from the owner's Hitman 2 at install time),
Hardballer + Beretta SD back to stock incl. their original sounds, "buy two of each pistol" for the built-in dual wield.

## Done
- e9954e2: the owner's Silverballer sounds (sd_sounds / loud_shot_sound) only with `silverballer = yes`; the default
  gun choice "original" keeps the game's Hardballer / Beretta 92SD sounds. test_sd_sounds checks both choices
  (PASS on this branch's install, FAIL on a main-built install = the old behaviour).

## Two of each pistol: not small
- The inventory merges two items of the same name (FIXES 2026-11-29: a second shop row for the Hardballer charges
  twice but 47 gets ONE). The engine's dual wield (item menu MultipleSelection = Ctrl, the mod's Tab) picks two
  DIFFERENT pistol items. So a second copy = a cloned item per pistol (c47spk clone_subtree / insert_object), a shop
  table slot + laptop mask bit, locale name, inventory picture: the same new-item work as the Silverballer items.
- Spike `tools/scratch/try_dual_clone.py` (C1_4, GunHardBaller cloned as "GunSilverballer" + the slot-7 DLL patch of
  try_silverballer_shop.py, test install restored): the clone is NOT in the item menu after giveall, with or without
  plugins (bar cycle lists every other item). The 2026-11-29 spike (try_silverballer_mission.py) reported it listed;
  something changed since (the build's hi-res Hardballer transplant in C1_4? the DLL?). Next: run
  try_silverballer_mission.py itself on this install to see if the old spike still works, then bisect.
- Still to check once a clone shows: does Ctrl-select of the Hardballer + its clone give the two-gun pose (the engine
  might want two different pistol TYPES).

## Owner 2026-12-10: "Keep my models"
Silverballer / Silverballer SD = new items with the owner's source-art models + the owner's sounds; Hardballer +
Beretta SD stock with the game's sounds (e9954e2). Static work only until the Coordinator posts "game free".

## New shop rows (static, not game-run yet)
- `plugins/c47menu/src/shop_rows.rs` ([Menu] ShopSilverballers=1, default off): copies HitmanDlc's item / shop table
  (0x0feb63b0, 63 rows of 24 bytes + a zero row; only slot 7 is free) into plugin memory with two rows appended -
  GunSilverballer (copy of GunHardBaller's row, pistol bit 0x80) and GunSilverballerSD (copy of GunBeretta92_Silenced,
  bit 0x20) - and points every relocated reference to the table's start at the copy (58 sites, found through the
  base relocation list). Test export c47menu_shop_rows = sites | rows << 16 (expect 58 | 65 << 16).
- `tools/tests/test_shop_rows_static.py`: TEST install, GOG and Steam DLLs: all 58 start references are relocations,
  none points inside the table, the copied rows exist, the bits are free. PASS.
- Next (static): build side per level - clone GunHardBaller -> GunSilverballer and GunBeretta92Silenced ->
  GunSilverballerSD (c47spk clone_subtree, LocaleID renamed), the owner's Silverballer mesh on the clones (the
  silverballer=yes transplant parts), the owner's sounds on the clones (rr_sd_sounds with gun=clone), laptop
  StateEquipment pistol mask |= 0x80 | 0x20, locale Long/ShortNames, inventory pictures.
- Next (game, when free): does the shop list the rows; does the clone reach the inventory (try_dual_clone.py didn't
  show it - but that spike used the file DLL patch; retry with shop_rows); dual wield of an item + its clone.

## Build side (static, 2026-12-10)
- `tools/rr_new_pistols.py` + feature `new_silverballers` (features.ini [silverballer], default no): per level clone
  GunHardBaller -> GunSilverballer and GunBeretta92_Silenced -> GunSilverballerSD in the same Items group (LocaleID
  renamed); missions: the loud clone gets the owner's Silverballer GLBs, the SD clone the c47edit donor's SD parts
  (transplant target_of), and the owner's sounds (RR_SD_* on the SD clone, RR_SB_Shot on the loud one); laptops: the
  clone + StateEquipment pistol mask |= 0x80 / 0x20 (where the laptop has the stock item: C1_1 has no Beretta SD,
  so no SD in that shop - as stock).
- Checked on C1_4 / C1_1_Laptop copies: clones in place, originals keep the game's sounds (vs the GOG level).
- Still to do: locale Long/ShortNames for both, inventory + shop pictures (the owner's green icons exist:
  Weapons_Monitor_*), the SD clone's handling (silenced_stats: Silverballer-like), shop prices; then game time:
  shop rows listed, purchase reaches the mission, fire / reload sounds, dual wield with two different items.

## First game run (2026-12-10, tools/scratch/try_new_pistols.py, C1_4 private copy + c47menu ShopSilverballers=1)
- shop_rows: 58 sites repointed, 65 rows (state 0x41003a).
- The item menu lists an item only through its InventoryListItems ZBUTTON (monitor picture ref, item name, item
  group ref): without a cloned button the clones never showed (that was also the 11-29 / try_dual_clone gap).
  rr_new_pistols now clones the button too. Then giveall: GunSilverballerSD + GunSilverballer in the menu next to the
  Hardballer / Beretta SD; each can be selected and fires (HUD clip 7 -> 5, SD 15 -> 13; the SD clone still has the
  Beretta's 15 rounds = the silenced_stats step for the clone is open). HUD shows the raw item names (no locale yet).
- Dual (Hardballer, then Ctrl + Silverballer): HUD shows only the Silverballer, camera looked up - not judged yet.

## Static round 2 (during the 022 build, no games)
- Locale: patch_locale adds GunSilverballer "Silverballer" / GunSilverballerSD "Silverballer SD" after the stock
  pistols' resources in both folders (long + short names).
- Inventory pictures: each new button gets its own cloned monitor picture (Weapons_Monitor_Silverballer / _SD) with
  the owner's green icons (LOUD_ICON / SD_ICON); the stock pictures are untouched.
- SD clone stats: 7 rounds, damage x1.5, precision 0.6, near range 10 m (silenced_stats); stock Beretta SD keeps 15.
- Still open: the laptop shop's (i) preview / price for the new rows (the rows copy the Hardballer's / Beretta SD's
  hi-res name and values), real shop purchase, dual wield check - game time.
- Shop (i) preview: the new rows name their own hi-res groups (shop_rows.rs: "Weapons\Silverballer_Hires",
  "Weapons\SilverballerSD_Hires"); rr_new_pistols.preview_zip clones the stock Hardballer_Hires /
  Beretta92_Silenced_Hires groups per laptop under those names and puts the owner's models in them
  (rr_laptop_silverballer apply_zip / apply_silenced now take the target paths). Checked on C1_2 / C3_1 laptop
  copies (2 previews each, stock groups kept). Risk to check in game: a laptop that has the row but not the group.

## Game checks (2026-12-10 afternoon, TEST built with new_silverballers = yes + [Menu] ShopSilverballers=1)
- The shop first listed NO new rows although shop_rows was active (65 rows, 58 sites): the laptop's per-section loops
  (0x0fd30c19.. and 0x0fd31b7c) stop on a hard-coded row count `cmp eax, 63`, not on the zero row. shop_rows.rs now
  raises those 25 compares too (export: counts << 24 -> 0x1941003a); test_shop_rows_static checks them (TEST/GOG/Steam).
- Then (tools/scratch/try_shop_new_pistols.py, real menu -> C1_2 laptop): rows "Silverballer" $550 and
  "Silverballer SD" $775 listed after the Hardballer; (i) previews show the owner's models; both bought -> both in the
  mission's item menu ("Silverballer", "Silverballer SD") next to the stock Hardballer / Beretta SD.
- C1_2's SD preview was a speck: that hand-made laptop's Beretta SD hi-res is z-long (the donor's own axes), the fit
  assumed y-long; make_xform now picks by the target mesh's longest axis (only C1_2 is z-long; fresh laptops y-long).
- In mission (scratch/try_new_pistols.py --built, C1_4 + giveall): both selectable, fire; HUD names right; the SD has
  7 rounds (clip 7 -> 5). Ctrl + a second DIFFERENT pistol only switches guns (no dual) - expected: the built-in dual
  wield is two copies of the same item = the next step ("buy two of each pistol").
- Notes for the build: the TEST/release c47menu.ini needs ShopSilverballers=1 when new_silverballers = yes (today set
  by hand in the TEST install) - to wire into build_mod next.
- Harness: with sound=False the ASI loader doesn't run, so menu-route scripts must inject the install's c47menu.asi
  (plugins=[...]) or the plugin isn't there at all.

## Dual wield + the "2x" box (2026-12-10 evening; feature dual_pistols, c47menu [Menu] DualBuy, default off)
- Dual wield works natively (owner's way: hold Tab in the item menu, click two pistols): any two DIFFERENT items
  (scratch/try_dual_owner.py reads hero vfunc 0x78c right hand, 0x788 left; 0x794 = the left item's TYPE, 7 = empty hand, fp_hands.rs). Same item twice merges.
- Shop money (scratch/probe_shop_money.py): the toggle 0x0fd32c60(flags) charges / refunds the entry's price AT THAT
  MOMENT; entries in StateEquipment +0x54 map (vfunc 0x20(flags) -> node, entry = node + 4: +4 price, +0x2c bought);
  checkbox command id = 0x10000000 | flags. Shop sections: 8 (0x10000..0x800000), mask = 32-bit, free pistol bits
  0x100..0x8000. The equipment list is a ZScrollArea "EquipmentPanel" (scrolling exists - for the Armory).
- 2x box (dual_buy.rs): see its header. Game-checked C1_2: boxes on the 5 listed pistol rows, Hardballer 2x ->
  -550, mission: GunHardBaller2 handed over, Tab + both -> two Hardballers.
- Limits now: 2x is per briefing visit (a new briefing starts with all boxes off); only on pistol rows the laptop
  lists; the first dual pick right at mission start once failed (timing) - a second try works.
- Owner 16:16: no auto dual - 47 starts every mission with nothing equipped; both guns only go in the inventory.
- Sawed-off + Uzi, owner's way (scratch/try_dual_uzi_sawn.py: C1_4 with hidden clones GunSawnOffShotgun2 / SubUzi2
  cloned like rr_second_pistols, Tab + click both): two sawed-offs -> right AND left hand hold a SawnOffShotgun
  (also sawed-off + Hardballer) = dual works, so it can get the 2x box once it has a shop row. Two Uzis -> right
  hand Uzi, left hand stays EMPTY (type 7), the same with Uzi + Hardballer: the engine refuses an Uzi as part of a
  pair. The menu side is fine (MultipleSelection, CUI 0xfcf568d, takes both picks); the refusal is in the hero's
  take-item queue (vfunc 0x5b0 action bits, slot A bit 0x200). Missing for dual Uzis: (1) the engine's "may go to
  the left hand" check (find + patch: ~2-4 h RE, unknown risk), (2) then whether the two-gun poses (Aim_Two,
  firing from the left hand) work with an SMG - unknown until (1) is done; new animations would be out of reach.
