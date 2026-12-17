# Harbour water floor / splash and EAX reverb tuning (playtest 007 feedback, 2026-12-02)

## 1. Rotterdam harbour: items and bodies stop at the water (feature `water_splash`, default off)
**Finding (static, from the built levels):** the harbour water is a set of tiles, each two flat sheets `WaterTop_NN` / `WaterBottom_NN` (ZSTDOBJ under
`C2-N_HarbourSection_*` / `C2-2_Pier_*`).
- **C2_2:** all 28 sheets are `Background 1` (the solid flag = a floor). That is the invisible floor: a dropped item or a body lands on the water 3.7 m under the quay
  and stays. (`water_walls` deliberately left them: 47 would stand there with no way up. His fall is ended by c47menu Drown now, so that reason is gone.)
- **C2_1:** the 12 sheets are already `Background 0` (the 59 quay walls are moved away by `water_walls`), so things already fall through there. If a body still stops in C2_1, it is
  something else (a ground tile under the water): probe it with `tools/scratch/water_drop_probe.py C2_1 x,y,z` (below) and list the objects under that spot.
**What the feature does:** `tools/rr_water_walls.open_floor(lv, "C2_2")` (hooked in build_mod.py) sets Background 0 on those 28 sheets, each with its own DBL (the
tiles share their property blocks; c47spk writes a shared block from the first sharer only). `Shot` stays 1, so bullets still hit the water and the engine's own bullet splash still plays.
Static test `tools/tests/test_water_splash.py` passes (`--stock` fails). In-game load check: `tools/tests/test_feature_load.py water_splash`.

**Splash: traced live (C2_2, 47 standing on a water sheet of the stock build, Silverballer SD, 3 shots; tools/scratch/water_hit_trace.py), NOT built. Corrected picture:**
- The bullet is a ZSHOTOBJ (vtable 0x0fec994c); its hit handler (vtable slot 0x468, `FUN_0fdd6a70`) ran once per shot (traced). It posts the message `ProjectileHit` (string at 0x0fee55ec) to the scene and
  only for some hit objects (flag 0x200000 on the hit geometry) calls `impact->vfunc 0x310(node, matrix, pos, 0,0,0,1)` at call sites 0xfdd6dd2 (impact) / 0xfdd6f38 (bullet hole).
  **Those two call sites did NOT fire for shots at the harbour (0 hits in 3 shots) although 31 new objects appeared per 3 shots** (clones of the impact templates: VertAnim 0xfe3bf70 objects plus static geoms at the hit
  point, e.g. a vtable-0x2046c8 object at (-7824, 352, -4910) and 0x1fc998 ones at (-7928, 539, -4673) next to the traced hit position (-7930, 518, -4673)). So the impacts are made by a **handler of the ProjectileHit message**, not
  by the 0x310 call in the bullet: the ZT1OBJ class (GeomsExtend ZT1...cpp, `ProjectileHit` registered at HitmanDlc 0x0fef01dc sources, decompile lines ~224159, ~232347-232923 in HitmanDlc.dlc.c) and the training / level
  controller handlers are the candidates. (Also: my earlier note that the 0x310 chain is the splash path was wrong for water; the 0x310 trace above is the evidence.)
- Next RE step (one slot, no code needed first): trace the ZT1OBJ ProjectileHit handler (its registration site gives the function; `watch.trace_calls` with the stack dump as in `VA=1` mode of the script) for a water shot and
  note what it calls to clone the impact group (likely `group->vfunc` clone-subtree with position). Then (b) replay it from Python at a chosen point, check the screenshot, (c) port to c47menu `splash.rs` + body / item crossing detection.
- Tool notes for the next try: `PD=2` selects the Silverballer SD from giveall in C2_2 (PD=3 is the WA2000: a sniper that zooms on click), `DY=500` pitches the view down (a horizontal shot never touches the water), 47 can stand on
  the stock C2_2 water sheet at (-8030, 440, -4705) (start of the level is (-8367, 459, -4560)); `DIFF=1` prints new object-table slots after the shots; `VA=1` traces the VertAnim routine (it is the per-frame draw: useless);
  `SITE=0xfdd6f38` traces the hole call site.
