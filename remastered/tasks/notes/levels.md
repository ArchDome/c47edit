# levels session notes

## EAX reverb via DSOAL (2026-12-02)
- The plan's winmm.dll loader does NOT work: a real launch showed Windows loads the system winmm.dll / version.dll first
  (a shell32 import, position ~24 in the module list), so a copy in the game folder is never used. dsound.dll is the only
  proxy name that works (Sound.dll and EAX.dll import it and nothing system-side loads it earlier).
- So `plugins/c47load` (no_std, import-free, 7 KB) is installed as the game's dsound.dll: it loads scripts\*.asi (+ root
  *.asi, calls InitializeASI) like the Ultimate ASI Loader and forwards the 12 DirectSound exports (ordinals kept, Sound.dll
  and EAX.dll import by ordinal) to DSOAL, shipped renamed as dsoal.dll. Files: mod/assets/dsoal (c47load.dll, dsoal.dll,
  dsoal-aldrv.dll, alsoft.ini, Documentation = LGPL/OpenAL Soft licences). Rebuild: tools/build_plugins.py.
- Installer switch `eax_reverb` (default yes in features.ini now; flip to no if the owner hears trouble): backs up the old
  dsound.dll as dsound.dll.before_RemasteredRestored, notes created files in _RemasteredRestored_eax.txt; off/uninstall
  restores. Works with Steam and GOG alike (both Sound.dll import dsound.dll; no game file is patched).
- Verified headless (sound on, real loader): c47hud/c47menu/c47turn/h1w load through c47load, identical result to the
  stock loader. DSOAL log (DSOAL_LOGLEVEL=3): the game enumerates devices, creates DSBCAPS_LOCHARDWARE|CTRL3D buffers and
  queries DSPROPSETID_EAX20_ListenerProperties - so DSOAL serves what the options screen asks for. Hitman.cfg already has
  UseHW=1 UseEAX=1. NOT verified by ear/eye: the Options > Sound boxes becoming clickable and the sewer reverb (owner, 007).
- tests/test_eax_install.py (static) passes. tests/test_real_loader.py: the load check passes, its last part (quick key 2
  pistol) fails with or without this change (pre-existing on this branch).
- DSOAL alsoft.ini = all defaults. HRTF build exists in J:\Tools\dsoal\r699\DSOAL+HRTF if the owner likes headphones.
- Antigravity body-blame item (rr_body_blame IsTarget init): already fixed in 1a3057e, merged.

## Death music / SD sounds (2026-12-02): not done, more findings
- Death music: the mood is not chosen by level scripts (only C1_4_Lei.sdl calls Sound.PushMusic(7)/PopMusic). HitmanDlc keeps a
  mood stack on the music controller (FUN_0fd07830 push / FUN_0fd07870 pop, current mood at +0x161, a 20-entry stack at +0x179);
  FUN_0fd033f0(mood) is the setter (mood 0x10 goes through FUN_0fd07d20 directly, everything else FUN_0fd07ca0 = "default
  mood", honoured only when the stack is empty). It has no static caller (vtable / message handler MSG_CHANGEMUSIC, 0fee0c10),
  and the level data's `lGameMood` property (FUN_0fd270f0) is the other source. Nothing found that says "hero died".
  To go on: probe live (find the controller object, watch +0x161 while 47 fights / dies / a guard is alerted) - tools for that
  do not exist yet; then register Romania/Mellow Fighting.sgt (never referenced) under a free mood id via vfunc 0x10c and set it on
  death. Still unconfirmed that this track IS the cut death music.
- SD sounds: unchanged (see FIXES.md "SD sounds, findings"; source-art is only in the main checkout, not this worktree).

## Death jingle + Lee Hong's Contracts lines (2026-12-02, owner's own sounds in mod/assets/voice, gitignored *.wav)
- Death jingle: `Sounds/DeathJingle.wav` (feature `death_jingle`), played by c47menu `death_music.rs` through winmm
  PlaySoundA when 47's health (+0x3024) goes from >0 to <=0 live (not for our restart / checkpoint load). Plays on over the
  mission-failed laptop; the next mission's hero stops it. ini [Menu] DeathJingle=0 = off. Test `test_death_music`.
  Not the cut DirectMusic track (never found), so no mood-stack work was needed.
- Lee Hong (feature `leehong_voice`, `tools/rr_voice.py`): 4 lines converted to IMA ADPCM 22050 mono (own encoder) and
  appended to Sounds/Speech/English.bin + .idx (idx = text listing, sizes in order; the installer now backs both up).
  Resources C1_4/Dialogs_1/LeeHong/Taunt1..3, Escape1 (locale resources.xml). Script: RRTaunt() at the start of
  AttackHitman (visible, every ~10-16 s, in-world, he keeps fighting); SpawnHQ (sent by Zun after the poisoning cut
  sequence) -> RREscape state: shouts, runs to HQ point 2, then Idle. Test `test_leehong_voice`.
- Subtitle texts are "..." placeholders: nobody has transcribed the lines yet (rr_voice.LINES).
- gsc gotchas found: Com.SetSceneFloat wants a variable, not an expression; `int x = float expr;` does not convert (declare, then assign).
- Packaging: package_nexus copies assets/voice - these are Contracts sounds, the owner's call whether they ship.
