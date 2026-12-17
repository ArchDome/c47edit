# Fight / low-health music (Mellow Fighting) - design + prototype (2026-12-02)

## The track
- `Music/Romania/Mellow Fighting.sgt` (and a Low copy) is a DirectMusic segment. Nothing in HitmanDlc refers to it
  by name, so the game can never pick it. See FIXES.md "Death music" and re-cutcontent.md Part 4.
- A pre-rendered copy is in the main checkout at `music-preview/Romania/Mellow Fighting.wav`: 44.1 kHz, 16-bit
  stereo, 87.3 s, 15 MB. It is not in git (rendered from game data).

## Two routes

**A. DirectMusic, in the engine (the real one; needs live RE and game time)**
- HitmanDlc FUN_0fd07950 registers each region's segments on the music object at `[[sysi+0x38f5]+0x1c]`.
  - It uses vfunc 0x10c(dir, file, level, mood id). Romania uses ids 1, 2, 3, 0xe, 0xf, 0x10.
  - The moods: FUN_0fd033f0(mood) is the setter. FUN_0fd07830 / FUN_0fd07870 push and pop a 20-entry mood stack at
    +0x179; the current mood is at +0x161.
  - In the levels, mood changes come from MusicControl objects (`MSG_CHANGEMUSIC`).
- The steps:
  1. From c47menu, after the level's registrations, call vfunc 0x10c once more:
     `("Romania", "Mellow Fighting.sgt", level, 0x11)`. The DLS / style it needs ship in Music/Romania, and the
     region's other segments use the same ones.
  2. On low health, push mood 0x11 (FUN_0fd07830). Pop it when the danger is over. Pushing keeps the level's own
     mood under it, so popping restores it.
- Unknowns, which need probes in game:
  - whether vfunc 0x10c works after the level has loaded;
  - whether a level outside Romania can use a Romania segment (the DLS has to load);
  - the setter's calling convention;
  - whether pushing during a fight fights the engine's own Fight mood (id 2).
- Pay-off: real crossfades, the game's music volume, no double music.

**B. A WAV through winmm (the prototype; compile-only)**
- This is the path the death jingle already proved (death_music.rs). c47menu `fight_music.rs` loops
  `<game>\Sounds\FightMusic.wav` with PlaySoundA(SND_ASYNC | SND_LOOP | SND_FILENAME | SND_NODEFAULT).
- build_mod copies the WAV from music-preview/ when `fight_music = yes`. Only the main checkout has that folder.
- **When it starts:**
  - 47's health (hero+0x3024) drops below `LowHealth` % of the most he had this life (default 35);
  - optionally, he was hit within `HitSecs` s (default 0 = off). A hit is any drop in health. This is the cheap
    "in a fight" signal: the engine's own Fight mood is not read yet (route A).
- **When it stops:**
  - `StopSecs` s (default 4) after neither condition holds;
  - when the mission is left;
  - on a load (a new hero object, or 47 back to full health);
  - on our own restart or checkpoint load.
  - On death, the death jingle replaces it (dj_tick runs first and PlaySoundA has one voice per process).
- **Shared voice:**
  - The fire-mode click skips while it plays (firemode.rs checks FT_PLAYING).
  - It never starts while the jingle plays.
  - If the file is missing, PlaySoundA fails once and is not retried until the next life.
- **Settings:** c47menu.ini `[FightMusic]`: Enabled=0 (build_mod writes 1 when the feature is on), LowHealth,
  HitSecs, StopSecs.
- **Test export:** `c47menu_fight_music()` returns starts | playing << 8 | enabled << 9.
- **Known limits:**
  - It plays over the level's DirectMusic track, and the game's music volume slider does not affect it.
  - It always starts at 0 s, with no fade.
  - 15 MB in RAM while it loops (winmm reads the whole file).
  - Ducking the level music needs route A's music object.

## To test (game slot; not done)
1. Turn it on and rebuild from the main checkout. Headless: `god 0`, damage 47 below 35 % (script or console), then
   check that `c47menu_fight_music() & 0x100` is set. Heal or load, and check that it clears within StopSecs + 0.2 s.
   Kill 47 and check that the death jingle starts (`c47menu_death_music()`).
2. Owner listens: the mix against the level music. Is a WAV over the music acceptable, or is route A needed?