**Time-box result (2026-12-03): stopped, `water_splash` = floor opened only.** Third trace with 47 aiming straight down at the water 1 m away (screenshot `water_hit_aim.png`): the impact call site (0xfdd6dd2) and
`scene->vfunc 0x3b4` of the scene object at sysinterface+0x59/+0x10a both fired 0 times; the ZT1OBJ `ProjectileHit` sites in HitmanDlc are the *sender* side for character shots (Carrot_Dummy),
not the impact maker. Open questions for whoever continues: (1) which scene object the handler's own `FUN_0fe06a10()->vfunc 0x10c(0)` returns (not the 0x10a scene I traced), and its `0x3b4` call
(matrix*, pos*, material, "Bullet", 6, owner, id) is the best candidate for the hit-effect factory; (2) whether water shots make an impact at all (the 31 new slots per 3 shots may be bullet / sound objects, not
splashes: take a screenshot a few frames after a shot into the water). The feature is still useful as is: items and bodies fall through the harbour water in C2_2.
**Game test (queued):** C2_2 with `water_splash = yes`: `python tools/scratch/water_drop_probe.py C2_2 x,300,z` over a water tile of the harbour (use the tile origins in the level: `WaterTop_NN` positions;
note this probe drops the Beretta with `giveall`; moving a dropped item makes it float unless its rigid body is reactivated: **creating a rigid body on the item model crashed the game in C2_1**, so use
mode `NORB=1`, put 47 on the quay and drop the item over the edge by hand instead). Pass: the item and a shot guard's body fall below the old surface height (sheet y) and are gone from view.

