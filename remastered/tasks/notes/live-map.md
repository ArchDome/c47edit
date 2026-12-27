# Live map on the laptop (owner, 2026-12-26 ~23:50, while playing 045)
The owner's words: "The map should also include a key. We should see about making the laptop available in missions but it doesn't
pause the game. The [map] also shows all current NPC positions, labeling them as civilian, guard and target. Color coded too.
Dead bodies change too."

Wanted:
1. The laptop opens in a mission and the world goes on: guards walk, 47 can be found while he reads.
2. The map shows everyone where they are now: civilian, guard, target, each its own colour; a dead body looks different.
3. A key (legend) on the map that explains the colours. Colour never alone: a shape too (circle, triangle, star, cross).

To find out: the stock laptop is a scene of its own pushed over the mission (its clock starts again), so the mission stands still.
Two ways: (a) let the mission run under the laptop scene; (b) the simpler way round: our overlay draws the laptop's frame, the
level's map picture and the marks over the running game, no scene pushed. Try (b) first if (a) is not plainly possible.
47 stands still with the laptop open; being hit or found closes it. Works with controller, 4:3 and 16:9, on every floor.
DECIDED by the owner (12-26): on Professional the map shows NOBODY. Easy and Normal show everyone.
Known: map_full.rs on death-045 (floors, pan limits, the shown floor), laptop.rs map_*, lappage.rs (map key), rating.rs / alert.rs
for who is guard, civilian, target.

# Shop (same message)
- [FILL] needs a click sound, like the other buttons on the page.
- Scroll down, then up: a second [FILL] stays on the screen. Cause by reading: ammo_fill.rs af_label picks the parent window by
  the place it has right now; after scrolling another window fits, the "made already" test fails (parent differs) and a new label
  is made, the old one is never taken away.
