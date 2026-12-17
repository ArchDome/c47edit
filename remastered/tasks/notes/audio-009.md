# audio-009: Derringer sounds + sleeping sounds (branch audio-009)

## What the Derringer had (C1_4 / C3_1, identical)
`GunDerringer` (Items) has children HolsterWeapon (HolsterGun), PullWeapon (PullGun), the `Derringer` main state,
PosBox_Muzzle* and PosBox_MuzzleExit. Its DropSound is DefaultDropSoundGun. **Only the shot was missing**: MuzzleExit's
Sound was 0 (the owner's "muted derringer"). It also has no Empty / Reload ItemStates (Deagle: `<end ZGEOM_ItemState>`
mask 256 = _Empty, 512 = _ReloadClipIn / _ReloadChamber, 32 = muzzle boxes, 8 = holster, 16 = pull, 8191 = main).

## Feature `derringer_sounds` (default ON; tools/rr_extra_sounds.py, build_mod after loud_shot_sound)
- MuzzleExit Sound = new `RR_DR_Shot` (Hitman 2 Colt Python shot, range 75 / 4 like Gun_Silenced).
- The Deagle's _Empty / _ReloadClipIn / _ReloadChamber ItemStates are cloned into GunDerringer as `Derringer_Empty`
  (stock Gun_Empty dry-fire click), `Derringer_ReloadClipIn` (`RR_DR_Open`, Python "Open" = break-open),
  `Derringer_ReloadChamber` (`RR_DR_Close`, Python "Close" = snap shut).
- Equip / holster / drop: stock sounds already exist (PullGun, HolsterGun, DefaultDropSoundGun): left alone.
- Sources: the owner's HitmanAudioTool exports under editors/HitmanAudioTool_v1.0.1/Hitman Games Audio (H2SA ...
  GunColtPython_*.wav); converted by rr_voice (22050 Hz IMA ADPCM) on the fly. Game data stays local, not committed.
- Honest limit: the Derringer has no reload animation / engine reload for it that I could confirm; if the engine never
  enters state 512 / 256 for it, only the shot is heard (the states are harmless). Listen for: bang when firing; click
  on an empty gun; click-open / click-shut if it reloads.

## Feature `sleep_sounds` (default OFF until heard; needs `syringe = yes`)
- `RR_Snore` sound added to each level's bank (Contracts `Snorring_E_M2_03`, 6.3 s, range 38 = quiet).
- rr_sleep.patch_being(snore=True): `state RRSedated` loops `TrackLinkObj.PlaySound("RR_Snore"); sleep(9)` while
  iRRSedated == 1 (prints `RRSNORE <ref>`). PlaySound = positional at the character, like the *DieStrang* call in
  being.sdl. The finishing-shot handler still ends the loop (state switch).
- Other candidates if the owner dislikes it: Snorring_E_M1_01 (29 s), M2_01/02/04, Blood Money `Snoring_S_Witness_M05_01`.

## Tests
- `tools/tests/test_extra_sounds.py` (static, instant): sound objects exist + resolve + ADPCM, states cloned, idempotent,
  snore script text. PASS.
- `tools/tests/test_derringer_live.py`: C1_4 / C3_1 boot headless with the new data, 3 shots, still running.
- `tools/tests/test_syringe_sleep.py --snore`: live; the sedated body's script logs RRSNORE.
Headless sound is unreliable here (DSOAL device), so nothing was heard.

## Where I stopped (paused by the coordinator, owner decision: one lane at a time)
Done and statically tested: both features, test_extra_sounds.py PASS, full build_mod OK.
NOT run: tools/tests/test_derringer_live.py (queued behind other game runs, stopped), test_syringe_sleep.py --snore,
tools/lint_plugins.py. Resume: run those three, then hand over for merge.
Source files (owner's HitmanAudioTool exports, editors/HitmanAudioTool_v1.0.1/Hitman Games Audio, all 44.1 kHz 16-bit mono PCM,
converted to 22050 Hz IMA ADPCM by rr_voice):
- H2SA/Scenes/C1-1/C1-1__MAIN.WHD/SoundFX/Weapons/Guns/GunColtPython_{Shot,Open,Close}.wav (0.70 / 0.14 / 0.12 s)
- HCon/Streams/Snorring_E_M2_03.wav (6.3 s); other snores: Snorring_E_M1_01, E_M2_01/02/04, HBM Snoring_S_Witness_M05_01

## 47's damage noises (owner playtest 016, "bring back those 47 damage noises") - feature `hero_voice` (default ON)
- **Stock, not ours, and not removed by us.** 47's hit handler (HitmanDlc 0xfddf9f0, 0xfddfa40 and the one before: each
  `(**(code **)(*param_1 + 0x908))("*Pain*")`, vtable +0x908 = the character PlaySound) searches the sound SET named by
  the Hero object's string property "Hitman". That set (SETC; members Body_Drag, Clothes_1, Clothes_2, sub-sets
  Hitman_Die = HitmanDie1/2/5, Hitman_Pain = HitmanPain3/5/6) is **missing from the stock levels C1_1, C1_4, C2_1, C4_3,
  C5_1** (their SNDR names table still lists Hitman / Hitman_Pain / HitmanPain3.. with no object behind them: the sets
  were stripped from the shipped data). The mod's banks equal the clean install's (no mod change touched them), so 47 was
  never audible when hit in those five levels; C0_1, C1_2, C1_3, C2_2, C3_1, C4_1, C4_2, C5_2 have it. (Body dragging
  and clothes-change sounds were silent there too.)
- Fix: rr_extra_sounds.apply_hero copies the set tree (sets, 7 sounds incl. Body_Drag, waves) from the clean C1_2 into
  each level lacking it (new ids; the stale SNDR row of the same name is dropped).
- Test `tools/tests/test_hero_voice.py` (static, by the call's resolution: test games are muted): in all 13 mission
  levels of the build the Hitman set exists, `*Pain*` matches exactly Hitman_Pain, the pain sounds' waves are ADPCM in
  Pack.WAV, one SNDR row per name; the patch on a stock C1_4 creates it and is idempotent. `--stock` fails on the five.
  Live: test_derringer_live.py (C1_4, C3_1 boot headless with the new data) PASS.
- The cut-content `hitman_pain_voice` (guard-script grunts, off) is separate; with hero_voice ON it would double the grunts,
  so leave it off. Listen for: a grunt each time a bullet hits 47 in C1_4 (Zun fight), C5_1 etc.
