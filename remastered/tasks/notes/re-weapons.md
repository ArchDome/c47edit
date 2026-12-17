# re-weapons (reverse engineering: fire modes, ladders, dropped-item spot, silenced sounds)

## 2026-12-03: playtest 007 weapons items (in game, worktree re-weapons)
- **Knife (f0b4afe), PASS test_knife_damage.** Cause: an NPC's hit becomes the script event SE_ProjectileHit
  (being.sdl: iHitPoints -= damage) in the track-link's 0xfdfe170. That picks the damage by weapon type
  (weapon +0xd9):
  - guns: weapon vfunc 0x4e0(distance) x body-part factor (char vfunc 0x6c8);
  - type 6, the knives: ftol(body-part factor) alone (0xfdfe3f1).
  So no DamageMul ever reached a stab. Measured: knife DamageMul x1 / x15 / x1000 and AmmoKnife NearDamage
  (+0xdd) 10 all gave the same stabs. The earlier "fix" (DamageMulAllRanges) only changed 0x4e0, which stabs
  never call.
  - Fix: damage.rs kd_hook multiplies the factor by the knife's 0x4e0(0); `[Menu] KnifeWeaponDamage=1`.
  - Knives x15 -> x3 in build_mod: 2 stabs from the front (x15 = 1 stab). test_damage now expects 9: it FAILS
    on the current test install until its levels are rebuilt with x3.
  - The instant kill (unaware / from behind) sends no hit info, so the script's damage < 0 means instant death.
    Unchanged.
  - Findings from the way:
    - the hero's own hit handler is 0xfddf6f0, the NPC one is the track-link conversion above;
    - NPC health lives in the script (iHitPoints), not at +0x3024.
- **Q holster with the car bomb: not reproduced.** C1_2 with giveall, and with the real laptop loadout: BombCar in
  hand, Q, hands empty, in both. Need the exact situation: near the car / planting zone? controller? QuickTake?
- **Fire mode:**
  - The label no longer draws over the laptop (1125bb0).
  - Putting the mode in the item menu's row text ("UZI semi-auto [X]") is NOT done. The row's child ZTEXT
    (vtable 0xfeb4b48) holds char* at +0x103 and +0x10b ("UZI"), but writing those does not change the drawn
    text: it is laid out when set. That needs the engine's set-text path. No ZTEXT vtable slot writes
    +0x103 / +0x10b, so it is probably the property system.
  - The "sometimes can't switch, fixes itself" jam was not reproduced (test_fire_mode_label: 3 of 3 toggles).
- **first_shot_accuracy:** explained for the owner in `tasks/notes/first_shot_accuracy.md` (49600ad).
- **Sprint breaks a drag (1125bb0):** c47turn `[Move] SprintBreaksDrag=10`. Run held 10 frames while dragging
  calls hero vfunc 0x934(0) (the drop). test_action_keys covers it: PASS, along with no_auto_drag, garrote_drag
  and disguise_drag.

## 2026-12-02 night: in-game fixes after account 2's run (merged main first)
- test_lean FAIL -> PASS (38a9156): the test install's Hitman.cfg maps LeanOutLeft twice (numpad 7, then Z); the game
  uses the LAST mapping, lean.rs took the first. The eye easing and the wall gate's camera-row age now use game time
  (sysinterface +0x37c5): lockstep stretches wall time. The double tap sets 0x4000000 | lean bit in game (0x4800000),
  not 0x2800000; ST_STEP = 0x6000000.
- test_saves_items FAIL -> PASS (9241735): drop_spot put the re-dropped item at its RESTING height; the woken rigid
  body fell through the floor (y 6 -> -7970, under ROOT). Now 40 cm over it: lands 5 cm from the saved spot. No stall
  seen in 3 runs.