## 2. EAX reverb in the Lee Hong basement (feature `eax_tuning`, default off)
**How EAX is applied in this install:** Options > Sound "Use hardware / Use EAX" (Hitman.cfg `UseHW UseEAX`) makes Sound.dll create DirectSound3D buffers and set the EAX 2.0 listener properties
(`DSPROPSETID_EAX20_ListenerProperties`) for the room 47 is in. `mod/assets/dsoal` (installer switch `eax_reverb`; c47load.dll = dsound.dll proxy) forwards DirectSound to DSOAL, which turns
the EAX 2.0 calls into OpenAL Soft EFX reverb. DSOAL has no per-environment settings of its own (its ReadMe lists only DSOAL_LOGLEVEL / DSOAL_LOGFILE) and `alsoft.ini` is all defaults.
**Where the numbers live:** in each level pack, `Pack.SPK > SDNA (sound scene) > SMOR (rooms)`: one record per room (127 in C1_4; the name entry `<zip>\<room group>` then 14 parameters), documented and
verified in `tools/c47_eax.py` (C1-4_RoadOutside07 = exactly EAX's CITY numbers). Sound.dll dumps them as "ENVIRONMENT Preset / Size / Diffusion / REFLECTION Level, Delay / REVERB Level, Delay /
DECAY Time, HFRatio / ROLLOFF / AIR ABSORPTION / FLAGS" and also has five percent scales ("Reverb Scale, Reverb Delay Scale, Reflection Scale, Reflection Delay Scale, Decay Time Scale"): where those
are set is not found (a runtime lever for a plugin; see 4).
**The basement:** 38 rooms use preset STONEROOM (size 11.6 m): decay 1.2-3.7 s, room HF only -300 mB (bright), reverb level -457 to -1875 mB, reflections as loud as -711 mB, first echo 12 ms.
That matches "a little too strong, high pitched" (almost no treble loss in a stone room's tail). Echo / "bounce" is the room's delays and decay: EAX 2.0 has no separate echo control (EAX 3/4 would),
so the levers are reflections delay (<= 0.3 s), reverb delay (<= 0.1 s), decay time and diffusion (lower = more distinct echoes).
**The editable table:** `mod/eax_tuning.ini` ([global], [preset NAME], [room NAME]; keys `reverb_db`, `<field>_scale|_add|<field>`), applied by `tools/build_mod.py` to every level when `eax_tuning = yes`
(`C47_EAX_VARIANT=b` builds with the `[b ...]` sections instead). Shipped default = a first guess for the report: -3 dB reverb and reflections, room HF -300 mB, decay HF ratio x0.9, air absorption -2,
and for STONEROOM rooms decay x1.15, first echoes x1.8 later, reverb x1.5 later, diffusion x0.85. Variants a (lighter), b (darker + echoey), c (strong echo).
**A/B listening:** `python tools/eax_ab.py C1_4 stock default a b c` writes one private copy of the built C1_4 per variant (`tools/test-results/eax_ab/C1_4_<v>.zip`); copy one over the test
install's `C1_HongKong/C1_4.zip`, go down to the basement, shoot / clap, compare first echo and tail length. Listing of any level's rooms: `python tools/c47_eax.py [level.zip]`.
**Global levers outside the table (no rebuild):** `alsoft.ini [reverb] boost = -3` (dB, all reverb of the OpenAL device, any game) is the quick "too strong" knob; `[general] hrtf` / the
HRTF DSOAL build for headphones. Not a fix for "high pitched" (that is the room HF / HF ratio / air absorption numbers above).
**Unverified / to check by ear:** whether "high pitched" is the reverb colour (HF) or something else: e.g. voices pitched up because a buffer's sample rate is mishandled by DSOAL
(then DSOAL_LOGLEVEL=3 output will show a wrong `lpwfxFormat` / frequency); the owner's wording says everything, not only reverb, so check a dry sound too (a shot in an open room with EAX off vs on).
**Tests:** `python tools/tests/test_eax_tuning.py` (static, passes; `--stock` fails); `python tools/tests/test_feature_load.py eax_tuning` (C1_4 loads with the tuned table, alive, not black; queued with the
game slots).

## 3. Queue (game slots)
1. `test_feature_load.py eax_tuning water_splash` (load checks; this session started them, see the commit note for the result).
2. By ear: eax_ab variants in the C1_4 basement (stock / default / a / b / c) with Hardware + EAX on: pick one, copy its [global]/[preset] into the default section.
3. Water: the drop test in section 1 on C2_2 with `water_splash = yes`; C2_1 control.
4. Splash spawn call probe (section 1) before any plugin code.

## 4. Ideas not built
- Live preset cycling: a c47menu debug key that edits the running level's room records (HitmanDlc keeps the active room settings object at +0x88..+0xb8: size, diffusion, room, HF, reflections,
  delays, decay, ratio, rolloff, air, flags) and calls Sound.dll's SetRoom again: hot reload of `mod/eax_tuning.ini` without a rebuild. Needs the object located in the table (same walk as the
  furniture / debris code).
- Poking Sound.dll's five percent scales directly (the likely cheapest runtime lever) once their storage is found.
- Rendering A/B clips offline: OpenAL Soft's wave backend (`[general] drivers=wave`, `[wave] file=...`) with a headless sound-on game run per variant; not written (needs a scripted shot / footstep in the basement
  and the DSOAL loader in the test install).

