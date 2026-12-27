# sw-audio (Q36 pain grunt, Q37 C1_2 SWAT chatter) - 2026-12-22

## Q36 - 47's pain grunt
- Engine: 47's hit handler = hero vtable (0x0fec9eb4) slot 0x7f8 = 0x0fddf6f0 (thiscall, ret 4; block = [hit info*, 0,
  shooter ref, weapon ref]); non-fatal hit -> slot 0x908 = 0x0fdf1800 PlaySound("*Pain*"). PlaySound returns 0 (no
  sound) when hero +0x301c (47's SoundSet ref) is 0, the sound system is missing, or no set member matches; otherwise the
  started sound's ref (geometry vfunc 0x3b8).
- Cause: hero_voice (apply_hero) copied the "Hitman" set into C1_1 C1_4 C2_1 C4_3 C5_1 but never pointed 47 at it:
  47's object "Ground" (class ZT1OBJ, member SndSetRef SoundSet) keeps the stock 0 there. Live: C1_4's PlaySound("*Pain*")
  returned 0 on a hit. The owner's 041 install has SoundSet 0 in exactly those five levels (C2_2 / C4_1: linked, stock).
- Fix: apply_hero sets SoundSet of a ZT1OBJ whose SoundSet is 0 to the set (new copy, or the existing set on a rebuilt
  level). test_hero_voice now also requires 47's SoundSet == the Hitman set id (041's C1_4 / C5_1 fail it).
- Test: tools/tests/test_pain_voice.py (live, sound=True): hooks hero slot 0x908 with a logging stub, calls the hit
  handler with the nearest NPC + a gun group, requires a "*Pain*" call with a non-zero sound ref, per mission level;
  plus a real C1_2 fight (guards shoot 47). --stock = the clean C1_4.
- Results (unmuted, hidden desktop, worktree test install rebuilt from fresh by worktree_setup/build_mod):
  before the fix C1_4: '*Pain*=0x0' (FAIL). After: all 13 mission levels ok (C0_1 .. C5_2, each '*Pain*' a non-zero
  sound ref); real C1_2 fight (guard provoked as in test_disarm): 2 health drops from guards' bullets, 4 '*Pain*'
  calls, all non-zero. mutate.py pain_voice --no-baseline: const STOCK=True red (clean C1_4 -> 0x0).
  mutate.py hero_voice: proven (baseline PASS, stock red). 041's C1_4 / C5_1 fail the new SoundSet check.