- test_fp_third_person: no hang here (70 s), but the ladder-guide phase failed: the test's search found 0xfdba0bc
  (inside HitmanDlc's image, not a guide) and +0x2efe never cleared. The +0x2efe span now ships OFF
  ([Menu] FirstPersonLadderGuide=0; the 0x400 bit as before); the phase runs only with `--guide`. PASS without it.
  Open: find the real T1Guide_SewerLadder object (T1GuideList) and verify +0x2efe before turning it on.
- Same first-mapping bug in pad_game.rs read_cfg (line ~95, controller's module): not changed here.

## 2026-12-02 evening (compile-only, NOT RUN: no games on the PC)
- 0c3d337 lean stage 2: no leaning into walls (Hitman 2's rule, read from the H2 memory dump). Details and tests in
  tasks/notes/re-lean.md.
- fire-mode click (FIXES "Fire mode (X): a click sound"): firemode.rs plays a click on every mode change of the gun
  in hand. It uses `<game>\Sounds\FireModeClick.wav` if present, else a click made at start-up (two transients,
  noise + a 3.2 kHz ring, about 30 ms), through PlaySoundA. There is no click while the death jingle plays, since
  PlaySoundA plays one sound at a time.
  - ini `[Menu] FireModeClick=1`, `FireModeClickVolume=45`. It works with FireModeLabel=0 too.
  - The owner's "better click.wav" isn't in the tree. To use it, put it at Sounds\FireModeClick.wav (16-bit PCM or
    IMA ADPCM; PlaySoundA reads both) and have package_nexus copy it.
  - test_fire_mode_label also checks that the click was asked for on at least 2 X presses (c47menu_fm_click). Whether
    PlaySoundA started it is only printed, because headless may have no audio device.
- Tests to run on ship day (this branch): `python tools/tests/run_all.py lean fire_mode_label fp_third_person
  saves_items signatures sd_sounds`, plus the loud-shot check. By ear: X on the UZI clicks, and the click doesn't cut
  off the death jingle.

## 2026-12-02 implementation (coordinator approved 1-3; all NOT RUN yet - game slots busy until "ship done")
- a757bc0 ladder: first_person.rs fp3_tick = on a ladder while hero+0x2efe != 0 (0x400 kept as fallback).
  test_fp_third_person: new phase hands 47 C1_2's T1Guide_SewerLadder guide (+0x2efe, +0x2f02 = 0.5) and waits for
  the engine's exit. Risk: the guide object may not be the one the grab uses (then the engine may crash / not move).
- c9a799e fire mode: firemode.rs draws "(auto)" / "(semi-auto)" above the weapon box (x = w - 175*s, y = 96*s from the
  bottom: position guessed, check by screenshot) for FireModeLabelMs after X or a weapon change; only for guns whose
  group Operation is 2/3. ini [Menu] FireModeLabel=1, FireModeLabelMs=3000 (build_mod.py). Toggling stays the
  game's own X (already rebindable as ToggleWeaponMode); no click sound yet (FIXES asks for one: the engine plays no
  sound on the toggle; next: play the gun's Gun_Empty sound object or the owner's "better click.wav").
  Test: tools/tests/test_fire_mode_label.py (UZI: >3 shots + "(auto)", X -> 1 shot + "(semi-auto)", X -> auto).
- 766bfc1 drop spot: drop_spot.rs hooks the 0x160 call at 0xfd9e5c9 (call -> stub -> jmp [edx+0x160]); saves.rs
  witems_restore registers (wrapper, saved world pos) right before its MSG_DROPITEM (one line). test_saves_items now
  checks < 1 m; test_signatures: Item 0x160 pops 2. Assumption to check: 0x160's position is world, not local.
- SD sounds DONE (static, see commit): tools/rr_sd_sounds.py (build_mod feature `sd_sounds`, after the level is
  saved; package_nexus copies the 4 samples to data/assets/sounds/sd). Per SD level it appends 4 waves
  `Sound\AllLevels\Waves\Shots\RR\RR_SD_{Shot,ClipIn,Chamber,Empty}.wav` (Pack.WAV WPCM chunks; a fresh level's
  PackRepeat.WAV is expanded first = byte-identical to the hand-made Pack.WAV, 221/221) and 4 sound objects RR_SD_*
  (SNDC, params copied from Gun_Silenced / Beretta - Clip-In / Beretta - Chambering / Gun_Empty). **New ids = the
  level's highest audio id + 1, 2, ...** (wave, sound pairs; e.g. test build C1_3: sounds 2159 / 2161 / 2163 / 2165,
  C2_1: 2026..2032) - they differ per level and per build, nothing hard-codes them. The SD's MuzzleExit (SoundEvent
  stays SILENT_SHOT) / ReloadClipIn / ReloadChamber / Empty point at them. Those states SHARE their DBL with the
  loud Beretta (and _Empty with all 7 guns): c47spk Level.unshare(o) gives the SD its own copy. Sources: the owner's
  top-level files (Silenced Shot.wav and chamber.wav are 16-bit PCM -> encoded with rr_voice.speech_wav to IMA ADPCM
  22050 mono, 512-byte blocks; Clip in / empty click are already ADPCM). Not used: unsilenced shot.wav (would be the
  loud Silverballer = GunHardBaller slot; say if wanted). test_sd_sounds: static part PASS on all 7 SD levels
  (C1_2, C1_3, C1_4, C2_1, C2_2, C3_1, C4_3); the live part (C1_2 loads + fires) waits for a game slot.
