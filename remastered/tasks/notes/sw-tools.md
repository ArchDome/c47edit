# sw-tools (swarm 12-22: Q29, Q41, Q22, Q39, Q23) - newest first

## Q23 build_mod adds C47's own clips (095353f0)
- Decision: build_mod adds them (OWN_CLIPS, `own_clips()` after the mission loop): `anm_crouch_port.py --own-only` on every
  mission level with animations (13 incl. C0_1), as the installer's crouch step does. Cached in build/own_clips_cache by
  the level's member contents + the port's sources: cold 43 s of a 5 min build (4 ports at once).
- The installer runs build_mod's main() itself, then crouch_step: it sets `B.OWN_CLIPS = False` (one line in
  c47rr_install.py) so players don't port twice.
- anm_crouch_port.port(): own clips / side steps already in the level are KEPT (was SystemExit "already ported?"), so
  the installer's crouch step and the tests that port the TEST levels with Contracts (test_crouch, test_walk_feet,
  sneak_head_probe, ...) still work. Porting an own-clipped level again with no Contracts gives byte-identical members.
  Contracts clips are now appended AFTER the own clips (before: before them); lookups are by name.
- test_install_cli: own_clips_level special case (d21a6d7) removed: installed must equal release exactly.
- Effect on tests: the TEST install's mission levels now have RR_Mir_*, RR_Walk_Right_Shift, RR_SideStep_*: c47turn's
  StrafeRightClip=3 and dual_reload's mirrored reload now play in every headless game (before: stock Walk_Right /
  the right-hand reload unless the test ported its level). Re-run here on the new TEST install: strafe_pose,
  dual_reload, side_step, walk_directions PASS. Other movement tests (walk_feet, crouch_*, sprint_omni) not re-run.
- Proof: second build 13/13 cached in 0 s; package_nexus + installer/test_install_cli PASS (installed = release, 54 files).

## Q39 run_all order + re-run reserve (8f17d030)
- Found: jobs go to a ThreadPoolExecutor(len(jobs)) and every thread polls for a slot every 0.5 s, so the sorted list was
  only a hint. Now Dispatch.queue() registers all jobs up front and a job takes a slot only when no job ahead waits for
  that kind of slot (laptop-able jobs may pass a PC-only one for a laptop slot).
- Order: must, then (no pass | FAIL/FLAKY in history.jsonl within 3 days) most failures first, then oldest pass hour,
  shortest first. Over main's data the test_t..w tail moves from median 388/406 to 146.
- Budget: starts until budget-180 s, solo re-runs until budget+300 s, laptop failures first, shortest first.
- history.jsonl rows had lost "secs" (it sat inside a comment): fixed.
- Unproven: a real budgeted quick ship (coordinator).

## Q41 headless start-up patches (4c1f2081)
- own_profile's "Hitman.sav" -> rrXXXX.sav is written at HitmanDlc's LOAD_DLL debug event (module mapped, process stopped,
  none of its code run): games with patches get the debugger's on_load (like unique_class). Module known by PE
  TimeDateStamp + SizeOfImage. Poll fallback for NO_CRASHLOG tests / C47_PATCH_POLL=1.
- In 3 probe runs + the test the old poll also landed in time - "can miss" was never seen, the new path makes it certain.
- patch_memory leaves 0x40 (no restore). _patches_done raises at lockstep frame 1 and both non-lockstep returns.
- mutate_plugins: any .../mod/assets/plugins or .../build/ folder counts as shared.
- Proof: tests/test_own_profile.py (patch_log 'load', page 0x40, private profile written when C1_2 starts from the list,
  shared Hitman.sav bytes + mtime unchanged); --stock FAIL.

## Q22 resolution tests vs a sleeping monitor (40f882c8)
- gfx_common.no_wide_display(sizes): graphics_menu and graphics_resolution print "SKIP: no wide display attached
  (displays now: ...)" and exit 0 (run_all NORUN) when the primary offers no widescreen size / the sizes they pick.
- test_first_resolution (fixed sizes) and test_dpi_aware (process awareness) don't depend on the monitors: unchanged.
- tests/test_wide_display_skip.py fakes the 12-22 05:00 state (DISPLAY2 1080x1920 only).

## Q29 playtest music + --check (a955adf0)
- Finding: 040's Hitman.cfg MusicVol=0 was written 12-19 11:11:59 when 040 was quit (owner session 11:01-11:11; the owner
  muted music in 022). The 12-22 00:32 launch of 040 was the owner (foreground clicks, Alt+F4 at 00:34:06 in
  Feedback/focus_log.txt) and did NOT write Hitman.cfg (mtime 12-19). So the QUEUE's "stray run at 00:34" is not the cause.
- make_playtest: carried MusicVol=0 -> 90 (other values stay: the player's choice); --check copies the playtest to
  build/playtest_check and runs smoke there; mod/setup/Hitman.cfg MusicVol 80 -> 90.
- headless: Game() / cfg_keys() refuse a GAME under any playtests/ folder (C47_PLAYTEST_GAME_OK=1 overrides).
