# Vanilla "mission grade": shop tiers on the equipment laptop (RE, 2026-12-09, static only)

Static analysis only: HitmanDlc disassembly (capstone) + Ghidra export, plus StateEquipment data read from the GOG FRESH
laptop zips (read-only, via tools/c47spk.py). No game runs.

## Summary (plain language)
- The grade is **not** a separate loudness score. It is your **bank balance (Credits)** when the next mission's
  equipment laptop opens. Loud play lowers the balance, because the debriefing charges a **fee per unnecessary kill**.
  So "how loud you were" = how many fee-carrying NPCs you killed (plus how much you spent and earned).
- Each laptop has three shop tiers: **A** (always offered), **B** ("Xtra") and **C** ("Super"). The laptop data
  holds `Payment`, `B-Requirements` and `C-Requirements` (credits). Balance < B -> tier 1 (A only); B <= balance < C ->
  tier 2 (A + B); balance >= C -> tier 3 (all). Locked items are still listed, in grey, with no checkbox.
- **Not counted:** shots, alarms, being spotted, witnesses, bodies found, 47's deaths, restarts/saves. Only kills
  (by NPC iDNACode category) and money.
- `lNumberRestarts` (the lead in the task) is a different thing: the number of in-mission saves for the level and
  difficulty (table below). It has nothing to do with the tiers.

## The rule (StateEquipment constructor 0x0fd30a70)
1. Reads from the StateEquipment object's data (schema string at 0x0fee8930):
   `LONG Payment; LONG B-Requirements; LONG C-Requirements;` then 24 `enumbits` masks: CloseCombat, Handguns, SMGs,
   AssaultRifles, Snipers, Shotguns, MachineGuns, Items (tier A), the same 8 with an `Xtra` prefix (tier B) and with a
   `Super` prefix (tier C). Then two SNDREFs (ViewItemSnd, NoMoneySnd).
   Fields: Payment -> this+0x36 (double; also published as property `MissionPayment`), B-Req -> this+0x3e,
   C-Req -> this+0x42.
2. Loads Hitman.sav (HitmanSave object 0x0fd246b0 / load 0x0fd251f0), takes the current profile, then
   profile->vfunc 8 = current LevelSave record +0 = **Credits** (record = {Credits, Level, ?, clothes string ...}).
3. No profile (`strCurrentProfile` unset): tier = 2, money check off (+0x4a = 0), shop on (+0x4b = 1).
   With a profile: credits < C-Req ? (credits < B-Req ? 1 : 2) : 3 -> **this+0x46**. Money check on (+0x4a = 1).
4. Shop tiers only apply if this+0x1a == 2 (the between-missions laptop) **and** profile vfunc 0x40(level) is true.
   0x0fd24430 returns false for level ids 0x2a, 0x2b, 0x34 = **C4_2, C4_3, C5_2**: those carry over the inventory
   instead (no shop).
5. Creates the shop rows: for each tier t (1..3) and category bit (0x10000 CC, 0x20000 pistols, 0x40000 SMG,
   0x100000 assault, 0x80000 sniper, 0x200000 shotgun, 0x400000 MG, 0x800000 items) every entry of the static shop
   table 0x0feb63b0 (24-byte rows: flags, name, model, ...) whose low bits match the mask becomes an item with
   item+8 = t (0x0fd316e0, second arg).
6. An item can be bought only when item+8 <= this+0x46 (0x0fd31840, 0x0fd31e30) and, with the money check on,
   its price < credits left. Rows above the tier are drawn grey (130,130,130) instead of green (110,170,100).
7. The same constructor writes `lNumberRestarts` = table 0x0fd25e60(level, difficulty).

## How the balance changes (debriefing init 0x0fd2e7c0)
- Kill fees: for each entry of the kill table `lGlobalKillsReftab` (count per iDNACode, incremented by
  LevelControl KillPerson -> 0x0fd07720 -> 0x0fd236d0; see re-objectives.md), fee = count x the number in the locale
  resource `<level>/Post_laptop/Kills/<iDNACode>` metainfo (Setup/locale.zip). Missing resource -> 3000 each;
  resource without metainfo -> 0.
- New balance (+0x56) = dHitmanCredits + lHitmanPayment - fees. lHitmanPayment = Payment minus what you bought
  (0x0fd331a0 adds each purchase delta to +0x36; written at laptop exit 0x0fd32949). Screen lines: Reward,
  Expenses, "Unnecessary kills: N x -fee", TotalPayment.
- Balance <= 0 -> "Bankrupt" (Laptop/Bankrupt) and the campaign does not go on.
- On success the balance is stored into the profile's LevelSave record **for the next level**
  (profile vfunc 0x28 = next level id, vfunc 0x14(level, credits) creates or overwrites that record; 0x0fd2f315).
- OPEN: whether the purchase is also taken from dHitmanCredits at the shop (0x0fd22aa0 adjusts it live) and so
  counted twice. A balance check in game would settle it. Starting credits of a new profile are not found yet.