- Test caveats: the per-level hit is a direct call of 47's hit-handler slot (the engine's own handler, not the
  ProjectileHit message path); only C1_2 has a real bullet. The noise-record column stayed 0 everywhere (no listener
  records for 47's pain), so it is printed only. A non-zero sound ref proves the engine started the sound, not that it
  is loud enough to hear (see volume below).
- Proposal (not done): if the owner still can't hear it in C2_2 / C4_1 (linked in stock, so the grunt plays there),
  raise HitmanPain3/5/6 volume (first SNDC param 44/44/41) to the guards' pain level (~60) in apply_hero.
- Not solved by this: volume. HitmanPain3/5/6 have volume 44/44/41 (first SNDC param) vs guard pain 50-65 and gunshots
  90-100. In C2_2 / C4_1 (where 041's 33 hits were) the set is linked, so the grunt plays but may be buried under fire.

## Q37 - C1_2 SWAT radio chatter: FIXED (static test proven)
- Cause (stock data): C1_2's four gang ZActionArbiters (ActionControllerRed / Blue / BlueExitBoys / Driver) have
  BCSound = "RadioTalk", whose wave is Sound\C5_Sanitarium\Waves\CutScenes\Swat_Com2.wav. The arbiter plays BCSound
  when its group reports a new target (HitmanDlc 0xfd91620: ReportNewTarget to members, then geometry vfunc 0x3b8 with
  BCSound at +0x88) = at every fight start. Every other mission's arbiters have BCSound 0 (C4_2: a Colombian "Caramba").
- Fix: rr_extra_sounds.no_swat_radio(lv, tag) sets BCSound 0 on arbiters whose sound is a swat/walkie wave (not in C5);
  build_mod patch_level calls it (feature no_swat_radio, default on via on(); no features.ini line added - shared file).
  The installer builds levels through build_mod.patch_level, so installs get it too.
- Test: tools/tests/test_no_swat_c1_2.py (static). Lists every sound C1_2 can play (arbiters, all sound sets, SNDREF
  props, script literals) and every speech line (AllLevels_*, C1_2_*, prefixes named by C1_2 scripts / c47*.asi).
  Fixed C1_2: 0 SWAT lines; clean C1_2 (control) and the owner's 041 install: 4 (the arbiters).
  mutate.py no_swat_c1_2: baseline PASS, const STOCK=True red.

## Q49 C2_2 gate guards' "leave" line silent (owner 041) - branch q49-gate-lines

- Owner's 041 log (20:37-20:52): the logged gate denials (HarbourSoldier07/08 at gate 0, 11/12 at gate 4) all
  spoke; a silent one is a short Guard -> DenyAccess -> Guard the per-second state sampling misses. No mod code
  writes DialogTimeStamp; saves.rs already reroutes GetTime, so a restored stamp is not in the future.
- Cause 1 (stock Enemy.sdl DenyAccess): one shared speech clock, scene float DialogTimeStamp; the warning only plays
  when it is > 10 s old, else gesture only. Also set by every enemy's combat shout (OnAttackTargetPlaySound, AttackTarget
  entry; the mod's hunt AI re-enters AttackTarget often), Ivan, the other gates.
- Cause 2: C2_2 was never added to rr_free_speech.TARGETS, so C2_2's warnings still use being.sdl DialogRun, which waits
  on Dialog.RequestEnter() (engine's one dialog mode, camera cut). Seen headless (stock run, gate 4): HarbourSoldier12 in
  DialogRun, SubTitles never up within 8 s.
- Fix: tools/rr_gate_lines.py (switch gate_lines, build_mod C2_2): the warning plays unless a gate warning started
  < 4 s ago (the partner at the same gate); DialogTimeStamp still set for the shouts. rr_free_speech.TARGETS["C2_2"] =
  Enemy.sdl (in-world RRSpeech, lines take turns via RR_SpeechUntil). No features.ini line (on() defaults to yes).
- Harness lessons: gate warning boxes are 10 x 10 m (scale 500/300/500); box B overlaps A ~1.5 m further in (attack
  after a warning in disguise). In 47's own suit the gate guards just attack. Placing 47 11 m out often lands in the
  harbour / among crates (he never walks); walklib walk_to also stalled - plain face + 0.5 s W holds work. Dialog.ShowText
  is not a Locale GetEntry lookup (capture_text sees nothing); the SubTitles text at +0x80 is not readable as text.
- Test results (fixed build, test_gate_lines.py, all 6 gates, unmuted): 18/18 denials spoken (RRSAY gate line +
  RRSpeech + SubTitles up), run sw-audio-gate-fixed6.log. Harness: walklib face() zigzags +-35 deg - turn_to rotates
  the hero matrix exactly (vfunc 0x5a0, matrix + 16 zero bytes); walk-outs from the walkway to 7+ m (gate 3 has
  little walkway). Each walk-in waits for the last subtitle to go first; a partner's line may still hold it, so
  "spoken" = speaking state + RRSAY line + subtitle up from then on.
- Seen, not fixed: both gate partners sometimes pass the RR_GateLineAt check 0.00-0.04 s apart and both say the line
  (scene-float writes not seen by the other script that soon). One gate-1 / gate-5 approach got the mod's GoAway bark
  (RRBark) instead of a denial. "Error: Unable to locate actor B" with each RRSpeech is harmless (actor B = 0).

## Q55 tick | 1 wrap in subtitles.rs / hints.rs (Antigravity audit; maybe Q49's missing subtitles)

- subtitles.rs stamped SUB_SINCE / LINE_AT with GetTickCount | 1; the next ~10 ms poll in the same 15.6 ms step read
  elapsed 0xFFFFFFFF: sub_hide ~10 ms after a line showed (STALE_MS), a held line dropped at once, and an early-hidden
  line not held. sub_hide only hides the SubTitles window (vfunc 0x214(1)) - the voice is not cut.
- Fix: module-local el() = signed + clamped elapsed; hints.rs KH_AT inline the same. Test export c47menu_sub_clock(tick,
  old) freezes the subtitle worker's clock (old = the unsigned elapsed, for mutate). tools/tests/test_subtitle_tick.py.

## Q56 fair audio - findings (12-23, before changes) - branch q56-fair-audio

### How the game plays sound (static + live)
- Sound.dll makes its device with EAX.dll!EAXDirectSoundCreate, which is a plain jump to DSOUND.dll!DirectSoundCreate =
  the GAME FOLDER's dsound.dll. With eax_reverb installed (default) that is c47load -> DSOAL -> OpenAL Soft, whatever the
  Options boxes say (not checked with UseHW=0). Sound.dll's CoCreateInstance is DirectMusic (CLSID 636b9f10..., IID
  6536115a...), not DirectSound: dsmute.rs's header is wrong about that, and its system-dsound vtable hooks may not reach
  the game's buffers in a DSOAL install (curtain mute also uses OpenAL's gain; the death-jingle duck may not work there).
- Every game sound is a hardware 3D buffer (DSBCAPS_LOCHARDWARE | CTRL3D | CTRLFREQUENCY | CTRLVOLUME, no GLOBALFOCUS;
  DSOAL trace): footsteps are positioned in 3D. With the system dsound (test installs, no DSOAL) a window that is not in
  front is SILENT (DirectSound focus): every "unmuted" hidden-desktop test so far played nothing (recorded: all zeros).
  With DSOAL in the test install the hidden-desktop game is audible (the old 0xa004 open failure did not come back).
- Windows keeps a session's mute per program between runs: python.exe was muted (from muteaudio's selftest) ->
  muteaudio.unmute_pid(); procloop un-mutes its target while recording.
