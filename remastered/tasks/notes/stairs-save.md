# F5 while walking up open stairs, F9: 47 on the floor below (found and cured 2026-12-26)

**Seen:** C3_1's stairwell, up from (1752, 350, 3930..3990), W down, F5, F9. Old c47menu (efcbc7a5, source f3e0681d): 5 of 5 loads
put him at y 64, 325-350 cm under the step he was on, health kept. Standing still at the same five spots: 5 of 5 right (0 cm).

**Why:** a save took 47's +0x8e8. While he walks that point runs ahead of his body (36-67 cm), at his body's own height, so on a flight
going up it lies under the next steps. The load (HitmanDlc 0xfde1b10) casts a ray 400 cm straight down from it and stands him on
the first floor that looks up. Faces that look down do not stop the ray.

**Cure** (checkpoint.rs, ck_capture -> body_instead): at the save the same ray is asked twice, through 47's own vfunc 0x91c as the
load does: under the point and under his body. Only if a floor is found under the point, and it is more than 100 cm lower than the one at his feet,
x / z of his body (vfunc 0x190) are saved. Else, no floor under the point included, and when the body is over 150 cm from the point
or has no floor itself, the save is as before. The file format is the same. A save made with the old plugin keeps its wrong place.
Count for tests: c47menu_ck_body_used.

**Where it can matter** (offline scan of the solid faces, floors 100 cm or more under the next steps): C3_1 stairwells 375 cm; C2_1, C2_2,
C5_1 to 384; C1_4 VIP back room to 300; C1_3 fire stairs 260; C0_1 / C5_2 to 250. Not C1_1, not C4_1. Only C3_1 was seen in a game.
C1_4, Lee Hong's stairs: no upward floor below, the old save was right there too and is left alone (a first version, a2ba7e9f, took his body's place there as well).

**Test:** tools/tests/test_saves_stairs_lead.py, --place hotel | house | backroom, --stand for the comparison.
Its first runs had three loads that did not finish in C1_4: guards had shot 47 dead before F9 (`god` ends with a load), and F9 on a
dead 47 is refused on purpose (Enter respawns). Not a save fault; the test now gives god again before every start.

**Results on the final rule (970603d6):** C3_1 5 of 5 walking, 5 of 5 crouched. C1_4 VIP back room: the 2 starts where he could walk took his body's
place and were right (0 and 20 cm lower); at 3 lower starts he did not get going, saved and loaded right, nothing tested. C1_1 dock edge
5 of 5, but it is a ramp: **a real ledge, and a roof edge with no floor within 400 cm, are not tested.** Lee Hong's stairs: not run again
with the final rule. test_saves, test_saves_c1_4: PASS.

# F5 on a ladder, F9: 47 in the wall (found and cured 2026-12-26)

**Seen:** the ladder behind Lei Ling's gate (C1_4), F5 with W down: the point in the file is 52 cm ahead of him, in the wall behind the
rungs. After F9 he was in the brickwork, and no direction key moved him: old c47menu 5 of 5 (all four keys tried); the stairs cure
changes nothing there, 5 of 5 (only backwards tried). Hanging still, the old save was harmless: he loads at the ladder's foot, 5 of 5.
**Cure** (saves.rs, on_ladder): no save while he holds a ladder guide ([hero+0x2efe], or bit 0x400 of +0x3034). F5 and the save screen say
"Not saved - climb off the ladder first" (message 40, refusal 5); an autosave tries again every second. Count: c47menu_sv_ladder.
Not covered: checkpoint.rs' own F5 (ck_save), which runs only with [Saves] off.
**Test:** tools/tests/test_saves_ladder.py: refused on the way up and down, saved right after the step off at both ends, F9 there, autosave.
Seen on this one ladder only.
