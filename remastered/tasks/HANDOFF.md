# Coordinator handoff 2026-12-02 13:55 (usage 92%, window resets 15:40 local)

Goal: playtest 007 ready by 21:00 tonight (ship must start by ~18:00).

Done: ship-speed merged to main (0dec8f1). rating fix 129b7cc on main. ship_007d was killed (no result).

Resume, in order (after the usage window resets):
1. Fix tests/test_controller_menus.py (fails 3/3 on main: "Options: B -> back to the main menu False"). Bisect plugins/c47menu/src changes since 12-02 06:00 (input.rs options.rs pad_game.rs keys.rs window.rs). Also make test_leehong_voice pass in worktrees.
2. Check J:\GameDev\C47-wt\ship-speed\tools\test-results\bench.log (slot benchmark); keep C47_SLOTS=4 unless 6/8 flake rate matches.
3. Merge branches (each: merge, build_plugins, compile check): re-weapons (lean b42dd6d, ladder, firemode, drop_spot, sd sounds), controller (cf9b515+48be5a2+5dcf9b5; lean cherry-picked from re-weapons), nonlethal (1eb429c), rating (1d3c71f), graphics (98fe11c...), ui-3, re-cutcontent (c301446), re-objectives notes. Skip any whose tests fail; features are default-off.
4. python tools/ship.py "Playtest 007 ..." (first run seeds pass records, ~40 min), then tools/installer/test_install_cli.py, then make_playtest.py new.
5. PLAYTEST NEXT.txt is updated for the 007 features; add controller (mapping in tasks/notes/re-controller.md), lean, syringe, training tips, graphics options.
6. Owner inbox items still open: see IDEAS INBOX.txt (sort into FIXES.md); owner review of controller map pending.

7. Bisect controller_menus with the method in the ship-speed message: git worktree add --detach <commit>, cargo build --release in plugins/c47menu, swap c47menu.asi, run the test alone. Candidates: 31b9273, 661bc0b, 0f9a0d8, 0ed7ba0, 10c30ec, 21f64a3 (likeliest), 129b7cc. Wait for the slot benchmark (bench.log) to end first. A fresh Sonnet session owning the slots is suggested.

8. Lean (owner, 12-02): Hitman 2 has an implementation that stops shooting through walls from a lean. After the usage refill, investigate how H2 does it (decompile/ReVa read of H2 lean + weapon fire path; Claude sessions only) and port the idea to the lean feature (re-weapons, stage 2: gun not through walls; see tasks/notes/re-lean.md).

9. Slot benchmark done: use C47_SLOTS=6 for ships (parallel batch 24% faster, 0/38 flaky; 8 slots 1/38 flaky); keep C47_GATES off (gated timing tests were slower: 758 s vs 315 s). The machine is free for the controller_menus bisect.
