# Detection warning, distance curve, blending in, jungle camo (2026-12-18)

Owner 2026-12-17:
- "I should get some warning as I'm being detected with the suspicion meter, not just have it be instant. Would love to
  fine tune the detection speed based on distances, put together a series of gifs for a first pass."
- "For the setup mission, it would be interesting if as you're disguised as a patient you can reduce your suspicion
  detection speed by standing next to another patient and 'blending in'."
- "while in the jungle suit you should be able to blend into the foliage a bit ... standing right up against a tree and
  staying perfectly still or crouching in some leaves ... But only if you aren't making much movement."

Code: `plugins/c47menu/src/spotting.rs` (new), small hooks in `suspicion.rs` rate() and `meter.rs` sus_draw(); ini
section **scripts\c47menu.ini [Spotting]** (written by `tools/build_mod.py`, read at game start, needs [Menu]
Suspicion=1; works whether or not [Detection] Enabled is on).

## 1. What was instant, and what it does now
| case | before | now ([Spotting] Enabled=1) |
|---|---|---|
| Jungle suit in front of a C4 soldier (C4_1 rr_jungle_hostile, C4_2 / C4_3 stock) | the meter had no grounds for a non-peer outfit, so the stock ObjectVisible went through at once: attack in the frame he saw 47 | the meter fills along the curve (reason R_SUIT = 6); the attack comes when it is full |
| Gun out (any outfit) | within [Detection] WeaponCm (Normal 5 m) INSTANT; beyond it "no reason", so the stock event passed at once and Guard.sdl attacked an armed 47 at once anyway | curve x ArmedPercent (150) at any distance |
| Dragging a body / seen beside one | INSTANT | curve x BodyPercent (250) |
| Trespass / hostile zone, 60-70 degrees off his facing | rate 0 there (ConeEdgeDeg 60 < the engine's 70), so the event went through at once (detection-tuning.md finding 4.1) | the PeripheryPercent factor instead of 0 |
| Closer than InstantCm (150 cm) | | still at once |

Enabled=0 gives back the old gates exactly (test_suspicion_gates "gated" runs that way).

**Bug fixed on the way (suspicion.rs rate()):** the view angle was measured against the reversed watcher vector. tlo[1]
through tlo vfunc 0x1a0 points BEHIND the watcher: 47 put along it at 10 m was seen only by the paired partner facing
the other way, and the plugin put him at 140-165 degrees; with the sign flipped, 47 in front of a soldier is 0-2
degrees and that soldier is the one who sees him (detection_rig probe, C4_1, 2026-12-18). Before, every guard further
than 2 m who faced 47 got the 0 view factor (cone_edge 60) - in trespass zones that meant the stock instant reaction.

## 2. The curve (first pass)
Seconds from first noticed to full (= the attack), Normal, walking, in the middle of his view (ConeFullDeg 30):

| distance | walking | running (x1.7) | sneak walk (x0.7) | crouched (x0.5) | standing still (x0.8) | edge of view (x0.35) |
|---|---|---|---|---|---|---|
| < 1.5 m | at once | at once | at once | at once | at once | at once |
| 2 m | 0.3 | 0.18 | 0.43 | 0.6 | 0.38 | 0.86 |
| 5 m | 0.9 | 0.53 | 1.29 | 1.8 | 1.13 | 2.6 |
| 10 m | 1.8 | 1.06 | 2.57 | 3.6 | 2.25 | 5.1 |
| 20 m | 3.5 | 2.06 | 5.0 | 7.0 | 4.38 | 10.0 |
| 30 m | 6.0 | 3.53 | 8.6 | 12.0 | 7.5 | 17.1 |

Linear in between; past 30 m the 20-30 m slope carries on (capped at 120 s). Easy x0.6 / Professional x1.4 on the rate
([Detection] EasyPercent / ProPercent), alert levels and notoriety multiply as for every rise; jungle camo and blending
in multiply on top. Gun out x1.5, body x2.5 on the rate. A guard who loses sight of 47 keeps his meter 1.5 s, then it
falls 0.15 a second (unchanged).

Feel: close to Blood Money's "seconds at mid range, near-instant up close"; Contracts' only measured numbers are for the
disguise examination (re-contracts-disguise.md section 9: 2.3 s at 1 m, 3.5 s at 2.5 m walking), which is unchanged here.

## 3. Keys ([Spotting], defaults)
| key | default | what |
|---|---|---|
| Enabled | 1 | 0 = the old gates |
| InstantCm | 150 | closer = at once |
| Ms2m / Ms5m / Ms10m / Ms20m / Ms30m | 300 / 900 / 1800 / 3500 / 6000 | ms to fill at that distance (walking, view centre, Normal); never faster further out |
| RunPercent / CrouchPercent / SneakPercent / StillPercent | 170 / 50 / 70 / 80 | x rate (running = faster than [Detection] RunSpeed, still = slower than StillSpeed) |
| PeripheryPercent | 35 | x rate beyond ConeFullDeg (30) off his facing |
| ArmedPercent / BodyPercent / SuitPercent | 150 / 250 / 100 | x rate per reason |
| HostileSuits | Jungle | 47's outfits soldiers attack on sight (name prefixes) |
| SpareWatchers | Tribe,Indian,Jaguar,Pig | watchers who never do (the U'wa, C4_2's natives, the pigs) |
| PatientSuits | Madman,Madchild,MadRun,CIA_Agent_Madman | patient outfits / patient characters (C5_1) |
| PatientWatched | 1 | the staff examine 47 in a patient's clothes |
| PatientStaff | SP_,Police SWAT | who examines (the orderlies SP_*, the porter, the police) |
| BlendCm / BlendPercent | 200 / 30 | another living patient (not running) this close = x30 % on every rise |
| CamoSuits | Jungle | outfits with camo |
| CamoStill / CamoCrouch | 15 / 25 | x rate: still within CamoTreeCm of a tree / crouched within CamoLeafCm of undergrowth |
| CamoTreeCm / CamoLeafCm | 120 / 150 | horizontal distance to the object's origin (trunk foot / ground) |
| CamoFadeMs / CamoSpeed | 1000 / 40 | fades in over this long below this speed (cm/s); faster or a shot = gone at once |
| CamoTrees / CamoLeaves / CamoSkip | see build_mod.py | object name prefixes (C4_1: SmallTree 4248, BigTree 1059, TreeBig 470, Tree 239, ThinTree 53...; Leaves 3980, Fern 796...; TreeTop* skipped) |

## 4. Blending in (C5_1)
- The patients' clothes are the dress "Madman" (hero vfunc 0x504 takes it; the madmen's own character names like
  "Madman - C112 - 1" are not dress names). C5_1's characters: Madman - C104 / C112 / Tv1-4, Madchild, Madchild2,
  MadRunTeaser#0-2 (patients), SP_Portier, SP_North, SP_East, SP_BathRoom (staff; SPGuard extends Guard,
  IsPriorityDress "SWAT" / "Sanitarium"), Police SWAT Team#0-11, Scientist_Assistant, CIA_Agent_Madman.