- New tools: tools/procloop.py (WASAPI process loopback: records one process's own output, nothing else on the PC;
  checked with a tone: peak and 12 dB L/R exact), tools/step_waves.py (decodes a level's Steps_* waves in memory; matched
  filter with 3x pre-emphasis finds steps under the ambience: injected -30/-40/-50 dB re the stored wave -> z 62/21/6,
  harbour ambience alone z 14; threshold z 20).

### Footstep data (all 13 levels identical)
- One level-wide CharacterSound (shoe materials Shoe_L/R, default Steps_Concrete); the floor material x shoe map (MMPS)
  picks a sound set (SETC, 3 variants each). SNDC: volume 0-100 + p2 = 1.70 for every step (min distance in m - to be
  confirmed by measurement) + p3 0. NPCs are not set up one by one, so no NPC is silent by data; a floor material with no
  Shoe mapping would be.
- Volumes per surface: Carpet 6-14, Concrete 22-27, Dirt 6-21, Gravel 21-28, Linoleum 16-22, Road 17-20, Steel 17-38,
  Water 23-29, Wood 20-24, Jungle 7-13 (C4), Bare-foot 4-21. Within one surface the variants jump up to 11-14 dB
  (Dirt, Bare-foot), Steel 7 dB: one step loud, the next quiet - poor for judging distance. (Pain grunt 44, silenced
  shot 72.)

### Measured (C2_2 pier, concrete, music off, DSOAL basic stereo, 47 standing in the mercs' suit; PatrolL2 walking past)
- Patroller's steps: -29..-34 dB re the stored wave at 4-6 m, -35 at 7 m (about 1/d). Peaks reach about the harbour
  ambience's own peaks (ambience rms -43 dBFS, p95 -38): audible only as faint clicks at 5-7 m; with the music on
  (MusicVol 90) they will be masked further.
