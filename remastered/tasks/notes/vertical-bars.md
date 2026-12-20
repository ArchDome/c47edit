# Vertical slow-mo + suspicion bars

Status: already implemented in commit 3fec47b (playtest 030): meter.rs `hud_bar_slot`, slowmo.rs `sm_draw`, test
tools/tests/test_hud_bars.py. The FIXES line was never ticked. No code change was needed here; this re-verified it.

Before (playtest 029): horizontal slow-mo bar bottom left, suspicion bar ran over it.
After: two slim vertical bars right of the SA circle, filling bottom to top, side by side, bottoms level.
- slot 0 suspicion, slot 1 slow-mo, slot 2 spotting hint (spotting.rs). w = 0.03 ch, gap 0.022 ch, x0 = 0.125 ch + slot*(w+gap),
  bottom = ch - 0.05 ch, height 0.26 ch (suspicion scaled by meter_size, height only). Stock HUD green fill/frame colours.
- 640x480: suspicion (60,331)-(74,456), slow-mo (85,331)-(99,456), SA circle (24,436)-(44,456).
- 1280x720 (C47_WIDE=1): suspicion (90,497)-(112,684), slow-mo (127,497)-(149,684).
- Ini switches unchanged ([SlowMo] Meter, [Menu] SuspicionMeter).

Test: `python tools/tests/test_hud_bars.py` (640x480) and `C47_WIDE=1 python tools/tests/test_hud_bars.py` (1280x720):
both PASS (both bars drawn, vertical, same bottom, bottom-left quarter, no rect intersection incl. warning triangle,
SLOW-MO label, SA circle). Screenshots (git-ignored): tools/test-results/hud_bars_640x480.png, hud_bars_wide.png.

Known leftover: with [Menu] LiveStats=1 the optional left-hand stats list (16 rows) can run down far enough that its
last rows ("Hits taken", "Time") share space with the SLOW-MO label at 640x480. That is the stats box, not the bars.