- Stock: a guard only attacks an armed 47 or one changing / dragging, so a patient-dressed 47 walked anywhere. Now the
  staff run the disguise examination on him (window within 2.7 m, 1.0 / metres a second, rr_recognize: full = attack)
  and a calm patient within 2 m cuts it to 30 %. "BLENDING IN" shows under the suspicion bar.

## 5. Jungle camo (C4)
- spotting.rs scans every object once per level (a new 47 object = a new level) for the CamoTrees / CamoLeaves names
  and takes their world position by vfunc 0x190(&matrix, &pos). C4_1: thousands of each (c47menu_spot[5] / [6]).
- Still (slower than 40 cm/s) within 1.2 m of a tree: x0.15 after 1 s; low - c47menu's crouch (Ctrl) or the stock
  sneak walk (Space) - within 1.5 m of undergrowth: x0.25 (Ctrl needs the crouch clips in the level; the TEST install's
  C4_1 has none, so the test uses the sneak walk). Moving faster or firing (shot.rs SHOT_HERO) drops it at once. "HIDDEN" shows from half way in.

## 6. Tests
- `tools/tests/test_detection_warning.py` (C4_1): jungle suit, 2 / 10 / 20 m in front of a soldier, standing; the
  meter fills first, the attack comes at full; fill (less sight gaps over 0.35 s) within 25 % of the curve at the
  plugin's own distance. 2026-12-18: 2 m 0.27-0.33 s (curve 0.30), 10 m 1.83 s (1.84), 20 m 3.50 s (3.48).
  `--stock` ([Spotting] Enabled=0): the soldier attacks 0.47 s after the teleport with no meter at all (expected FAIL).