- Direction: bearing +26 deg -> L-R -2.5 dB, +90 -> -11..-14 dB, +137 (behind right) -> -9 dB. Left/right is right;
  front/back is not encoded at all in basic stereo (what HRTF adds).
- 47's own walking steps: -35..-39 dB, centred - QUIETER than a guard 4-6 m away (the listener is the camera, ~3 m
  behind him; the hero's steps may be played at a lower volume - not decoded).
- Guards' hearing (stock Guard.sdl): a footstep (type 4) only counts when 47 RUNS (IsObjectRunning), within 10 m, and
  the guard does not see him -> PersueRunningSuspect. Walking steps are ignored. No occlusion: through walls too.
  noise_stance (per-stance radii) is off by default.
- Unfair part: guards hear running 47 at 10 m through walls; the player hears a walking guard's steps only near the
  ambience floor at 5-7 m outdoors (music off), and cannot tell front from back.

### Proposed (not done; coordinator / owner to pick)
1. Even the step variants: each surface's variants to one volume (its loudest, or median) - data only (build_mod, all levels).
2. Make guards' steps carry: raise the steps' p2 (if it is the min distance) from 1.7 m to ~3.5 m: sources nearer than that
   (47 himself at the camera distance) stay as they are, a guard at 7-10 m gains ~6 dB. Or + volume. Target: a walking
   guard clearly above the ambience at 8-10 m in a quiet room, like the guards' 10 m hearing of a running 47.
3. Headphones (HRTF): alsoft.ini [general] stereo-mode = headphones + stereo-encoding = hrtf (this OpenAL Soft build calls
   `hrtf` deprecated; its Built-In HRTF data is inside dsoal-aldrv.dll). A checkbox in the settings launcher
   (tools/launcher/c47_settings.py, the "Game" box): it needs a game restart, so not the in-game options page. Default off.
4. Tests: footstep audibility (matched filter: steps of a walking guard found at 3 / 6 / 10 m, level falling with
   distance, L-R sign matching his side; mutate: p2 / volume back to stock), HRTF ini check (static), MUTATE entries.
5. A/B pair for the owner: the same patroller pass recorded with stereo-encoding basic vs hrtf (wav, not committed).

### EAX per-room reverb (owner: reminder, picks when)
- Tables exist (mod/eax_tuning.ini, tools/eax_ab.py, tools/c47_eax.py; water-splash-eax.md sections 2-6), never heard in
  game. Now measurable headless: DSOAL + procloop record the game's own output, so test_eax_variants can measure each
  variant's tail / peak ratio instead of the wave backend. Tuning needed: pick a variant by ear (sewer = C5_x / C1_4
  basement STONEROOM rooms: decay x1.15, reflections later), then make it the default.

## Q56 fair audio - done (branch q56-fair-audio, for the playtest after 042)
Coordinator OK'd (a)-(d) with conditions: switches, modest level-out, HRTF default off in the launcher only, the test
red on stock values, wavs local, DSOAL install defaults untouched.
- (a) `step_even` (mod/features.ini, tools/rr_steps.py even_steps): each surface's 3 variants move half way (dB) to their
  median, at most 4 dB. Spread mod / stock dB: Bare-foot 8.4/14.6, Dirt 5.3/10.6, Carpet 3.9/7.7, Steel 3.4/6.8,
  Linoleum 1.5/2.9, Gravel 1.1/2.2, Concrete 0.9/1.8, Water 0.9/1.9, Wood 0.7/1.4, Road 0.6/1.1. 58 of 60 sounds, all levels.
- (b) `step_reach` (rr_steps.step_reach): step p2 1.70 -> 3.50 m. p2 IS the DS3D min distance (proven by measurement:
  +6.0 dB at 7-10.5 m = 20 log10(3.5/1.7)).