## 5. Owner listening guide: Lee Hong's basement reverb (C1_4)
Setup once: Options > Sound: Use hardware + Use EAX on (the installer switch `eax_reverb` is what makes these boxes work); DSOAL installed. Variants are copies of the same level with different reverb numbers:
`python tools/eax_listen.py build` (makes `tools/test-results/eax_ab/C1_4_<v>.zip`), `python tools/eax_listen.py use <v>` puts one into the test install (`restore` puts the original back); restart the mission each time.
Numbers for one basement corridor (Basement_Corridor01; reverb / reflections in mB, 100 mB = 1 dB):
| variant | what it is | reverb | reflections | room HF | decay | HF ratio | first echo / tail start | air abs. |
|---|---|---|---|---|---|---|---|---|
| `stock` | the original numbers (what you heard in playtest 007) | -1024 | -711 | -300 | 3.08 s | 0.64 | 12 / 17 ms | -5 |
| `a` | slightly quieter and darker, nothing else | -1224 | -911 | -500 | 3.08 s | 0.64 | 12 / 17 ms | -5 |
| `default` | quieter, darker, a longer tail, later echoes (the shipped guess) | -1324 | -1011 | -600 | 3.54 s | 0.58 | 22 / 26 ms | -7 |
| `b` | much darker, a longer tail and clearly separate echoes | -1424 | -1111 | -900 | 4.0 s | 0.51 | 24 / 31 ms | -9 |
| `c` | very dark, big echoey hall | -1524 | -1211 | -1100 | 4.6 s | 0.45 | 36 / 43 ms | -5 |
Listen: go down the stairs behind the kitchen into the basement corridors, stand still and fire a silenced shot (or clap with a thrown coin), then walk.
 - **Too strong?** Compare how loud the room sound is next to your footsteps: `a` is a little less, `b` / `c` clearly less.
 - **Too high pitched?** In `stock` the tail is bright and metallic; the higher variants darken it. If a dry sound (a guard talking in an open room) is also too high, the cause is not the reverb: tell me and we look at the sound output's sample rate instead.
 - **More bounce / echo?** The delays and tail length: `default` hears a first echo about 10 ms later, `b` and `c` more; `c` is a cathedral, probably too much. Lower diffusion in `b` / `c` makes echoes more distinct.
Tell me the letter you like (and "less / more" of what): that column becomes the shipped table (`mod/eax_tuning.ini` [global] / [preset STONEROOM], then `eax_tuning = yes` as the default).

## 6. EAX variants in game (2026-12-03): what could and could not be checked
`python tools/tests/test_eax_variants.py [variants]` (RUN_ALONE) installs DSOAL into this worktree's test install, loads a private copy of each variant's C1_4 with sound on, puts 47 in Basement_Corridor01 and fires,
then reads the DSOAL log (DSOAL_LOGLEVEL=3, `[eax] trace-commits`). Result of the two runs made here (stock, default, a, b, c in the first; stock, b in the second): the game starts and stays alive with each variant's level, DSOAL loads
and enumerates the sound devices, but **DSOAL cannot open the sound card in the headless test session** (`CreateDeviceShare: Couldn't open device ... 0xa004`, with the default alsoft.ini and with OpenAL Soft's wave backend alike), so
no EAX property is ever set and nothing is recorded. This is the headless environment (hidden test desktop; the default device here is a USB headset), not a defect of the variants: the level data is the same format and loads
(test_feature_load eax_tuning passes for the default table; the variants differ only in numbers inside the 127 room records). It means **the A/B variants have not been heard or logged in game by anyone yet**; the test cannot run
here unmodified. To verify on a normal desktop: run the test without the hidden desktop (a visible `headless.Game(..., visible=True)` run or the real game with `DSOAL_LOGLEVEL=3 DSOAL_LOGFILE=dsoal.log`) and look for `EAX` / `SetAllParameters` lines.
**Owner steps (same as section 5, in order):** 1. Options > Sound: tick Use hardware and Use EAX (needs the installer's `eax_reverb` step: DSOAL files + dsound.dll = c47load). 2. `python tools/eax_listen.py build`. 3. `python tools/eax_listen.py use stock`, start the mission
C1_4, take the stairs behind the kitchen, fire a shot in the corridor and listen; quit. 4. Repeat with `use a`, `use default`, `use b`, `use c` (restart the mission each time). 5. `python tools/eax_listen.py restore` when done.
6. Tell the coordinator the letter you prefer and "less / more" of anything; that table becomes the shipped default. If a variant is silent or the game crashes on one: send `dsoal.log` (set `DSOAL_LOGFILE`) and the variant letter.
