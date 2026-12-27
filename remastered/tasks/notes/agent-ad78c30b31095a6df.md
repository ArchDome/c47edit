# agent-ad78c30b31095a6df: test_detection_warning d200 (audit batch 3 finding)

## 2026-12-21
**Cause.** d200 puts 47 2 m in front of C4_1's ColumbianSoldier_01 at (-6279, -48, 25363). His partner
ColumbianSoldier_02 (facing him, 3.3 m from 47 along the same line) sees 47 too: two watchers, each filling his own
suspicion. The meter shows the top one (Soldier_01, 3.31/s = the 2 m curve, full in 0.33 s), but c47menu_sus[7] [8] [9]
and c47menu_spot [9] [10] [11] were written inside rate() for every watcher, so they held the LAST guard checked -
Soldier_02 every frame (332 cm, 1.77/s). The test read the curve at 332 cm (0.56 s) and failed, 4 of 4.

**Why it changed since 12-20 (bisected).** A worktree at 547c733 (the 04:06 nightly PASS) with the same plugin:
only Soldier_01 sees 47 (watchers in the table: 1, last distance 201). The same old tree (old headless.py) with
today's TEST C4_1.zip swapped in: both see 47 (2 watchers, last distance 332). The two C4_1.zip differ only in
Scripts/AllLevels/std/Guard.sdl = tools/rr_body_blame.py, changed by 049ef37 (body_blame cooldown: a guard not engaged
forgets 47 even while he sees him). Not the animation commits 013463c / d6ee2ee, not the headless System.dll gate.
Soldier_02 seeing 47 straight past his partner is plausible play, so nothing to fix there.

**Gameplay: not affected.** Each watcher's fill (WATCH[i].s) uses his own rate and his own sample gap; the meter and
needle (meter.rs sus_top) take the highest fill and that watcher's position; the per-watcher arrows use each one's own
position and fill. Only the test exports were "last checked".

**Fix.** suspicion.rs: rate() stores distance, angle, rate and the spotting rate / reason / curve seconds in that
watcher's Watch; export_top() (after every sus_seen and each sus_decay) writes the exports from the watcher driving the
meter (highest fill, a full one = 1; ties to the higher rate). test_detection_warning prints who filled the meter
(c47menu_sus[5]); limits unchanged.