- Loud pistol shot (feature `loud_shot_sound`, separate from sd_sounds): rr_sd_sounds.apply_zip(gun=LOUD_GUN
  'GunHardBaller', sounds=LOUD_SOUNDS) adds wave + sound RR_SB_Shot (the owner's 'unsilenced shot.wav', already ADPCM)
  with the params of the sound its PosBox_MuzzleExit played (AMT_Shot), SoundEvent stays SHOT. New ids again = the
  level's next free ones (test build: C1_3 2167, C2_1 2034, C3_1 2004). In all 13 mission levels that have the slot.
  test_sd_sounds checks it in the SD levels (static PASS 7/7); the live part still waits for a slot.
- SD sounds plan (superseded by the above): (a) cheap: per level point GunBeretta92_Silenced's PosBox_MuzzleExit
  Sound at that level's "Silencer_Shot-hard" id (c47spk, RDNS lookup by name); (b) the owner's samples: map SDNA
  (WAVC / SNDC chunks: sound object -> wave id) and PackRepeat.WAV / Repeat.WAV (offset table) to add new waves, then
  re-point MuzzleExit / ReloadClipIn / ReloadChamber / Empty of the SD only.

2026-12-02. Static only: the local decompile (`J:\Tools\ghidra_projects\decomp\HitmanDlc.dlc.c`, no ReVa tools in this
session), capstone (`tools/scratch/disasm.py` from the saves worktree) and c47spk reads of the clean install's level zips.
No game run. Addresses at HitmanDlc's preferred base 0x0fcc0000. **V** = verified in the code (static), **I** = inferred.

## 1. Fire modes (semi / auto)
- **The mode is a per-item field: `item + 0xfe` (u32)**, item = the 'Item' wrapper (vtable 0xfec78fc; 47's hand item,
  hero+0x4c is its handle). Values 0 = Manual, 1 = Semiauto, 2 = Fullauto. **V**
  - ctor 0xfdac050 sets 1; the item's init 0xfdacd00 sets it from the weapon group's Operation: 0 -> 0, 2 or 3 -> 2,
    anything else -> 1 (so Fullauto3 = burst becomes plain auto); 0xfdac470 / 0xfdaddb0 copy it from another item. **V**
  - Other item fields used by the fire code: +0xed rounds in the clip, +0xf2 double next-shot time (engine clock
    `[sysi+0x37c5]`), +0x102 trigger-held byte, +0xf1 byte. **V**
- **Weapon group (ZITEMGROUPWEAPON, size 0x164, ctor 0xfdae920, vtable 0xfec827c)**: Operation enum
  {Manual, Semiauto, Fullauto, Fullauto3} at **+0x138** (getter vfunc 0x4d0 = 0xfdaf8b0), clip size +0x12f (vfunc 0x4c8),
  TimeBetweenShot double +0x11f, TimeReload double +0x127, SniperMode byte +0x133. The level data has e.g. Beretta
  Operation 1 (semi), so the earlier probe could not see a change there: the template never changes, only the item. **V**
- **Toggle**: the group's item-state handler 0xfdaf150 (`lState`, `rItem`, `lAmmoLeft` params), case lState 0xb (what X =
  ToggleWeaponMode sends): `item+0xfe = group->vfunc 0x4ec(item+0xfe)`; 0x4ec = 0xfdaf920 (ret 4): Operation 2/3 ->
  1 <-> 2 flip; Operation 0/1 -> unchanged (pistols cannot toggle). Fire = case 5: switch(item+0xfe): 0/1 one shot per
  trigger pull (+0x102 latch), 2 = repeats while held with TimeBetweenShot. The switch also has a case 3 (fires 3, lState 6)
  that the init never selects (dead burst path). **V**
