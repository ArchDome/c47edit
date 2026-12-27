# lei-gate: C1_4's way in on the right side (switch `lei_gate`, on)

Owner 2026-12-25. Plan, map, timing: `lei-gate/PLAN.md`, `lei-gate/plan.png`. Code: `tools/rr_lei_gate.py` (its docstring says what each
step does), `tools/c47pf_edit.py` (the path grid's format, first time we can write it), `tools/re/walkgrid.py` (where 47 can walk, from the
level's solid faces). NOTHING HAS RUN IN A GAME YET (2026-12-25): the lead's test run held all games.

## Found on the way
- `C1-4_RoofTop/BackdropBox/BackdropBox` is the only backdrop with Background 1: a solid unseen sheet at x 3200 between the stairs' top and
  the roof ladder. Without the cutscene the roof could not be reached over the stairs.
- Camera in no ZBOUND box = nothing drawn. `tools/scratch/lei_gate/holes.py` lists such spots along the path grid (rooms without a ZBOUND are
  taken as the box round their own things: a guess). `bx.py` checks that new boxes lie over no other room.
- Lei's `CheckInsideEnter` comes from the box behind the gate too, not only from the roof.
- Guard.sdl ignores door sounds (case 5 is empty); the patrol guard of the yard has no pauses in stock.
- NPCs pass the invisible exit walls (Smith does in the west, Coli_Box_01, same properties as Coli_Box_02).

## Game steps, in this order
1. `python tools/worktree_setup.py`, full build; `python tools/re/compile_check.py C1_HongKong/C1_4.zip` (the edited scripts compile).
2. `run_all.py test_lei_gate` parts one by one: `way`, `lei`, `sneak`, `grid`; then `--stock` (must FAIL).
   - `way`: does the ladder take 47 by walking into it, down as well as up? (An older note: headless 47 did not start on C2_2's ladder.)
     Does he fit between the stairs' rails? Climbing time -> `route.py`.
   - `sneak`: real sneak speed and whether the stops are 8 s.
   - `grid`: about 400 places, 1200 short walks, 3200 pictures; may need its own longer time limit.
3. Look at pictures (`--shots`): the street's end, the swapped road pieces' light, the ladder's foot, the gate open.
4. `test_skip_lei_cutscenes`, `test_kitchen_doors`, `test_smith_escape`, `test_skip_smith_cutscene`, `test_saves_c1_4`, `test_saves_doors`.
5. Gate and saves: open the gate, F5, F9. The save keeps every door by its path, so it should come back; no test covers this gate yet.
6. The unskipped ladder sequence once, with the gate shut and once open; the goodbye sequence turns the right wing itself.
7. `python tools/re/clip_lei_gate.py` last (runs the test first, films only if it passes).