- A/B either: set the switch to no in mod/features.ini and run build_mod.
- (c) Settings window (tools/launcher/c47_settings.py), Game tab: "Headphones (HRTF 3D sound ...)" box. Ticked: alsoft.ini
  [general] channels=stereo + stereo-mode=headphones + stereo-encoding=hrtf; unticked: those lines removed (file byte-identical to the shipped
  one). Greyed out without alsoft.ini (eax_reverb off). Settings backup / Undo include alsoft.ini. The installer keeps an
  edited alsoft.ini on reinstall (existing behaviour). C47Settings.exe is rebuilt by package_nexus (build_launcher.py);
  a worktree's copy is old until then.
- HRTF needs `channels = stereo` too (found with ALSOFT_LOGLEVEL=3 / ALSOFT_LOGFILE): the owner's headset (Razer
  BlackShark V2) is a 7.1 device in Windows (mix format 8 ch, mask 0x63f) and OpenAL Soft opens it as 7.1 ("Channel config,
  Main: 5, Real: 8"), so stereo-mode = headphones never applies: a first A/B pair with only the two lines was identical
  (no interaural delay, same ILD per band). With channels = stereo: "Full HRTF rendering enabled, using Built-In HRTF",
  2-channel output. The box writes all three lines; its label says to turn the headset's own surround off.
  Also: the plain (box off) path on that headset is OpenAL Soft 7.1 panning, then whatever the headset / Windows does.
- (d) tests: tools/tests/test_hrtf_switch.py (game-free; --stock red) and tools/tests/test_footstep_audibility.py (game,
  RUN_ALONE, makes real sound: DSOAL into the test install for the run, music off, procloop + step_waves; --stock = a
  private C2_2 with stock step values, red). MUTATE = [("const", "STOCK", True)] in both.

### Measured (test_footstep_audibility, C2_2, PatrolL2 passing 2.5 m beside 47, same positions both runs, music off)
| distance from 47 | mod median | stock median | paired gain (same step, mod - stock) |
|---|---|---|---|
| < 4.5 m | -27.1 dB (20 steps) | -31.0 (15) | +5.8 (< 3 m), +4.9 (3-4.5 m) |
| 4.5-7 m | -29.7 (10) | -32.8 (9) | +4.7 (incl. 0.0 pairs: another sound) |
| 7-10.5 m | -31.1 (8) | -36.1 (5) | **+6.0** (4 steps, +5.2..+6.8) |
Left / right: 41 of 41 (mod) / 27 of 28 (stock) steps louder on his side. Levels are dB re the stored wave.
- Steps < 3 m from 47 also gained ~6 dB: the listener is the camera (~3 m behind 47), so nearly every step is beyond
  1.7 m of it. step_reach is close to a +6 dB on all steps heard from the camera, 47's own included (see below).
- A 1.5 s harbour sound on the right (t ~13.6 / 20.6 s) matches Steps_Concrete_R3 and is counted in both runs.
- 47's own walking steps (probe, PROBE_HEROWALK, same spot, stock vs mod C2_2): paired +3.0..+4.6 dB (6 steps, ~+4 dB),
  centred. Medians -37.0 -> -33.6 dB. So step_reach is NOT neutral for 47: guards at range +6, 47 +4, a guard 2.5 m away +5.8.
  Option if the owner finds it too much: lower every step's volume ~4 dB with step_reach (47 as stock, far guards +2 dB,
  i.e. louder relative to 47) - not done, coordinator's call.
- A/B pair for the owner (same C2_2 patroller pass + 47 walking, mod level, music off), local only:
  J:\GameDev\C47-wt\sw-audio-q56\probe_ab_plain.wav (box off) and probe_ab_hrtf2.wav (box on: channels=stereo + HRTF).
  probe_ab_hrtf.wav is the failed first try (two lines only, no HRTF) - ignore. Measured: L/R coherence 0.83 -> 0.47;
  ILD on the side 200-1000 / 1000-4000 / 4000-12000 Hz: -1.4/-1.9/-2.3 -> -0.9/-2.5/-3.7 dB (rises with frequency like a
  head); the patroller's step clicks L-R median -10 -> -27..-42 dB. HRTF file is 5 dB louder overall (rms -38.8 ->
  -33.9 dBFS) but the plain file is Windows' 7.1 -> stereo downmix of the recorder, not what the headset plays: compare
  the direction, not the loudness. 47's own steps stay centred in both.
