# q54c-test-fix (2026-12-23): three tests red on main after the Q54 keybinds merge

## test_key_presets: FAIL with every listed check ok
Only failing check: "golden: the button band" = NO GOLDEN. Goldens live in tools/test-results/goldens/<COMPUTERNAME>/
(git-ignored; each checkout blesses its own), and main's checkout never had `key_presets/buttons`.
Not a code problem. The keybinds worktree's golden, compared against main's build picture: 0 of 78 tiles changed, 0.0 %.
Fix for main (operational, nothing to commit): copy
`J:\GameDev\C47-wt\keybinds\tools\test-results\goldens\PC47\key_presets\` into
`J:\GameDev\C47\tools\test-results\goldens\PC47\`, or run `python tools/tests/test_key_presets.py --bless` there once
and look at tools/test-results/key_presets_buttons.png.

## test_native_keys: "pad D-pad walks + A captures"
Passes on main's code run alone (pad: row 0x0, D-pad down x3 -> 0x3, A armed 1; all 17 checks ok). Main's red run took
1866 s under load: a timing flake, not Q54. Nothing since the merge touches the key-list pad code.

## test_bino_distance: "reading 0 cm, 0 readouts"
Test set-up, not a player break. The test (and test_scope_zoom / test_scope_wheel_burst, which share its key) raised the
binoculars by posting scan code 6 = the stock Binoculars action. Q54 set that action to 511 in mod/setup/Hitman.cfg and
hid it from the keys page (the mod's quick key 9 = binoculars replaces it), so nothing raised them.
Player path probe (C1_2, giveall, BinoDistance=1, main's build): 9 -> nothing in hand yet; click -> Binoculars in hand;
click -> view up, reading 3237 cm, 50 readouts. So players still get the readout.
Fix: test_scope_zoom.raise_binoculars(g) = 9, click to take (skipped if already in hand), click to use. Used by
test_bino_distance, test_scope_zoom (binoculars part) and test_scope_wheel_burst (binoculars part). The bino test's
"lower them" loop no longer tries the dead scan-6 key (informational only, as before).
Note: the scope_zoom / wheel_burst files in main's test-results/failed/ are from 12-14 (old); those two run on the
laptop and had not run since Q54, so they would have gone red the same way on the next full run.

Open: there is no one-key raise for binoculars any more (9 then two clicks). That is Q54's design (owner: remove the
old binoculars bind), but worth a line to the owner if they expect 9 to raise them at once.

## Results (main 533f10d9 build + this branch)
- `run_all.py key_presets native_keys bino_distance scope_zoom scope_wheel_burst`: 6 of 6 passed in 2569 s
  (native_keys FLAKY: first try TIMEOUT 900 s with 0 s queued, passed when re-run alone; scope_zoom / wheel_burst on the laptop).
- test_scope_zoom direct on the PC: PASS (binoculars zoom 0.521 -> 0.208 on a notch, walked 155 cm; sniper level 0/1/0).
- test_native_keys direct alone: PASS (pad: 3 D-pad presses -> 5 moves this time, inside the test's 3..7 repeat allowance).
- mutate.py bino_distance --no-baseline: red (verdict) under BinoDistance=0.
- lint_tests bino_distance scope_zoom scope_wheel_burst: 3 ok, 0 unexplained.
- Picture: tools/test-results/bino_distance.png shows the haze view with DIST 032.3m.
Open: native_keys' first try hung to the 900 s timeout in both main's 01:24 run and this run (re-run alone passes).
Not chased: no output is kept for the hung try. Worth a look if it keeps happening.

## Review fixes (coordinator notes on f79aad80)
- --stock in scope_zoom / wheel_burst: the game's Binoculars action bound to its shipped key 5 for that game
  (headless.cfg_keys) and pressed; both modes now check the view is up from the picture (corner median 40 -> 8 on C1_2;
  up = < 20 and a drop > 15). Stock now FAILs for the stated reason: view up True, W walked 0 cm, no zoom readout (nan).
- bino_distance: lowering tries a click (use again) instead of Esc (pause menu). A click does NOT lower them
  (readouts 228 -> 258): informational, LOG_OK covers it.
Runs after the change: scope_zoom PASS, scope_zoom --stock FAIL (view up True, walked 0 cm, nan), wheel_burst PASS,
wheel_burst --stock FAIL (view up True, nan), bino_distance PASS, mutate bino_distance red (verdict).
