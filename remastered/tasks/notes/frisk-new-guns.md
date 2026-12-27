# frisk-new-guns: searches that know the mod's own weapons (2026-12-25, autopilot shift)

State: written, static test passes, both script texts parse without errors. **Not built, not run in a game.**

## The fault
- The brothel search in C1_4 (rr_patdown.py) and the SWAT ID check in C5_1 (rr_swat_ids.py) ask for each weapon by name, from
  a list of the stock level's weapons. New Silverballers, second pistols and Armory weapons have other names.
- So with the playtest preset (all three on since 023) 47 walks past both with two Silverballers. In C1_4 the pimp missed 20
  of the weapons the level then has, in C5_1 the SWAT men 20 guns.
- Found by Antigravity (old patch G1-1). Not applied as it was: two names in it do not exist (RifleMiniGun, Shuriken), and it
  asked for all of them in every build, also where the level has no such item.

## The fix
- rr_weapon_names.py: the level's own list + what the switches that are on add. build_mod hands the switches over.
- With the three switches off both texts are the same as before, byte for byte.
- tests/test_frisk_weapons.py: all 8 mixes of the switches, the names in the script text against the weapons the level has
  by the clean levels and the features' own tables. `--old` fails on 14 of the 16 pairs.

## Left
1. build_mod with the playtest preset, compile_check C1_4 and C5_1 (the pimp's search function now has 74 questions, 34 before).
2. In game: test_patdown and test_c5_swat_ids as they are, then once each with a GunSilverballer and a GunHardBaller2 in 47's pockets
   on a preset build: does Item.GetRef find a cloned item by its new name? By reading yes (the name is the item group's), not seen yet.
3. The banana (cheat) is left alone on purpose: the pimp does not take fruit.