- `tools/tests/test_blend_in.py` (C5_1): patient clothes 1.5 m from the porter: rise 0.714 /s alone, 0.217 /s with a
  patient beside him = x0.30.
- `tools/tests/test_foliage_camo.py` (C4_1): 7024 trees / 7378 undergrowth found; still by a tree -> 15 % after 1.0 s
  and HIDDEN drawn; moving -> 100 % in one frame; standing in leaves 100 %, sneak walk in leaves -> 25 %.
- Also run: test_suspicion (normal easy pro needle), test_suspicion_all_levels, test_suspicion_disguise,
  test_suspicion_gates, test_jungle_suit_hostile, test_signatures: all PASS (run_all 2026-12-18).
- `tools/tests/test_suspicion_gates.py` "gated" now sets [Spotting] Enabled=0 (it checks the old WeaponCm gate).

## 7. GIFs (git-ignored)
`python tools/capture_detection_gifs.py [case ...]` -> `tools/test-results/detection_gifs/<case>_detect<meter>s.gif`
(480 px, 10 fps, 0.6-3.5 MB) + `index.md`. First pass, 2026-12-18 (meter = first noticed -> full; full = the attack):

| case | noticed at | spotted at | meter |
|---|---|---|---|
| walk30 (jungle suit, walking at a soldier from 30 m) | 28.1 m | 14.7 m | 10.9 s |
| walk20 | 18.6 m | 15.7 m | 3.3 s |
| walk10 | 7.4 m | 5.9 m | 1.3 s |
| walk5 | 5.2 m | 4.3 m | 0.6 s |
| run20 | 18.7 m | 14.4 m | 2.8 s |
| sneak10 (Space) | 9.2 m | 8.7 m | 2.3 s |
| crouch10 (Ctrl: no crouch clips in the TEST install's C4_1, so a plain walk) | 8.8 m | 7.1 m | 2.0 s |
| tree_still (steps up to a tree ~8 m in front of a soldier, freezes) | 7.8 m | 9.0 m | 9.8 s |
| tree_walk (walks past a tree ~11 m in front of a soldier) | 10.8 m | 9.1 m | 1.6 s |
| patient (C5_1, patient clothes, 1.5 m from the porter, alone) | 1.5 m | 1.5 m | 1.7 s |
| patient_blend (the same, a patient beside him) | 1.5 m | 1.5 m | 4.2 s |

Walking clips vary run to run: the engine's own sight in the jungle comes and goes (foliage, terrain, the soldier's
turning), and sample gaps over 0.35 s count as lost sight (suspicion.rs), so a walk-up fills slower than the standing
curve (walk30 10.9 s from 28 m; one earlier run first saw him at 4.7 m). The standing test (section 6) is the clean
check of the curve.

## 8. Open
- The jungle hides 47 from many spots (foliage BlockSight, terrain): the engine's sight decides when the meter starts.
- C4_1 with jungle_suit_hostile off: soldiers would fill a meter for the jungle suit but not attack at full (set
  HostileSuits= to empty then).
- Tuning: the owner's call after the GIFs / a playtest.