- Recordings (local only, not committed): J:\GameDev\C47-wt\sw-audio-q56\probe_ab_plain.wav (mod, plain stereo),
  probe_walk_stock.wav (stock step values), tools/test-results/footstep_audibility/mod.wav / stock.wav.

## 12-23 follow-ups (q56-fair-audio)
- 9ac33b42 Headphones box: collect() compares with the live alsoft.ini state (tick/Save/untick/Save left HRTF on);
  test_hrtf_switch check 8 drives the real window hidden. Old launcher: check 8 FAIL; fixed: PASS; mutate proven.
- 39516901 Q61 test_sound_channels reads SfxVol/MusicVol/SpeechVol/MusicQuality from Hitman.cfg (test install now
  80/90/90: the fixed 80/80/90 could not match). Normal PASS block [16]; --stock FAIL [8].
- e2e62fcf harness watch.py: debugger loops now close hFile of CREATE_PROCESS/LOAD_DLL events. Before, under
  C47_CRASHLOG=1 the test process held every DLL its game loaded (footstep test's DSOAL uninstall: PermissionError).
  mutate.py footstep_audibility: proven (baseline PASS 726 s, STOCK red by verdict). Follow-up: bm_dbg.py has
  the same ContinueDebugEvent pattern (interactive tool, not touched).

## 12-24 footstep test red: the harness cut its own recording, the footsteps are right (branch footsteps-1224)
- Cause: headless.py's muter (muteaudio.start_muter) sets the game's session mute every 0.5 s in its first 20 s, then every
  2 s; procloop un-mutes it every 0.5 s. Process loopback records after the session mute, so 37 % / 47 % of the two red
  recordings were digital silence: holes of 0.28-0.33 s every 0.50 s, later 0.32-0.41 s every 2.0 s, i.e. the muter's own
  timing. The edges are clicks that match Steps_Wood_R2 (59 of 61 "wood steps"), and the quieter background lets more pass z 20.
  The 12-23 recordings have no hole. Most likely they were made with C47_TEST_AUDIBLE=1 set by hand (procloop's header asked
  for it, the test never set it); not provable afterwards.
- Not the cause: same start, same line, same 47 spot, and the steps outside the holes are at the same times and levels as on
  12-23 (t 0.55 / 1.08 / 1.62 / 5.55 / 6.15 / 6.68 / 7.21 s: within 2 dB). Guard scripts, pace and sound plugin don't matter here.
- Fix: muteaudio.hold(pid): the muter leaves a pid alone while ProcLoop records it, then mutes again (the owner's PC plays the
  test's sound for those ~25 s only). Every ProcLoop user gets it, no environment variable needed.
- Test made robust: (1) check "recording without holes" (procloop.holes) names a broken recording; (2) his surface comes from
  the level: floor texture under his path -> MATL material -> MMPS shoe map -> SETC waves. C2_2: Floor_33a = Stone (58 of
  80 points; 19 wooden sleepers, 3 rails) = the Steps_Concrete waves; (3) gait(): a hit counts only while he walks and with
  another hit one step away on the other foot or two steps away on the same one. Drops the harbour sound at 13.6 / 20.6 s.
  No limit was changed. On the old recordings: 12-23 mod 22 of 38 concrete hits kept, medians -24.3 / -26.8 / -31.0 dB, side 20 of 20;
  12-23 stock 16 of 27, far -37.2 dB (red).
- Live 12-24, no environment variable set: mod PASS, no holes, 27 steps every 0.54 s, medians -24.3 / -26.7 / -30.9 dB (12-23:
  -27.1 / -29.7 / -31.1 with all concrete hits, the same as today through the new filter), side 24 of 25. --stock FAIL on
  exactly the three stock checks: p2, evened, far steps (-36.8 dB); recording, floor, finding, falling level and side are ok.
