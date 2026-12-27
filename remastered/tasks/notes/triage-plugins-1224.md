# Triage of three failed tests (12-24, branch triage-plugins-1224)

PAUSED 13:06 by the coordinator (usage limit). Scratch scripts and outputs: tools/scratch/triage1224/ (not in git).

## 1. Death jingle: real fault, fixed (abc63637)
- Cause: death_music.rs stopped the jingle when 47's object went away. Since Q50 that is 4 s after the death, when the
  mission-failed laptop comes up. tasks/notes/levels.md says it plays on over that laptop until the next mission's 47;
  nothing found in tasks/ says it should end at the page.
- Now: a living 47 stops it; a restart or a load (RS_STATE, CK_PHASE, SV_LOADING) stops it at once.
- "Starts only 3 s after the death": game time. Lockstep runs faster than real time there (3.25 s = 0.35-1.36 s real), and the
  wav fades in (0.02 at 0 s, over 0.2 at 0.25 s). No delay in the plugin.
- Proven: old plugin red (peaks over the page all 0.0), new plugin main part green in 3 runs (0.24-0.62); Restart mission stops it
  within 1 s (1 run).
- OPEN: test_death_music has not passed as a whole. Not proven: the page's own arrow -> next 47 stops it (the clicks missed;
  the click position and waiting are corrected in the test, not run yet); Load save stops it.
- OPEN: the game process ended once (death_green2.txt) at the third death: after Restart mission, F5, then the test's kill.
  Cause unknown, seen once. Not checked with the old plugin, so the fix is not cleared of it. Run this again first.
- Leaving the page for the main menu does not stop the jingle (it ends with the 30 s wav). Not decided by the owner.

## 2. test_walk_feet strafe_r: not a regression of the 12-24 merges
- Base plugins (main a6725e7b) and merged ones give the same numbers in the test's order: 95 % 0.54, 193 stance frames; the
  three later strafe_r passes in each game 0.36-0.37, 466-468. Main's own run of 12-23 11:22 failed the same way (0.74, 191).
- Cause: from the start spot the path right runs along the kerb. After "turning" his heading is about 1 degree off and he rides
  the kerb's edge for about a second instead of stepping off. 0.54 is under the 0.6 limit; the 0.74-0.76 runs had a 640x480
  client (mine 800x600), I did not reproduce those values.
- Test change (committed UNPROVEN, no run yet): strafe_r starts on the street. Limits unchanged. Check: ground y stays flat, full
  test green, and `feet_flat.py run run stockclip` = ok, ok, SLIDE (StrafeRightClip=0 must still be caught).

## 3. test_water_guns_banks C4_1: test spot, fixed (1e119230)
- The syringe rests on real ground: GrassEdge_10 (Background 1) slopes from y -2 to -46 there; it lies still at y -23, water -50.
  Guns land on the same slope and slide off after 2.5-5 s.
- The drop now starts at the grass's outer end (-2725, -25128). Syringe and three guns sink there; C4_1 part PASS; with the water's
  BlockSight 1 back, 3 of 4 checks fail as they should. C1_4 part not re-run.

## Next
1. C47_ALONE=0 test_death_music (a failure once more without it); if the game ends again, same route with the old plugin.
2. test_walk_feet in full, then feet_flat.py. 3. 705314cd is the coordinator's slot change (cherry-pick of 80235b2d).

## Afternoon, 15:45-17:00 (all runs C47_ALONE=0 unless said)
- test_death_music: still FAILS as a whole. Before the merge: 2 of 2 run_all attempts and a recorded run died at the third death. After
  the merge (rebuilt): 2 of 2 attempts died at the second death. No run without C47_ALONE=0 was made.
- Crash record (pre-merge build, third death): tools/scratch/triage1224/death3_crash_3628.json (not in git). Access violation, read of
  0x80ca8 at hitmandlc.dlc+0xe5254 on the call of the test's kill, unhandled. Cause not looked at (another helper).
- The page's arrow: the clicks missed because the screen is 853 x 480 in layout units, rendered 1280 x 720, with the laptop centred in it.
  The test now converts. One click then brought the new 47; the jingle was stopped 1 s after (merged build, 2 attempts, first one read).
- After that the test left the new mission's briefing laptop up and killed 47 there; that is where the merged runs died. It now powers the
  laptop first, and also looks at the jingle right before the click. Run once
  (rec2.txt, merged build): the arrow (_Pre, new 47, jingle stopped) and Restart mission are both ok; the third death (Restart, F5, kill) crashed
  at the same address: death3_crash_45584.json. Next: run it once without C47_ALONE=0, after the crash is fixed.
- Load save stops the jingle: proven on the merged build by a scratch script (loadsave1.py: F5, FIRST death, respawn given up, page,
  Load save): 0x101 -> 0x001 within 1 s, living 47 after 15 s. Not yet by the test itself, which does it at the third death.
- test_walk_feet (strafe_r on the street): PASS before the merge. feet_flat.py stockclip (the bad clip must still be caught): not run.
- test_water_guns_banks, C4_1 and C1_4: PASS before and after the merge.
- Not rerun after the merge: test_walk_feet (time).

## The third-death crash (hitmandlc+0xe5254): the test killed 47 under a briefing laptop (startup-death helper, 17:05-17:50)
- What happens in the engine: 47's death routine (HitmanDlc 0xfddb7d0) sends "ActorDeadRef" with 47's ref as the
  parameter. The number for a message name comes from the scene that is on top. 47 registered his item messages
  (MSG_PUSHBUTTON .. at [47+0x2f8], 0x4b..0x52 here) with the MISSION's table. With the briefing laptop on top the
  laptop's table answers: MSG_PUSHBUTTON = 0x10 there, and "ActorDeadRef" was 0x48 in a first mission (no clash, the
  game lives) but 0x4b after the page's restart = 47's MSG_PUSHBUTTON number. His item handler (0xfda51c0) then reads
  the ref as a parameter block: read of 0x80ca8 / 0xc10bc, the game ends.
- Why the test was there: after "Restart mission" it powered the laptop after a fixed 6 s. The restart takes longer
  (page -> _Pre -> level -> laptop), power_briefing saw the restart's own "Execute Pop Scene" lines and pressed
  nothing, the laptop stayed up (picture of the moment before the third kill: the briefing text, camera site not run),
  47 was alive under it, F5, kill.
- Proof (tools/scratch/triage1224/death_ids.py prints, before each kill, 47's ids, what the manager answers for
  MSG_PUSHBUTTON, whether the mission's camera site ran, the scene lines; kill_under_laptop.py = first mission):
  4 of 4 runs with the old test: third kill under the laptop, manager says 0x10, crash. First mission, laptop up, kill:
  the game lives with the plugin from before the branch, with this branch's and with none (ActorDeadRef 0x48).
  Test fixed (waits for the laptop's push, powers it, sees the pop): third kill with the laptop down, manager says
  0x4b, no crash, whole test PASS.
- So: not a plugin regression, same with any plugin build, and no player meets it this way: under the briefing laptop
  the mission stands still and nothing can kill 47. It is the same mechanism as death.rs's blanked ids around the held
  failed end ("StoreHitmanGlobalValues") and checkpoint.rs hero_ids_ok: plugin code that sends 47 a message, or ends
  him, while another scene is on top. Not checked: every such call in the plugin (the F9/F10 restart refuses while a
  menu or laptop is up; loads go through hero_ids_ok).
