# agent-a54c325dbab7ca3df: body_blame cooldown + test_body_blame (2026-12-21)

## Done
- e2d6b60: test_body_blame followed ab48528 (probe "RREXP seen|unseen" in the test copy's IsTarget). Still flaky
  (~2/3): a guard who makes no check while 47 is out of sight kept him for good and shot him later.
- Coordinator decision (option 2), this commit: rr_body_blame ISTARGET_NEW keeps "no forgetting while he sees 47" only
  for ENGAGED guards (iStatus 1, AttackTarget; they then only lose the outfit name, iRefTarget stays = no object-0
  polls). Guards not engaged forget when the clock has run out, seen or not (as before ab48528).
  - test_body_blame: probe "RREXP seen|unseen e<iStatus> @guard"; an engaged + seen check must never forget (>= 1 such
    check); 47 out of sight ("invisible 1") up to 60 s until every guard with a check forgot him; old limits kept.
    run_all 3/3 PASS alone, 4/4 more direct; mutate.py: baseline PASS, TEST_COOLDOWN=1000 and OLD_GATE red (verdict).
  - tools/re/c41_object0_probe.py (new): C4_1 jungle chase, cooldown 1 s, counts "unable to locate object 0".
    This build: 0 in 4 directions (10 RRCOOL). --pre-ab48528 (engaged branch taken out): 1 (9 RRCOOL).
  - compile_check C1_2 + C4_1 OK. ("compile_check all" hung once here with 2 jobs; killed, not re-run.)

## Findings
- In the AttackTarget lost-sight handler (ObjectNotVisible -> IsTarget(47)), bHitmanVisible AND
  TrackLinkObj.IsObjectVisible(47) still read 1. Most "seen" checks by engaged guards are this lost-sight check.
- Tried and dropped: counting the lost-sight check as unseen (scene int marker). Engaged guards then forgot the outfit
  there, IsTarget returned false, the handler did not switch to HuntTarget, and they stayed in AttackTarget with
  iRefTarget 47 and shot 47 when he came back (2 of 4 runs). Losing only the outfit does not end a running attack.
- "invisible 1": guards do get ObjectNotVisible (LOST TARGET), so their flag goes 0 after the handler.
