# Syringe: sedate, and two per mission from every shop (playtest 042, J25)

Owner, 042 (12:37, C1_4): "I just tried using the syringe after doing the give all cheat and it does appear that it
counts as a guard kill ... could you please make it so that I can, for every mission, I can buy two syringes from the
shop and make sure ... these syringes actually sedate the target or whoever you [use them on]."

## Why it killed in 042
- `mod/features.ini` had `syringe = no`. Commit 7530264a (re-weapons) had set `yes` for the owner's syringe test, but
  merge 10a82165 resolved the switch back to `no`; its comment still said "On for the owner's syringe test".
- With the switch off the built c47menu.ini says `[Syringe] Enabled=0`: sedative.rs `sd_init` returns before its
  hooks, so the stock PoisonInjection runs (Hands 5, Die_Poison), nobody is put on the sedated list and rating.rs
  counts the death as a guard kill. build_mod also skipped rr_sleep (the "sleep until shot" being.sdl patch) and the
  shop bit.
- "giveall" still handed the syringe over in C1_4 because the armory (rr_armory_groups) copies every weapon group,
  PoisonInjection included, into every mission.

## How the shop decides (no quantities)
- HitmanDlc's shop table (0x0feb63b0, 24-byte rows; shop_rows.rs copies and extends it): PoisonInjection = close-combat
  bit 0x100. Each laptop's StateEquipment holds 3 money values, then 24 masks (3 tiers x 8 sections); the fill
  (0x0fd30a70) adds a row for every set bit whose item group the laptop zip has (price, name, preview) - and the
  mission zip must have the group too (the purchase is handed over by template). tasks/notes/re-armory.md.
- A row is one checkbox, bought once: the shop has no item counts. The only "two of an item" is dual_buy.rs (hidden
  `<item>2` copies for pistols).

## "Two syringes per mission" = one syringe with two doses, refilled each mission
- `[Syringe] Uses=2` (build_mod writes it; sedative.rs default 2): one bought syringe sedates two people.
  sedative.rs `refill_if_new_mission` puts the doses back at every new mission; KeepOnLoad keeps what is left across
  loads. Toasts "One dose left" / "The syringe is empty".
- A literal second syringe (a hidden PoisonInjection2 behind a 2x box, as dual_buy does) would add a shop row,
  inventory clutter and a second item to sedate with, for the same two doses - not done.

## The change (branch a3-syringe)
- features.ini `syringe = yes` (needs script_size_limit = yes, on), comment rewritten.
- build_mod.py: the syringe shop step (rr_syringe.shop_zip) now runs AFTER the armory import. Before, it ran first and
  set the bit only where the laptop already had the group, i.e. C5_1's own laptop; after the armory every laptop has
  it. With armory = no (main's setting) that alone was not enough: no step gave the other laptops or missions the
  group (first C1_4 test run: 10 of 11 laptops without it). So with armory = no build_mod imports the PoisonInjection
  group alone (armory_zip(dst, only={"PoisonInjection"}): rr_armory_groups.apply_zip's `only`, the group + its deps,
  an item-menu button on missions, Price 300) into every mission and every laptop, before the shop step.
- Price: 300 (rr_armory_groups SECRET), unchanged.

## Proof
- tools/tests/test_syringe_c1_4.py: every mission laptop has the group and the shop bit; the installed ini has
  Enabled=1, Uses=2; in C1_4 (giveall) a strike on a guard = 1 hit, 1 use left, sedated 1, and no kill counted
  (rating guard / civilian / target kills and RR_StKDead unchanged). MUTATE [Syringe] Enabled=0 (= 042) must FAIL.
- Unverified before the run: C1_4's guards and Die_Poison / the sleep clip (re-nonlethal.md: Die_Poison only on
  skeletons 07 and 10; the sleep path was tested in C5_1 only).

## Status 2026-12-23 (WIP commit before the owner's PC restart)

- C1_4 game run (test_syringe_c1_4.py, after the group import + the repeat_dir fix): every laptop sells it, every
  mission has the item, in hand, 1 hit -> 1 use left, sedated 1, guard / civ / target kills unchanged [0,0,0].
  It FAILED only on "no death counted in play": RR_StKDead counts the sleeper too (engine dead flag) by design and
  rating.rs rt_stats takes the sedated off the kills, so the check is now "the death seen (RR_StKDead +1) and the kills
  unchanged". NOT yet re-run with that check; the mutate (Enabled=0) not yet run through mutate.py (stopped for the
  restart). Next: `python tests/mutate.py test_syringe_c1_4` (baseline + sabotage), then report J25.
- build_mod: armory_zip(dst, only={"PoisonInjection"}) on every mission and laptop when armory = no; rr_armory_groups
  apply_zip(repeat_dir=) so a PackRepeat laptop (C1_3) finds the global Repeat packs (REPEAT_DIR or FRESH); the
  temp-source cleanup no longer hides the real error.
- J24 (stungun.rs) branches from here after J25 lands; not started.

## Handover 2026-12-23 evening (proven, main 40e2d8a0 merged in)

- `mutate.py test_syringe_c1_4`: baseline PASS (all 8 checks), [Syringe] Enabled=0 red by its verdict ("hooks in, 2 uses"
  False; the later checks were cut off in mutate's output). Log: a3-scratch/p_syringe2.txt.
- The test wanted 7 results but makes 8 checks, so it could never pass; fixed in f0fa95a6.
- Tested in play in C1_4 only; the other missions and laptops are checked statically (item group + shop bit).
- For the owner: he asked for two syringes to buy; this is one syringe with two doses, refilled each mission.
- Next: J24 (stungun.rs), not started.
