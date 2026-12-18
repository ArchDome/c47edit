# Weapon audio + weapons in water (owner playtest 035)

## A. Imported weapons fired silently - FIXED (feature `weapon_sounds`, default yes)
- Cause: `c47lvl.import_subtree` (the armory, rr_armory_groups.py) maps a weapon's sound refs BY NAME through the target's
  SNDR. SNDR is the chapter-wide name list (C1_1 names "Desert Eagle - Shot" = 1105 like C1_3), but SDNA only holds SNDC /
  WAVC objects + Pack.WAV waves for the sounds the level uses. So the ref resolved to an id with no sound object: silent.
  Playtest 035 audit: 8-46 dead refs per mission (shots, reloads, empties, knife swings, the Taser burst): Deagle in C1_1 /
  C2_x, Beretta SD + Luger in C0_1 / C1_1 / C4_x / C5_x, R93 in C2_x / C5_1, Blowgun, Sawn-off, Franchi, AK, M16 ...
  The clean install has none (every native ref is live); the default build (armory off) has none either.
- Also: a silent shot makes no noise record, so guards never HEARD those guns (test_weapon_sounds_live: Sound.dll turns the
  playing sound + its SoundEvent into the AI's records; stock 0 records for an imported M16 / AK, fixed 6).
- Fix: tools/rr_weapon_sounds.py, run in build_mod after every weapon-adding step (armory, new pistols, Derringer, 2x
  copies): every sound ref inside a ZITEMGROUPWEAPON subtree that is not a live SNDC/SETC gets the sound object of that
  name (+ its wave unless the level has one of that name) copied from the first clean mission that has it, new ids at the
  end, stale SNDR row of the name dropped (rr_extra_sounds.apply_hero's pattern), refs repointed (shared DBLs unshared).
- Derringer shot (owner: "a gun that sounds weaker ... a slightly pitched up beretta shot"): rr_extra_sounds.beretta_shot =
  the stock "Beretta - Shot" wave (Beretta_Shot2.wav, from the clean install at build time; nothing new stored) resampled
  +3 semitones (DR_SEMITONES), gain 0.7 (DR_GAIN), 80 ms fade; sound params stay 75 / 4 (Beretta 92 / 8).
  `derringer_python_shot = yes` brings back the Hitman 2 Colt Python shot.
- Tests: tools/tests/test_weapon_sounds.py (static; `--dir <install>` audits any install, e.g. a playtest: 035 FAILS,
  `--stock` fails the synthetic part), tools/tests/test_weapon_sounds_live.py (RUN_ALONE, sound=True muted: C1_2 copy +
  imported M16A2 / AK47; one game per gun - a third gun in one headless game never fired).

## B. Weapons in water - no change needed; test added
- tools/tests/test_weapons_sink.py: 47 is put 2 m over the water and lets go of a Beretta (MSG_DROPITEM: the engine's
  own drop wakes the gun's rigid body). C1_4 sea, C1_4 garden stream, C2_1 / C2_2 harbour, C4_1 river and the water under
  C4_1's bridge 2 (Shot 1 like C2_2): the gun falls through and keeps falling (out of the world, like bodies); C3_1 pool:
  rests on the pool floor (-145, surface -56). `--stock` C2_2: rests on the water at y 425 (the stock floor).
- So rigid bodies collide with Background only; Shot 1 water (C2_2, C4 bridge 2) does not hold items. A throw_any throw
  aims at the scene ray's first hit (bullet mask): its spot can be the water surface, then the woken body sinks from there.
- Dead ends: moving an item that already lies (vfunc 0x160) does nothing; item vfunc 0x248("ZGEOM_QRigidBody", 0 or 1)
  returns a NEW object each call (creates one), and waking it from a test crashed C2_2 (as C2_1 before). Use a drop.
- A spot over the garden stream's bank (RiverEdge_03, Background 1, y -779..-669, above the -800 water) holds a gun:
  that is land, not water (the test spot is mid-channel, x -4180).
- Not covered: the tiny C5_1 Hall100 pool and the C4_3 lobby fountain are solid (Background 1, 15-30 cm deep): left as is.
