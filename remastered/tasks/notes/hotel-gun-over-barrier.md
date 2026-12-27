# C3_1: getting a gun past the metal detector over the little red divider

OWNER (2026-12-27): "In c3_1 can you drop weapons over the little red divider, bypassing security? If a guard sees you do this you should be shot"

## Known (level file + notes)
- Dividers = `C3_SecurityFence_02`: 8 at the front (C3-1_Facade), 2 in Corridor_202a, 2 in Corridor_207, each beside a `Security scanner`.
  Scanners without such a fence: Backroom (2nd floor west) and Corridor_303.
- The scanner makes hotel guards attack a 47 who carries guns through it. It looks at 47, so a gun lying past it should not count (script name
  `ZGROUP_MetalDetector`; to be read, not proven).
- The normal drop puts the item at 47's feet (bm-throw.md). Throwing (`throw_any`, up to 15 m) is off and its file is locked until the owner's A/B pick.
- NOT known: whether a gun dropped while pressed against the fence can be picked up from the other side, or lands beyond it.

## Rule (owner, 2026-12-27, later; replaces "you should be shot")
"maybe this all works with the suspicion system we set up anyways. If you drop a gun on the other side then guards should just take it like normal, no need for them to jump to shooting. But lets just make sure this dropping is possible"
- No special rule for the divider. A guard who finds or sees the gun takes it away like any dropped gun; the ladder in SUSPICION.md does the rest
  (a gun in 47's HAND in front of a guard is still stage 4, there as anywhere).
- The job: a gun can really be got over the divider, and picked up on the other side.
- If the plain drop does not reach: smallest honest way first, such as a drop that lands beyond a low divider 47 stands against and faces.
