# end-screen-rows: MISSION COMPLETE with every extra on (2026-12-25, autopilot shift)

State: cargo check, unit tests (test_plugin_units: end_rows) and test_signatures pass. **Not run in a game.**

**Fault** (found by Antigravity on pt-1226, confirmed by reading): each feature drew at a fixed place chosen with the others off.
With profiles + notoriety + armory + midair_trophy on: SA count and notoriety (0.768 / 0.77 of the height), profile, unlocked
weapons and time trophy (0.81 / 0.835 / 0.85), midair trophy on "Press Enter" (0.89). On 4:3 "NEW RECORD" ran out of the panel.

**Now:** plugins/c47menu/src/end_rows.rs holds all places. rt_panel counts the lines under the statistics first (pf_lines + ar_lines).
Up to 4: title and statistics stay where they were. 5 or 6: the whole panel moves up and closer. Notoriety is the right
column's free tenth row. The lines underneath are centred, one size. Principle: one screen, one owner of the places.

pf_lines and pf_panel must keep the same conditions: a new line needs both (and MOST in end_rows.rs).

Pictures: end-screen-rows/before-after-4x3.png, -16x9.png: **drawn from the numbers in the code, not in the game**.

## Left (game)
test_end_screen_rows (new: all four on, six lines, 4:3 and 16:9), test_rating_screen, test_profiles, test_notoriety, test_armory.
