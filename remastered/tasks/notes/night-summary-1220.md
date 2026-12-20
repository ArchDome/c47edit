# Night of 2026-12-19 -> 20: what changed (for the owner)

No playtest was built (as asked). Everything below is on main; the "FOR PLAYTEST 041" list in tasks/PLAYTEST NEXT.txt
now runs to item 179, so 041 will be a big one.

## Things you'll notice in game
- **Native keys**: the mod's keys are rows in the game's own Mouse & Keyboard list; arrows / D-pad move through it.
- **Binoculars**: the "m" after the distance is a bit larger and thicker, with a soft dark outline (your QC note).
- **Thrown items / knife**: only the nearest idle guard walks over to a noise; the others turn their heads for ~4 s.
  A knife victim's scream no longer calls every guard. A thrown knife kills an idle guard properly (ragdoll, kill counts).
- **Casings** stay 4x longer.
- **C3_1 casino barman**: a cut greeting and 47's reply are back.
- **Debug stats column** above the HUD bars (debug mode only).
- **Garrote**: look round during a strangle and 47 now turns to face the camera afterwards (was ~20 deg off).
- **C1_4 sea**: walking into the sea below the HQ now drowns 47 (he used to stand on the water line).
- **Saves**: the death laptop's "restart?" OK click can no longer get lost; busy levels (C1_2, C1_4) restore every lying
  item (a scan stopped at 96); a C5_1 load no longer restarts the mission bare.

## Behind the scenes
- Tests run on a hidden desktop at low priority with no crash dialogs, so they never pop up while you play.
- Known-failing tests: 22 -> 8, each with a written cause (tasks/notes/known-fail-triage-1219.md). Two of those
  turned out to be test bugs, not game bugs (lean wall gate, pad key test).
- The playtest companion no longer reports a menu Quit as a crash.
- FIXES audit: 29 open items look already done, with commit evidence (tasks/notes/fixes-audit-1219.md); please confirm.
- Local AI (Qwen): profiled on real tasks (J:\AI\tools\lane\QWEN_EVAL.md). Good first-pass diagnoser on code-only
  bugs, not trustworthy as a coder or reviewer; it can't run the game, so runtime bugs are beyond it.

## Waiting on you
1. Theatre walls (C5_1): use the sharper re-upscaled walls, or keep them as they are? (crop sent earlier)
2. Bandana red = the engine's wound decals: no blood on the bandana only, or fewer wound decals overall?
3. Only one guard answers a death scream now: too forgiving?
4. After a load, a guard who had his gun drawn no longer holds it: should the restore put it back in his hand?
5. QC page verdicts for showcase 041, and the native keys questions (keep the "All mod keys" page?).
