# f9-early-scene

test_saves_f9_early checked the briefing laptop with c47menu_laptop_up (a laptop frame drawn in the last 400 ms of wall time), which flickers in lockstep on a busy PC: FAIL / FLAKY since 12-21 with msg 17 and sv_f5 2 right.
Now: the engine log's Push/Pop Scene lines make a stack; the laptop counts when C1_2_Laptop is on top at the F9. Msg 17 + 'no load started' kept.

Proof 12-23 (main 20ff850e plugin): 3/3 PASS (laptop scene on top 1 every time). mutate: feature_off saves red; const MSG_NOT_YET=99 red at laptop + pause menu (needed one constant per line: mutate's const only matches a plain top-level assignment).
