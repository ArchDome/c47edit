# Where a character really stands (branch world-spot, 2026-12-25)

[character+0x44]+8 is his spot inside his PARENT group, not in the world. In C1_4 three men hang under a moved room: two are 9 m
off, RedDragonMemberBsmtSewer 70 m. Antigravity's audit (2026-12-25 08:15) found the places that took it for a world position.
All of these now use sedative::world_spot (vfunc 0x190):

| File | Used for | Game test |
|---|---|---|
| suspicion.rs rate() | distance and view angle to 47 = how fast the meter fills | test_suspicion_world_spot |
| suspicion.rs sus_seen() | the meter's needle | test_suspicion_world_spot |
| suspicion.rs sus_heard() | the needle after a noise | none |
| suspicion.rs near_body() | "47 stands beside a body" | none |
| spotting.rs | C5_1's patients near 47 (blending in) | none |
| playtest.rs scan() | the F12 list | test_playtest_world_spot |
| playtest.rs scan() | "died, N m from 47", state changes within 40 m | none (same number as the list) |

NOT proven in game yet. An earlier version of test_suspicion_world_spot ran once with and once without the fix: no guard noticed 47 in
either run, so it showed nothing. It now watches 10 s a man and says "SKIP: test could not judge" when nobody sees 47 or he walks off.

Game tests to run, from tools/ (C47_LOW_PRIO=1 C47_ALONE=0):
1. python tests/run_all.py suspicion_world_spot playtest_world_spot
2. python tests/run_all.py suspicion detection_warning blend_in playtest_debug
3. must FAIL on "distance", with C47_REMOTE=0: C47_SUS_ASI=<worktree>/build/tmp/c47menu_before.asi python tests/test_suspicion_world_spot.py
4. must FAIL, with C47_REMOTE=0: C47_PT_ASI=<same file> python tests/test_playtest_world_spot.py
(c47menu_before.asi = main's own c47menu at 8b68703e, compared byte for byte: only the time stamp differs.)

The shoulder check ("knife's edge" behind thin poles) was dropped with the thin poles; it is kept under the local tag sight-shoulders-full.
