# Nightly 2026-12-21 triage (helper, branch worktree-agent-acaee8b21b5d097b3)

Eight non-item failures from tools/test-results/nightly_20261221.txt, each run alone (hidden desktop, muted,
C47_LOW_PRIO=1, hitman gate, no other game during the run) on this worktree's build of main 547c733.

| test | class | cause | change | alone |
|---|---|---|---|---|
| test_menu_overlap | a (2560 part) + c (640 part) | 2560: "All mod keys" page has 28 rows since d80ed59 (Performance readout row, 12-20); 14 per column x 16 px runs past PG_FOOT, row 227 hits Back (99). 640: the posted-move menu cursor does not move on this PC right now (see below) | 4fed64f: page 4 rows shrink to fit (16 px while 13 fit) | 2560 part: page keys ok, all ok; 640: "screen did not open" (environment) |
| test_body_blame | d (since ab48528, 2026-12-19) | ab48528 made the cooldown forget only when the guard does NOT see 47. The test brings 47 back into view after the clock ran out: the first IsTarget call has bHitmanVisible = 1, so no RRCOOL (debug print at 26.0 s: expired + visible). Reverting just that gate in the test copy: PASS. 47 is not shot either way, so health does not tell them apart. Not patrol_checkin. | none: owner decision needed (see below) | FAIL 1/1, PASS with pre-ab48528 gate |
| test_suspicion | c | arrow screen-side check saw 1-2 px in the nightly (rerun under load); alone 3/3 PASS, 250 px at the expected spot | none (suggest RUN_ALONE: screenshot diff) | 3/3 PASS |
| test_filter_all | c | nightly mean diff 32.8 / luminance 50.9 = a turned camera (the RUN_ALONE note's load symptom) | none | 3/3 PASS (diff 0.07-0.34) |
| test_real_loader | c | nightly: quick key 2 + click took nothing; likely the item-key swap test_options_menus left in the TEST Hitman.cfg (coordinator, fixed main 1ec0ef5); this worktree's fresh build has no swap | none | 3/3 PASS (Hardballer) |
| test_weapon_sounds_live | c | nightly: quick key 1 left the M16A2 in hand, so no Beretta / rifle shot (same Hitman.cfg item-key swap) | none | 3/3 PASS |
| test_playthrough_messy C5_1 | blocked by menu-click issue + d (saves lane) | respawn / F9 in C5_1 loads 47 at y = -999883 (health 0) and the load pushes c1_1 scenes, 94 s; same signature as soak notes d4b082c (2026-12-15). the c1_1 push matches the coordinator's 'level-list click misses -> C1_1 starts'; the nightly (ended 04:06) may already have had it. Re-run once menu clicks work. Not a time budget: 591 s alone | none | FAIL 1/1 (7 checks, same as nightly) |
| test_foot_stance | d (WIP, off) | FootStance=1 parked since 02fdfa8 / 89a55e3 (12-09), known-fail list 12-19 | none | FAIL 1/1: 5 shaky stops (0.36-0.81 cm > 0.3), BAD stops none |

## Environment: menu mouse dead (2026-12-21 from ~04:20; coordinator: another helper owns it)
test_options_menus, test_options_pointer (both PASS in the nightly) fail now on main's own checkout and here, with
and without C47_LOW_PRIO: posted WM_MOUSEMOVE no longer moves the 640x480 menu cursor (menu_cursor() None after
+-50 px moves; keys still work, intros skip). The 2560 path (cursor written into memory) works. Not a code change.

## body_blame: owner decision
Since ab48528 a guard whose cooldown ran out still knows 47 when he next SEES him (the clock restarts); he only forgets
on a check while he does not see 47 (lost sight, hunt loop). Before, the first check after the cooldown forgot him.
Either keep ab48528 (then the test should bring 47 back unseen, e.g. near a guard facing away, and wait for RRCOOL) or
let a non-engaged guard (iStatus != 1) forget on sight too (the object-0 spam was only the engaged case).
