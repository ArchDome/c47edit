# draw-tests: "47 holds PullWeapon" (2026-12-25)

Only test corrections, off pt044. The plugin is not changed. Static checks only: the corrected tests have not run in a game.

## What it was
The soak's failed check "47 holds PullWeapon, not in his inventory" (12-19, 12-21, 12-24, pt044 soak 47) was the test reading 47's
own gun while it was drawn. No gun was lost. A gun item in state 4 (drawn) / 3 (put away) has the group `PullWeapon` / `HolsterWeapon`
as its FIRST child (the engine puts groups first, 0x0fd6c230), and the tests took the first child's name for the item's.

## Measured (one game, C1_4, Hardballer, branch draw-save: test_saves_draw.py --old)
- PullWeapon stood first 200 ms after the draw began, HolsterWeapon 500 ms after the put-away began: one lockstep frame each (~33 ms).
- A save called on each of those frames, the plugin's naming as in 043 / pt044, listed GunHardBaller; both loads gave the same items.

## Corrected in the tests
- `test_checkpoint.item_model`: the item's model, state groups and muzzle boxes passed over. Used by tc.inventory, held() in
  test_playthrough_messy and test_saves_dead, and the soak's safe_inventory.
- tc.inventory leaves out an item that has no model (it ended the test with a read at 0x34).
- 0x5c8 (use_item) does not put away a pistol already in his hand; `test_saves_dead.put_away` = 0x5c4 with no item, as the key.

## Open: can a save list the wrong gun?
- The plugin's `template_of` (checkpoint.rs) also takes the first child and returns the first kind with a child of that name.
  In C1_4's file 11 kinds have PullWeapon and the Hardballer is neither the first nor the last, so a wrong name was
  expected in the run above and did not come. Not explained: the group may be gone when the save reads the gun (the test looked
  just before the call), or the kinds in memory are not in the file's order / do not have the group.
- **The one short game that settles it:** in the save's own frame log the first child template_of sees and, in list order, the kinds in
  memory that have PullWeapon; the same with a Beretta92. Needs a small test export. Owner's PC time goes to the playtest
  first: not run (coordinator, 12-25).
- **If a wrong gun ever shows up in a save:** the simple way round is to let the save wait until the draw is over - while the first
  child of the item in his hand is PullWeapon / HolsterWeapon, save a frame or two later (as the autosave already
  tries again while 47 falls). Not a refusal: the player notices nothing.
- Branch draw-save (unmerged, kept) has the other way: naming by the model (item_pure.rs, unit-tested, never run in a game) and
  the game test.