## Fees per kill (locale.zip, `<level>/Post_laptop/Kills`)
| Level | Category (iDNACode id) : fee |
|---|---|
| C1_1 | 1 Civilians 5000, 2 Blue Lotus members 3000 |
| C1_2 | 1 Civilians 5000, 2 Blue Lotus members 0 (the targets), 3 Red Dragon members 10000 |
| C1_3 | 1 Civilians 3000, 2 Police 5000 |
| C1_4 | 1 Civilians 5000 |
| C2_1 | 1 Civilians 5000 |
| C2_2 | (empty table: only ids not listed -> 3000 each) |
| C3_1 | 1 Civilians 3000, 2 Police 5000 |
| C4_1 | 1 Natives 5000 |
| C4_2 | 1 Natives 5000, 2 'Tezcatlipoca' 5000 |
| C4_3 | (empty table) |
| C5_1 | SWAT, Madmen, CIA agent, Sanitarium personnel: no metainfo -> 0 |
Kills of a DNA code that has no resource cost the default 3000 (0xbb8 at 0x0fd2e9b0).

## Thresholds and tiers per laptop (GOG FRESH data)
Campaign order (profile vfunc 0x28): C1_1 > C1_2 > C1_3 > C1_4 > C4_1 > C4_2 > C4_3 > C3_1 > C2_1 > C2_2 > C5_1 > C5_2.
| Laptop | Payment | B at | C at | A (always) | B adds | C adds |
|---|---|---|---|---|---|---|
| C1_1 | 0 | 0 | 0 | Oyabun knife, fibre wire, Hardballer, R93, compass, binoculars | - | - |
| C1_2 | 12000 | 7500 | 10800 | Oyabun, wire, Hardballer, car bomb, compass, binoculars | Desert Eagle, silenced Beretta, Kevlar | - |
| C1_3 | 15000 | 14000 | 18500 | Oyabun, wire, Hardballer, silenced Beretta, Kevlar, compass, binoculars | Uzi, Persuader | Desert Eagle |
| C1_4 | 20000 | 20000 | 31000 | Oyabun, wire, Hardballer, Beretta, R93, Kevlar, compass, binoculars | silenced Beretta, Uzi, AK47 | Desert Eagle |
| C4_1 | 5000 | 35000 | 49000 | Pentagon knife, wire, Hardballer, AK47, Persuader, Kevlar, compass, binoculars | Beretta, M16, M60 | Desert Eagle |
| C4_2, C4_3 | - | - | - | no shop (inventory carried over) | | |
| C3_1 | 55000 | 70000 | 82000 | Pentagon, wire, Hardballer, Beretta, Kevlar, compass, binoculars | silenced Beretta, R93, Franchi | Desert Eagle, MP5 |
| C2_1 | 50000 | 75000 | 100000 | Pentagon, wire, Hardballer, silenced Beretta, GPS x2, Kevlar, compass, binoculars | MP5, WA2000, Franchi | MP5SD |
| C2_2 | 75000 | 100000 | 170000 | Pentagon, wire, Hardballer, Beretta, MP5, Kevlar, compass, binoculars | silenced Beretta, WA2000, Franchi | MP5SD, Minigun |
| C5_1 | 100000 | 120000 | 225000 | Kevlar, compass, binoculars | - | - |
(C4_2 laptop data says 5000/35000/49000 and C4_3 30000/35000/49000, but those laptops have no shop.)
Decoded with a scratch script (shop-table flags & StateEquipment masks); bit names match the schema's enumbits order.

## Saves per level (lNumberRestarts, 0x0fd25e60; difficulty 0/1/2, assumed Easy/Normal/Hard)
C0_1 0/0/0, C1_1 0/0/0, C1_2 3/1/0, C1_3 3/1/0, C1_4 5/2/1, C2_1 3/1/0, C2_2 4/2/1, C3_1 3/1/0, C4_1 5/2/1,
C4_2 3/1/0, C4_3 5/2/1, C5_1 3/2/1, C5_2 0/0/0. LevelControl 0x0fd04f40 reads it into +0x3d0/+0x3d4.

## Where it persists
- Hitman.sav (XOR-obfuscated, checksummed; loader 0x0fd251f0, writer near 0x0fd24e50): per profile `LevelSave`
  blocks with `Credits`, `Level`, `Clothes` and inventory. One record per level reached; the balance carries from
  mission to mission and never resets, except: a new profile, or replaying an earlier level (which overwrites the
  next level's record when you finish it).
- During the game: property `dHitmanCredits` (double, laptop display), `lHitmanPayment`, `MissionPayment`,
  `lGlobalKillsReftab` (cleared at mission start/end 0x0fd23290).
- The tier itself is never stored. The laptop works it out again each time it opens (StateEquipment +0x46).

## How a mod can read or show it ("Badass rating" HUD)
- Live in a mission: projected balance = dHitmanCredits + Payment - spent - sum(kills[dna] x fee[level][dna]).
  The kill counts come from lGlobalKillsReftab (re-objectives.md shows how to read it). The fee table and the NEXT
  laptop's B/C requirements are static data: build_mod could write them into c47menu.ini (like `[RatingTargets]`),
  so the HUD can show "next shop: tier A/B/C, N credits to the next tier".
- On the laptop: StateEquipment object +0x46 = tier (1..3), +0x3e / +0x42 = B / C requirement, +0x36 = payment.
- To change the rule: edit the B-/C-Requirements values in the laptop StateEquipment data (c47spk), the masks to move
  weapons between tiers (as rr_syringe.py already does for the close-combat mask), or the fee metainfo in locale.zip.
