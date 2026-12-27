# q13-keys-page (c47-work-shift, 2026-12-22 10:50)

Q13: test_keys_page "rebind on the page" FAIL since the nightly of 12-22.

## Cause (a test bug, found by the menus-fix helper, c72ba19 notes)
- With Lean + coin on, the All mod keys page has 31 rows, 16 per column. Since the Performance readout row
  (d80ed59) each row is (308 - 90) / 16 = 13.6 menu px high, but the test clicked at a fixed 16 px pitch:
  90 + 16 * 3 + 8 = 146 = row 4 (Switch shoulder), not row 3 (Camera distance).
- Evidence (menus-fix run): the plugin ini after the run had ShoulderSwapKey=74 (J) and CameraDistanceKey still 71 (G);
  the test's print "capture armed 15, Camera distance now 'G'".

## Fix
- tools/tests/test_keys_page.py clicks the row where the plugin drew it: c47menu_op_rows (page row i = id 200 + i,
  menu 640x480 units), as test_native_keys_clear does. No pass condition changed. No plugin change.

- A missing rect (page not drawn) clicks nothing, so the capture stays unarmed and "rebind on the page" FAILs as a
  verdict, not a crash (the first version raised; mutate.py called that "red (crash) - harden the test").

## Proof (PC, 12-22 11:00-11:10, after the failed 10:35 ship released ship.lock; no other game running)
All from tools/ with C47_LOW_PRIO=1 PYTHONPATH="J:/GameDev/mind palace/tools;J:/GameDev/C47/tools/re".
- Before (b2f497b's test put back for the run): `python tests/run_all.py keys_page` -> FAIL 20.4 s, only
  "rebind on the page FAIL" (page opens / every key / page drawn / alive ok).
- After: `python tests/run_all.py keys_page` -> "1 of 1 passed" twice (10.8 s, 9.6 s).
- Direct run: "Camera distance = page row 3 of 31, drawn at (36.0, 130.9)-(312.0, 144.5); click (174.0, 137.7)";
  "rebind: capture armed 14, Camera distance now 'J', ini ['CameraDistanceKey=74']". The old click y = 146 is below
  that row's bottom (144.5): confirms the cause.
- `python tests/mutate.py keys_page` -> baseline PASS 9 s; ini c47menu [Menu] OptionsRows=0 red (verdict) 18 s
  (page opens FAIL, rebind on the page FAIL); "proven - passes normally, red under every sabotage".

## Open
- Nothing for Q13. The worktree build left mod/assets/dsoal/c47load.dll modified (not committed; same as main's
  working copy).
