# lost-gun: a gun on the floor is gone after a load (2026-12-25)

Branch lost-gun, off main 243e8184. Found by the C1_2 soak, seed 47 (notes/hear-tests.md): one Uzi on the floor at the save, none after F9.

## Cause
- The gun IS saved. The load makes it again by giving 47 one of its kind and telling him to drop it (saves.rs witems_restore).
- The engine lists 47's items in a chain of blocks of 32 (block: +0 previous, +4 next, +8 count, +0xc refs; add = 0xfe7e130).
  checkpoint.rs `inventory()` read only the first block. With more than 32 items the Uzi given to him was never found, so never
  dropped; each of the 7 checks (witems_verify) gave him one more.
- So it needs more than 32 items in 47's inventory. The soak starts with `giveall` (65 items; also the "Give all" cheat phrase).
  With the normal start items (7) the old plugin puts the gun back correctly.
- Same cause, worse: everything past the 32nd item was not saved at all.

## Measured (test_saves_dead_gun.py, C1_2, preset install, one guard killed, F5, F9)
| plugin | items | Uzi after the load | 47's items after the load |
|---|---|---|---|
| old | 7 | 1, 2 cm off | all |
| old | giveall | 0 | 25 lost (22 kinds, one of them the item without a model), 7 Uzis too many |
| fixed | giveall, two loads | 1, up to 6 cm off | all 64 that have a name |
| fixed | 7 | 1 | all |
| old | giveall, TWO guns | 0 of 2 (made 2, given again 14) | 24 lost (all with a name), more {'Uzi': 15} |
| fixed | giveall, TWO guns, two loads | 2, up to 6 cm off | all 64 |

With two guns the later check had to repeat a drop (1 in the first load, 1 more in the second); it now finds the gun and does.
The C1_2 soak, seed 47 (no sound), passes with 10 loads, but its log does not say whether a gun lay there at its last save: the
small test is the proof. Also passed: test_saves_items, _many_items, _giveall_uzi, _uzis. Seed 61 of the all-extras soak (two
Uzis, made 2, given again 14 / 28 / 42 = 2 x 7 per load, starts with giveall) has the same counters; not run again here.

## Changed
- `inventory()` follows the whole chain, up to 128 items (was 64: giveall is exactly 65), and frees the engine's extra blocks (each
  read of a longer list used to leak them). A save still keeps 64 items: its file format is unchanged, old saves load.
- Tests: `tc.list_refs` reads the whole list; used by tc.inventory, item_msg_probe.inv and the soak. They had the same fault, so no
  test with giveall could see the lost items. tc.inventory leaves out an item with no model (giveall makes one).
- Overlaps with branch draw-tests in tc.inventory and the soak's safe_inventory: keep both (its item_model, this list_refs).

## Open
- Item 65 and later (with a name) are still not saved. Not reached with giveall in C1_2; other levels not counted.
- A save made by an older version has already lost what was past its 32nd item.