- **Plugin for click-to-toggle + "(auto)" label** (I, cheap): resolve hero+0x4c with the handle table of 0xfdac3f0
  (`sm = *g_pSysMem; if (h >> 18 == ((u32*)[sm+9])[h & 0x3ffff]) obj = ((u32*)[sm+0xd])[h & 0x3ffff]`), check it is a
  weapon (item vfunc 0x484 returns true for weapons: used before the copy in 0xfdac470), read `group = item->vfunc 0x464()`
  (returns item+0xd4) and `[group+0x138] >= 2` = toggleable. Label: `[item+0xfe] == 2` -> "(auto)". Click: send the same
  message X sends (item vfunc 0x4a8(0xb, 0), call site 0xfde7102), or write +0xfe directly (1/2) on the game thread.
  No click sound found in the handler (the toggle plays nothing).

## 2. Ladders
- **47 does not use BoxLadder.** The grab walks the level ZLIST "T1GuideList" (guides add themselves:
  T1GuideControler 0xfe1c550 -> list vfunc 0x374), i.e. the `T1Guide_*Ladder*` objects (vtable 0xfec3998 class). **V**
- **Enter = hero vfunc 0x8f0 = 0xfdec310** (hero vtable 0xfec9eb4, slot at 0xfeca7a4): for each guide within range samples
  points along it, checks facing, then sets **hero+0x2efe = guide object**, hero+0x2f02 double = position on the guide,
  and switches the camera (hero vfunc 0x26c with MainCamera hero+0x939, msg hero+0x959, guide's camera from guide vfunc 0x268). **V**
- **Per frame = hero vfunc 0x8f4 = 0xfde8c60** (slot 0xfeca7a8), called from the movement code at 0xfdea247 while
  hero+0x2efe != 0. It moves 47 along the guide; on the steep part of the guide (|dir.y| >= const) it ORs **0x10400**
  into hero+0x3034 and sets hero+0x2f12 / +0x2f0a (end times for the clip choice); on the flat end parts it **clears
  0x400** while 47 is still on the guide. Exit: when +0x2f02 >= the upper limit or <= 0: clears 0x400, zeroes
  +0x2f02/+0x2f06/**+0x2efe**, restores the main camera (vfunc 0x26c) and calls hero vfunc 0x868. **V**
- Clip choice 0xfde2xxx (around 0x0fde2250): while 0x400 is set it plays Climb_Ladder (hero+0x2c31) until the clip time
  passes hero+0x2f12 - const, then Climb_Ladder_Off (hero+0x2cd5). So **Climb_Ladder_Off is inside the 0x400 span**;
  Climb_Ladder_Start is only a name in the anim enum (0xfef0f1b), not looked up by the hero. **V**
- **Answer to fp-third-person's assumption:** 0x400 covers the vertical climb incl. the Off clip, but not the first
  frame(s) after the grab (set on the first 0x8f4 update) nor the flat ends of the guide. The exact signal is
  **hero+0x2efe != 0** (grab .. exit). fp3_tick can poll it instead of the bit (same 10 ms worker, no hook); a hook on
  vtable slots 0xfeca7a4 (enter, check +0x2efe after it) / the exit block at the end of 0xfde8c60 would be exact to
  the frame. **I** (no headless way onto a ladder yet; the cutscene ladder doesn't use this path).
- BoxLadder's class (vtable 0xfec2c38, ctor 0xfd7a600, 0xac bytes, box half-size 10.0 x3 at +0x90) only has debug
  draw / shape overrides (0xfd7a870 / 8f0 / 9e0); no enter/exit code there. **V** (what the scripts do with it: not read)

## 3. Dropped item spot
- **The drop itself = 0xfd9e2a0** (hero-family vfunc, slot 0x628 of 47's vtable: 0xfeca4dc; also in 0xfec670c,
  0xfecafc0). Order: item vfunc 0x4a8(7,0) (state), 0x4c4(0,0,1), 0x120(), read hand transform (vfunc 0x190), ray probe
  down (sysi+0x10a vfunc 0x3e0, loop), re-parent to the level (`hero->0x10c(0)->0x43c(item,0,0)` at 0xfd9e516),
  **set the world transform `item->vfunc 0x160(&mat3x3, &pos)` at 0xfd9e5c9**, then either a "placed" path
  (0x1cc + item 0x4ac, ret at 0xfd9e828) or the physics path: `rb = item->0x248("ZGEOM_QRigidBody", 1)`;
  `rb->0xc(1,0,0); rb->0xc(2,0,0); rb->0xc(0x80,0,msg "Activate")`, then "SetSndInfo". **V**
- So the item's spot is written once by 0x160 and the rigid body starts from it **only because events 1/2 + Activate
  follow**. That explains saves' finding (0x160 alone on a resting item does nothing). **I**
- **Cheapest restore** (I): when the load re-drops a saved item, patch the drop instead of moving it afterwards:
  hook the call at 0xfd9e5c9 (or a flag checked by a detour of 0xfd9e2a0) and pass the saved matrix + position to
  vfunc 0x160 for that one item; physics then starts at the saved spot. Alternative on the game thread after the drop:
  0x160(saved) then the same three rb->0xc calls (the probe-thread attempt crashed, so it must be the game thread).

## 4. Silenced pistol sounds
- **Selection:** each gun's fire sound is its `PosBox_MuzzleExit` ZGEOM_ItemState (State bit 32 = IS_ACTIVATE): members
  after the class end are bIsMain, sItemID, lDestination, fActivateDelay, fDeactivateTime, bReuseStateGeom, bAutoRemove,
  pAnimName, rUseGeom, **Sound (sndref)**, **SoundEvent** {NONE, SHOT, GUN_EMPTY, SCREAM, FOOTSTEP, DOOR, BULLETIMPACT, DIE,
  STRANGULATED, SILENT_SHOT}, KeepSoundInItem, bOnlyVisible (the ItemState property string in HitmanDlc). SoundEvent is what
  guards hear (SILENT_SHOT vs SHOT). Reload/empty sounds sit on `<gun>_ReloadClipIn / _ReloadChamber / _Empty`. **V**
- **Ids are per level** (index into the level Pack.SPK `RDNS` list: id u32 + name pairs; low ids = wave paths, high
  ids = sound objects). C1_3: Beretta loud shot 1109 "Beretta - Shot", **SD 1155 "Gun_Silenced" + SILENT_SHOT**, clip-in
  1110 / chamber 1112 (the SD reuses the loud Beretta's reload ids), empty 1098, Hardballer 1092 "AMT_Shot". **V**
- The game's Silverballer SD is the `GunBeretta92_Silenced` slot (meshes swapped), and the build keeps 1155 /
  SILENT_SHOT (C1_3 / C1_4 test install checked), so it is silent-shot already; what's missing is the owner's own SD
  samples (`source-art/.../Silenced Hardballer/sounds/converted/`). **V**
- **Unused suppressed samples:** every level lists `Shot_Silencer_Single.wav` (wave) and `Gun_Silenced.wav`, and sound
  objects "Silencer_Shot-hard" + "Gun_Silenced". Silencer_Shot-hard is used only by the MP5SD (C2_1, C2_2, C5_2); in
  C1_x / C3 / C4 / C5_1 it is listed but no SNDREF uses it. Gun_Silenced is used by the Beretta SD; the R93 uses "R93Shot".
  No silenced reload / chamber / hammer samples exist. Which sound object plays Shot_Silencer_Single.wav (SDNA chunk
  `SNDC`) is not mapped. **I**
- Cheap option (no new audio): point the SD's MuzzleExit Sound at the level's "Silencer_Shot-hard" id (c47spk set by
  name per level) for a different suppressed shot. Owner's samples: still need the RDNS/SDNA + PackRepeat.WAV
  (221 x 'MCPW' size, then 16-byte {offset in Repeat.WAV, ?, size, 'RIFF'}) format to add waves.

Probes (scratchpad, not committed): states.py / muzzle.py / snd.py / sndall.py (c47spk reads of the clean install).
