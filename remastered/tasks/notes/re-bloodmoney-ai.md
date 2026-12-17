# Blood Money guard AI and stealth: how it works, and how to rebuild it in C47 (re-bm-ai, 2026-12-04)

Owner goal: model C47's suspicion redesign on Blood Money (BM). Wanted: suspicion builds slower with an illegal
weapon out, a suspicion bar bottom-left, the patrol-arrow mechanic removed, light/shadow later.

Sources: the unpacked BM exe (`other ioi games/_dumps/bm/HitmanBloodMoney.exe`, image base 0x400000, made by
`tools/re/pe_memdump.py`), ReVa (Ghidra) on it, BM's own data files (`Scenes/HitmanBloodMoney.ZIP`:
difficultysettings.xml, notoriety.xml) and the voice-line folder names in `pc_eng.str`. Addresses are BM VAs.
In-game runs: section 8. Game data and decompiled code stay local (nothing copied here beyond addresses and numbers).

## 0. Short answer
BM has **no single "suspicion" number per guard**. It has four separate mechanisms, and the HUD bar shows only one:
1. **Disguise trust** (ZClothTracker, one global object): every NPC who can see 47 in a disguise has a trust value
   1.0 -> 0.0 that drains while he watches 47 up close and refills slowly when he doesn't. At 0.5 he gets suspicious
   (investigates); at 0 the disguise is **blown for that whole outfit group** and every watcher attacks.
   **This is the bottom-left suspicion bar.**
2. **Instant triggers** in the actor's ObjectVisible handler: seeing 47 armed, dragging a body, changing clothes,
   attacking, in a forbidden zone etc. go straight to an alarm/attack, no meter.
3. **Trespass**: zones are a bitmask per room (eZone1..3B, MegaForbidden); the outfit says which zones it may enter.
   Guards give 3 spoken warnings (FirstWarnings, SecondWarnings, ThirdWarnings) before attacking; MegaForbidden blows
   the disguise at once.
4. **Hearing**: one table of sound events with fixed radii (shots 20-30 m, footsteps, doors, bodies falling...).
On top: **light**. 47's received light is turned into a visibility factor with stance multipliers (section 1.4).

## 1. Perception (numbers from difficultysettings.xml + code)
### 1.1 Difficulty table (DifficultySettings.xml; parser 0x69e780, 4 x 0xa4-byte records, getter 0x69d000)
| Key (struct offset) | Rookie | Normal | Expert | Pro | What reads it |
|---|---|---|---|---|---|
| ActorRelaxedVisionRange (+0x3c) cm | 3000 | 3000 | 3000 | 3000 | msg 0x826 -> actor+0x934 (0x63eac6) |
| ActorRelaxedFOV (+0x40) deg | 120 | 120 | 120 | 120 | actor+0x938 |
| ActorAlertVisionRange (+0x44) cm | 6000 | 6000 | 6000 | 6000 | actor+0x93c |
| ActorAlertFOV (+0x48) deg | 120 | 120 | 120 | 120 | actor+0x940 |
| SeeThroughDisguiseDistance (+0x0c) | 0.5 | 1.0 | 1.8 | 2.0 | ZClothTracker+0x74 (x100 cm full, x500 cm zero) |
| SeeThroughDisguiseSpeed (+0x10) | 0.5 | 1.0 | 1.5 | 2.0 | ZClothTracker+0x6c (drain multiplier) |
| ForgetDisguiseSpeed (+0x14) | 2.0 | 1.0 | 0.8 | 0.5 | ZClothTracker+0x70 (refill multiplier) |
| SmallWeaponVisibleMultiplierGuard (+0x6c) | 1.0 | 1.0 | 2.0 | 2.5 | x 500 cm = range a guard notices a pistol (0x632050) |
| SmallWeaponVisibleMultiplierCivilian (+0x68) | 0.4 | 0.8 | 1.2 | 1.6 | same for civilians |
| RunSuspiciousRange (+0x18) m | 0 | 5 | 10 | 15 | running near an NPC is suspicious within this |
| CheckFootstepsBehindRange (+0x38) m | 2 | 3 | 3.5 | 4 | footstep radius (0x69e410 -> hearing table FootStep) |
| ShotHearingRange (+0x30) m | 20 | 25 | 30 | 30 | hearing table "Shot" |
| ScreamHearingRange (+0x34) m | 7 | 7 | 8 | 10 | "Pain", "Die" |
| FriskIntrusionDecayTime (+0x64) s | 2 | 3 | 4 | 4 | frisk zones (x 1024 ms ticks, 0x63e1e3) |
| StandDownTime (+0x00) s | 20 | 30 | 45 | 60 | how long an alerted guard stays up before returning to routine |
| FollowTrailTime (+0x04) s | 0 | 15 | 25 | 1000 | how long a guard follows 47's trail after losing him |
| HuntTargetTrackTime (+0x08) s | 5 | 5 | 5 | 5 | hunting: keeps tracking 47 this long after losing sight |
| CivilianHideTime / CivilianAttackHMPercentage | 9/0.5 | 6/0.7 | 3/0.75 | 3/0.9 | civilians hide / fight back |
(Hitpoints, accuracy, burst, aim etc. also live here; not stealth.)

### 1.2 Vision
- One visibility manager (seer records at +0x4080, stride 0x128, max 200; fields: +0x0c range, +0x10 cos(FOV/2),
  +0x14 vertical cone, **+0x18 fLightMultiplier**, **+0x1c fSixthSenseRange**; save schema at 0x52f290 names them).
  Setters: range 0x52d700 (clamped 10..10000 cm), FOV 0x52d7a0 (stores cos(FOV x pi/360)).
- Sends 0x808 ObjectVisible / 0x809 ObjectNotVisible to the actor (0x52da30), the same design as C47's EventsBase.
- Relaxed guards: 30 m, 120 deg. Alerted: 60 m, 120 deg. Message 0x825 gives the same ranges with **360 deg**
  (a guard who was told where 47 is sees all round); actor+0x92c decays x0.9998 per frame and below 30 the relaxed
  vision is restored (ZHM3Actor update, 0x63dfa9).
- Weapon visibility (0x632050, called from the actor update when actor+0x9d8 bit 1): a **small/legal** item (knives,
  syringes, tools, class 0..1 or ids 0x26, 0x28-0x2f, 0x33-0x36, 0xbc, 0xc7, 0xc8, 0x138: 0x5ee560) is noticed
  within min(mult x 5 m, 5 m); a **pistol-class concealable gun** within mult x 5 m (Normal guard 5 m, Pro 12.5 m,
  Normal civilian 4 m); **anything bigger within 30 m**. Seen -> actor+0x9d8 bit 2 + message 0x922 to the actor
  ("HitmanHasGun" reaction).

### 1.3 Hearing (table 0x804ff8..0x8051b0: id, name, radius m, flags, priority; patched per difficulty by 0x69e410)
| Event | Radius m | Prio | | Event | Radius m | Prio |
|---|---|---|---|---|---|---|
| Shot | 20 (Shot/HearingRange) | 10 | | BulletImpact | 4 | 5 |
| ShotSilenced | 7 / 3 | 10 | | Alarm_local / Alarm_global | 30 | 10 |
| ShotLowVelAmmo | 10 | 10 | | Explosion | 50 | 10 |
| Pain, Die | 7 (Scream) | 10 | | HelpRequest | 5 | 8 |
| Strangulate, CutThroat | 5 | 10 | | DOOR | 4 | 3 |
| FootStep | 5 (CheckFootstepsBehind) | 1 | | DISTRACTION (coin) | 6 | 3 |
| WeaponDrawn, Weapon_Reload | 3 | 5 / 4 | | Moaning | 3 | 4 |
| HitmanSuspicious | 5 | 4 | | HitmanThreatening | 10 | 4 |
- Surfaces have a noise level (ENoiseLevel: eSuperQuiet / eQuiet / eNoisy / eVeryNoisy / eNoEvents).
- Silencer types: eNotSilent, eSilentUpTo20, eSilentOver20, eSilentLowVelocityAmmo, eSilentWithNoEvent.

### 1.4 Light (yes, BM has it)
- Every character has `m_fLightReceived` (ZLnkObj+0x198, getter vfunc 0x3e4 = 0x501860; save name at 0x50b2d0):
  the light sum at his position.
- **ZHitman3 visibility (0x5f7460, every frame):** L = lerp 10%/frame toward LightReceived (hitman+0x1338).
  V = 1 if L >= 0.4, else L x 2.5, then x0.25 when crouch-sneaking (movement flags 0x180800; **confirmed live, 8.2:
  LCtrl gave 0.578 -> 0.145**), else x0.5 (vfunc 0x3d8) or x0.75 (vfunc 0x5a0) for two other states, capped at 1.
  V is smoothed again (10%/frame, hitman+0x133c) and written x100 to HUD+0x190 as a max.
- Seers also carry fLightMultiplier and fSixthSenseRange (always-seen radius). Level designers set those per seer.
- The light switch mechanic (ZGEOM_LightSwitch, ZGROUP_AffectedByLightSwitch, voice "LightPlay/CanSeeHM,
  CantSeeHM, WarningSequence") switches rooms dark; guards then cannot see 47 there and go to fix the light.

## 2. Suspicion (the disguise meter, ZClothTracker 0x5bd0b0)
Object: one ZClothTracker (vtable near 0x788808, init 0x5bcdb0 copies SeeThrough/Forget/Distance; 0x5bc9a0 sets
two **notoriety multipliers**: +0x7c rate and +0x80 distance: notoriety < 30: 1.0/1.0, 30-39: 1.1, 40-49: 1.15,
50-59: 1.2, 60-69: 1.2/1.1, 70-79: 1.25/1.2, 80-89: 1.25/1.3, 90-100: 1.4/1.5).
Records (+0x60 list): {actor, trust 0..1, template, outfit-group index, flags}. Groups (+0x44): {factor, blown}.
Group factor by 47's outfit class (0x5bce10, hitman+0xfd0 -> +0x70): 0: 0.7, 1: 0.3, 2: 0.1, 3: 0.0, 4: 0.5.

Every 0.1 s (timer +0x68), with step k = 10 x frame dt:
- NPC not watching 47: trust += 0.1 / (Forget x 25) x Forget x k (= +0.004 k), capped at 1.0 (0.5 once his group's
  disguise has been blown).
- NPC watching: rate = notorietyRate x 0.02 x groupFactor; distance d to 47:
  - near = SeeThroughDistance x notorietyDist x 100 cm, far = x 500 cm. Full rate inside near, linear to 0 at far,
    0 beyond (Normal: 1 m -> 5 m; Pro: 2 m -> 10 m).
  - **same outfit as the NPC** (a guard looking at "another guard"): far = 20 m, rate 0.2 (0.4 if he is alerted);
    peers are the ones who see through you.
  - zone MegaForbidden (0x80): rate 100 (instant). Outfit class 4 in a public zone: 0 (can't be suspicious).
  - trust -= rate x SeeThroughSpeed x k.
- HUD: shown% = 100 - trust x 100, raised to 30 if between 0.1 and 30; the bar target (HUD+0x188) is the max over
  all watchers. Also per actor 0x660290(shown%) (looks / voice lines).
- trust crosses 0.5 -> event 2 (suspicious: go and look, "Visuals/Suspicious").
- trust reaches 0 -> the group is blown: every watcher in that group gets trust 0 and event 5 (attack), the
  "recognised" stat (0x9b2614) +1.

## 3. The HUD bar (ZHM3 OSD at GameData+0xa4c; constructor 0x65f6c0)
- 0x65f8d0 (every frame): target +0x188 decays x0.998 per frame; the shown value +0x18c rises by 1 per frame toward
  the target and falls 0.5 per frame. Colour of the tricolor bar (texture ui_health_stealth_bars#tricolor_bar_01):
  **<= 50 green, 50-75 yellow, > 75 red**. Bottom-left, under the health bar.
- 0x65fa60: a second value +0x190 (x0.99 per frame decay, shown +0x194 moves 2 per frame) fed by 47's light
  visibility (0x5f7460) and forced to 100 by any actor that has 47 in sight (ObjectVisible handler 0x638670 sets
  actor+0xa3e bit 0x10 "sees 47").
- So BM's meter answers "how close is someone to seeing through me"; it does not show trespass or weapon reactions
  (those are instant, spoken warnings instead).

## 4. Disguises and zones
- Rooms carry a SecurityZone (ZGEOM_SecurityZone, 0x5bacb0) or ZoneControl; 47's zone = hitman+0x12d4 (override
  +0x12d8), refreshed when he moves > 50 cm (0x5f4420). Zone bits: 1, 2, 2A, 2B, 3, 3A, 3B, 0x80 MegaForbidden.
- Allowed = outfit->vfunc 0x250(zone) (+ level check 0x6ac1d0) -> hitman+0x12dc. Zone 0 is always allowed.
- Who sees through: NPCs in the **same outfit group** (2.1: 20 m, faster), everyone else only up close
  (1-5 m on Normal). Outfit class sets the base rate (0.7 .. 0). Notoriety speeds both up.
- Frisk points (ZFriskBox, eFriskOp_TakeWeapons / DefendAreaNormal / DefendAreaAggressive / Attack,
  voice: AddressHitman, ArmedIntruder, ConfiscateWeapon, HMRunsThrough, HMWontStandStillSequence, AllSet): a guard
  stops 47 at a checkpoint; a metal detector finds guns; running past or refusing to stand still escalates.

## 5. Bodies, witnesses, notoriety
- Interest levels (eInterestLevel): Neutral < Interesting < Strange < Suspicious (< Threatening). Voice folders:
  Interesting = SeeBody, SeeBlood, BodyMoved, BodyLostClothes, FindWeapon, HMNearBody; Suspicious = FindCorpse,
  HMPickLock, HMSneakBy, HMWindowWall; Threatening = HMHasGun, HMTargeted, HitmanAttacking, ClotheSwap, DragBody.
- Guard extras: BodyBaggin, GuardFindBrokenCamera, GuardFindSuitcase, HMStealsItem; RunForBackup; StandDowns.
- notoriety.xml: CaughtOnTape 20 (undisguised) / 10 (disguised); witnesses 10, 5, 3, 2, then 2 each;
  max witnesses 15 / 20 / 25 (Normal / Expert / Pro); bribes -15 / -40, new identity -100.
- Notoriety (0..100, GameData+0x6664 x 0x16f0 + 0xad8) multiplies disguise drain (2.) and NPC recognition.

## 6. Guard behaviours (from code + voice taxonomy)
Investigate (event 2, "Suspicious") -> search / follow trail (FollowTrailTime) -> hunt (HuntTargetTrackTime 5 s after
losing sight, vision 60 m) -> stand down after StandDownTime (30 s Normal) with a StandDowns line, back to routine.
Call for help: HelpRequest sound (5 m) and RunForBackup; alarms 30 m. Frisk as above. Combat: accuracy/burst per
difficulty.

## 6b. Rates in seconds (BM runs its logic at 30 fps: frame dt read live = 0.0332 s, section 8)
BM's ClothTracker steps are frame-rate dependent (k = 10 x frame dt, applied every 0.1 s), so at 30 fps k = 0.33
and there are 10 ticks a second:
- **Drain**, watcher within the near distance, outfit class 0 (factor 0.7), notoriety < 30, Normal:
  0.02 x 0.7 x 1.0 x 0.33 x 10 = **0.047 / s -> 0.5 (investigate) after ~11 s, 0 (blown) after ~21 s**.
  Pro (speed 2, near 2 m): ~0.093 / s, blown after ~11 s. Peers (same outfit, rate 0.2): 0.2 x 0.33 x 10 =
  0.66 / s -> blown in ~1.5 s up close, ~3 s at 10 m (linear falloff to 0 at 20 m).
- **Refill** when nobody looks: 0.004 x 0.33 x 10 = 0.013 / s (Normal; x2 Rookie, x0.5 Pro): BM forgets slowly.
- **HUD bar**: rises 1 point per frame (30 %/s), falls 0.5 per frame (15 %/s); its target decays x0.998 per frame
  (half-life ~11.5 s).
- **Light**: 10 % per frame smoothing = ~0.3 s time constant.

## 7. C47 today and the port plan
### 7.1 What C47 has (plugins/c47menu, see tasks/notes/detection-tuning.md, noise.md, alert.md, notoriety.md)
| Mechanism | BM | C47 now |
|---|---|---|
| Vision cone / range | 120 deg, 30 m relaxed / 60 m alert, sixth-sense radius per seer | 140 x 90 deg, SetVisRange per script (30 / 50 m Guard.sdl), always-seen 2 m (detection.rs) |
| Light | 47's light received x2.5 (cap 1) x stance, smoothed; HUD value | none (light meter is the owner's future idea; re-lighting.md has the CalcLight source) |
| Suspicion | per-NPC disguise trust 1 -> 0, only for disguise; instant reactions for the rest | per-watcher s 0 -> 1 for everything (suspicion.rs): base x distance x view x stance x action x zone x disguise x difficulty |
| Weapon out | instant "HMHasGun", but only inside a range: pistol 5 m (Normal guard), 12.5 m (Pro), big guns 30 m, legal tools never | action factor Armed 250 % (feels instant: FIXES 2643) |
| Trespass | 3 spoken warnings, then attack; MegaForbidden = blown at once; not in the HUD bar | zone factor in the meter + rr_trespass warnings / escorts |
| Disguise | trust drains up close (1-5 m Normal), peers see through at 20 m, notoriety speeds it, group blown at 0 | Disguise factor 25 %, alert levels (alert.rs) with spot ranges |
| HUD | bottom-left tricolor bar (green / yellow / red at 50 / 75), max over watchers, smooth | top-centre half disc with a needle pointing at the top watcher (meter.rs); owner wants it gone (FIXES 2624) |
| Hearing | table of radii (FootStep 3 m Normal, shot 25 m, silenced 7 m, door 4 m, coin 6 m, scream 7 m) | [Noise]: FootWalk 6 m, FootRun 15 m, FootSneak 1.5 m, FootCrouch 1 m, strangle / silent shot 7 m |
| Patrol check-in | none | patrol_checkin (patrol.rs), owner wants it removed (FIXES 2624) |

### 7.2 Port plan (owner's items first; everything in c47menu, ini-tunable, no engine hooks beyond what exists)
1. **Bottom-left bar instead of the needle disc** (meter.rs, FIXES 2624): draw a horizontal bar under/next to the
   rating circle (rating.rs is bottom-left). Value = max watcher s x 100 (as today), but shown BM-style: the drawn
   value chases the target at +30 %/s up and -15 %/s down; colour green <= 50, yellow <= 75, red > 75; full = spotted
   (keep today's flash). Drop the needle and the top-centre position. Keep the reason glyph as a small icon at the
   bar's left end = the owner's "warning icon while doing something suspicious" (FIXES 2623).
   ini: [Meter] BarX/BarY/BarW percent, RiseRate 30, FallRate 15, Yellow 50, Red 75.
2. **Weapon out builds slower** (FIXES 2643): copy BM's range gate instead of a big factor:
   - small guns count only within ArmedRangeCm (Normal 500, Easy 400, Pro 1250 = BM's x500 cm multipliers);
     big guns (rifles, shotguns, SMGs) within 3000; melee / tools / syringe never count as "armed" in public.
   - inside the range: Armed = 150 % (owner asked 120-150), plus ArmedGraceMs 600 before it counts.
   suspicion.rs already knows the held item (R_WEAPON); add the class test there.
3. **Remove the patrol mechanic**: `patrol_checkin` default no and its toast gone (patrol.rs stays for later).
4. **Disguise detection follows CONTRACTS, not BM** (owner decision 2026-12-04; Contracts RE in
   tasks/notes/re-contracts-disguise.md). Where the two differ and what C47 takes:
   | | Blood Money (ZClothTracker, section 2) | Contracts (evaluator 0x51c930) | C47 takes |
   |---|---|---|---|
   | What starts it | a ClothTracker record with its "watching" flag (record +0xd bit 0), set by the NPC's ObjectVisible handler as soon as he sees 47 (traced + live, 8.1) | the NPC is "examining" 47 and the dress counts as good for him (quality > 0.9) | Contracts: proximity while the NPC looks at 47 |
   | Distance | full rate inside SeeThroughDistance x 1 m, 0 beyond x 5 m (Normal 1 -> 5 m); same-outfit NPCs 20 m | rate x R / distance, R = 600 cm per NPC (script-set) | Contracts' R / distance curve, R per difficulty |
   | Speed | ~11 s to "suspicious", ~21 s to blown (Normal, close) | slower than H2, run x4 | Contracts' numbers (re-contracts session tunes them) |
   | Running | no effect on the trust value (RunSuspiciousRange is a separate reaction) | x4 recognition speed, +6 m to every band | Contracts' x4 |
   | Decay | slow refill (0.013 / s) | none: progress resets to 0 on each new examination | Contracts (reset), or a short decay if it feels harsh |
   | Two thresholds | 0.5 investigate, 0 blown | one: Recognized at 1.0 (other hints: TooClose, ExamineHitman...) | BM's two stages on top: half-way = the "looking closely" line (RRAlertDoubt), full = spotted |
   | Group effect | blown for every NPC in that outfit group, cap 0.5 afterwards | per NPC | BM's group blow-up (good consequence, cheap) |
   | Notoriety | x1.0 .. x1.4 rate, x1.0 .. x1.5 distance | none | optional, via notoriety.rs |
   | HUD | bottom-left bar = max over watchers | no meter | BM's bar, fed by the Contracts progress |
   **Owner's play memory vs the game (settled, 8.1):** the owner remembers BM guards never seeing through a disguise
   from proximity, only on illegal actions. In the running game, an NPC who merely sees a disguised 47 at 1.5 m starts
   watching and his trust drains (0.027 / s, ~18 s to the half-way "suspicious" mark): proximity alone is enough.
   It is easy to miss in play because it is slow, works only within ~5 m on Normal, refills when 47 walks away, and
   does nothing at all in 47's own suit in public areas. The same-outfit 20 m branch never fired in M01. This
   matches the owner's choice anyway: Contracts-style proximity, slower than H2 - BM is in the same family.
5. **From BM for everything else**: the bottom-left bar (step 1), the armed range gate (step 2), instant triggers for
   illegal acts (step 7), trespass as 3 spoken warnings then attack (C47's rr_trespass already does this), body
   discovery / investigate / stand-down timings (StandDownTime 30 s, FollowTrailTime 15 s, HuntTargetTrackTime 5 s on
   Normal), hearing (step 6), light later (step 7b).
6. **Hearing** ([Noise], numbers only): FootWalk 300 (BM 3 m), FootRun 1000 (BM: running is suspicious within
   RunSuspiciousRange 5 m Normal / 10 m Expert / 15 m Pro), FootSneak 150, FootCrouch 100, ShotHeard 2500,
   Silenced 700, Door 400, Coin 600, Scream 700.
7b. **Light (later, owner's future idea)**: V = min(1, 2.5 x light at 47) x stance (crouch-sneak 0.25 as measured in BM; two other
   states 0.5 / 0.75), smoothed ~0.3 s; multiply every watcher's rise rate (and optionally VisRange) by V; draw V as a small light
   meter next to the bar. Light at 47 = the CPU vertex-light sum (re-lighting.md: CalcLight, geom vfunc 0x38c).
7. **Keep** C47's instant reactions where BM has them too (armed in a hostile zone, dragging a body, changing clothes,
   attacking): BM never meters those either.
Start numbers are BM's Normal row; Easy = Rookie, Professional = Pro.

## 8. In-game checks (honest status)
Done:
- `tools/re/bm_repl.py` (+ `bmlib.py`, `bm_dbg.py`, `bm_d3d9_probe.py`): starts the HBM-test copy on the hidden
  desktop "BMTests" in a kill-on-close job (Steam env like h2_repl). Found and worked around two blockers:
  1. on a hidden desktop **Direct3DCreate9 cannot make any device** (D3DERR_NOTAVAILABLE for HAL / REF / SW), so BM
     asserted (int3, exit 0x80000003). Direct3DCreate9Ex's object can (probe). The driver redirects Direct3DCreate9
     inside the game process to Direct3DCreate9Ex.
  2. such a device refuses D3DPOOL_MANAGED (INVALIDCALL) -> BM crashed in its texture upload (0x48ccb7). The driver
     parks the game thread at CreateDevice and points the device's 5 resource creators at stubs that turn MANAGED into
     DEFAULT + DYNAMIC. After that **M01 loads**: GameData, ZHitman3 and the HUD object exist and the game clock runs
     (frame dt read live: 0.0332 s = BM's 30 fps logic rate, used in 6b).
- A vectored-exception logger in the game (BM_CRASHLOG=1) prints each assert / AV with its address.
- **Rendering fixed (2026-12-05 window):** two more causes:
  3. the device reported itself occluded/lost (TestCooperativeLevel / Present) on a desktop nobody sees, so BM never
     drew; device slot 3 now returns D3D_OK, and the swap-chain Present wrapper (bmlib) reports D3D_OK.
  4. my own remote GetSwapChain at start-up left an extra reference, so the device could not Reset: BM re-inited its
     renderer (assert 0x488403) and unloaded the level. Removed; bmlib takes BM's swap chain from ZRenderWintelD3D
     (vtable 0x7628ec) +0x16a0 instead (BM renders into that swap chain, not the device's implicit one).
  Now M01 runs at ~27 fps on the hidden desktop and `bm.shot(name)` saves PNGs (J:\GameDev\HBM-shots, local only).
  Colours are wrong (green/blue tint: side effect of the MANAGED -> DEFAULT+DYNAMIC remap), geometry and HUD are right.
- Helpers in bmlib: `wpos` / `teleport` (geom chain: local pos +0x24, parent +0x50), `cloth_records` /
  `cloth_groups` (ZClothTracker vtable 0x7887cc), `find_objects(vtable)`; NPCs = vtable 0x795334, class at +0x900.

### 8.1 Live results (M01, started directly so difficulty index 0 = Rookie)
1. **Difficulty data reaches the tracker as decoded:** ZClothTracker +0x6c/+0x70/+0x74 = 0.5 / 2.0 / 0.5 (Rookie
   SeeThroughSpeed / Forget / Distance), notoriety 0 -> multipliers 1.0 / 1.0. 47's suit = outfit class 4, its
   group factor 0.5 (as 0x5bce10). For the test I wrote the Normal row (1 / 1 / 1) into the tracker.
2. **What switches a record to "watching" (settles the owner's question):** the NPC's ObjectVisible handler
   (0x638670 -> 0x5ebc00 -> 0x5bd010) adds the record (trust 1.0, flags |= 1) as soon as that NPC sees 47;
   ObjectNotVisible (0x638980 -> 0x5bcb80) clears the bit, and a record back at full trust is dropped. **No illegal
   act is needed.** Live: with 47 1.5 m on one side of a guard the record appeared and the guard's "sees 47" bit
   (actor+0xa3e 0x10) was set; on the other side (behind him) neither.
   - In **47's own suit in a public zone** the record's rate is 0 (class 4 + zone 1 rule): trust stayed 1.0 and the
     bar stayed empty for 12 s at 1 m (screens prox_t1 / prox_t11).
   - With the outfit marked as a **disguise class** (47's outfit +0x70 written 0 -> 4 afterwards), 1.5 m, Normal
     numbers: trust 1.000 -> 0.976 (1 s) -> 0.787 (8 s) -> 0.506 (18.6 s) -> 0.425 (21.7 s game time) =
     **0.027 / s** (the code-based estimate 6b gives 0.029 / s for factor 0.5 at 1.5 m). Screens disg_t8 / disg_t21.
   - Caveat: the group factor stayed 0.5 (the suit's group); a real disguise gets 0.7 / 0.3 / 0.1 / 0 by its class.
   - **Same-outfit peers:** the 20 m / x14 branch compares NPC+0x944 with 47's outfit; +0x944 was 0 for all 71 NPCs
     in M01, so that branch did not fire there. Not tested with 47 really dressed as a guard.
   So the owner's memory ("BM guards never see through from proximity") does not match this code: a disguised 47
   watched up close loses trust from proximity alone, just slowly (tens of seconds) and only within ~5 m on Normal.
3. **HUD bar:** the "!" bar is the vertical bar right of the health bar (bottom-left). During the drain: target
   (HUD+0x188) 29.9 while trust > 0.7 (the 30 floor), then 100 - trust x 100 (33.0, 36.0 ... 57.3); the shown value
   (+0x18c) followed within ~1 point; colour turned yellow above 50 (disg_t21).
4. **Light:** sampled at 12 spots: outdoors / lit rooms L = 0.6 .. 1.0 -> visibility 1.0; wine cellar L = 0.23 ->
   0.58 after settling (2.5 x L), L = 0.31 -> 0.77. Screens light_dark / light_lit.
5. (see 8.2 for the input-driven checks: armed range, crouch, real disguise)

### 8.2 Input-driven checks (2026-12-05, later runs)
**Input without touching real devices:** `bmlib.KeyEvents` wraps the game's own dinput8 keyboard GetDeviceData
(device vtable dinput8+0x265a0, slot 10; BM's keyboard poll 0x44fa50 reads BUFFERED 20-byte events) and feeds queued
DIK events in this one process. Holding W walked 47 3.1 m in 2 s. Bindings (from the exe): W/A/S/D move, LShift run,
LCtrl crouch-sneak, 2 pistols, Space pick up (clothes), E use, X fire 2. `bmlib.remote_async(GIVE_ALL)` runs the
cheat menu's GiveAll (0x65ad50) on its own game thread (it waits on the main loop: calling it on the main thread or
with the game suspended froze it). Test helpers: tools/re/bm_tests_lib.py.
1. **Armed range gate (pistol, Rookie/Normal guard multiplier 1.0):** 47 held a Desert Eagle on the clear courtyard
   line in front of the door guard, re-placed every second:
   | distance | guard sees 47 | actor+0x9d8 | HUD bar |
   |---|---|---|---|
   | 10 m | yes | 0x01 | ~10 |
   | 6 m | yes | 0x01 | ~10 |
   | 4 m | yes | **0x02** (weapon seen) | 63 -> 99.5 within 2 s |
   | 2.5 m | yes | 0x22 | 99.5, guard aims at 47 (r4_line_250) |
   The threshold sits between 4 and 6 m = SmallWeaponVisibleMultiplierGuard 1.0 x 500 cm. The bar jumps through its
   second input (OSD +0x164 -> shown +0x18c), not through the disguise target +0x188 (which stayed 0).
2. **Crouch and light** (fresh run, nobody alerted): lit spot L = 1.0: visibility 1.0 standing and crouched.
   Cellar L = 0.231: standing 0.578, **crouched (LCtrl) 0.145 = x0.25** (cr_dark). So crouch-sneak is BM's x0.25
   branch (movement flags 0x180800), not x0.5 as guessed in 1.4; and stance only matters below light 0.4.
3. **Real disguise** (no memory edits to the outfit): 47 put on the level's "Suit Guard" outfit (cloth bundle at
   2275, 48, 1132, Space). Outfit class 1 -> new disguise group with factor **0.3** (as 0x5bce10).
   - **Seen while changing = instant recognition.** The first try was near 4 guards: within ~5 s the bar jumped to
     100 and three new watcher records appeared with trust already 0 (0x5bcc00 writes 1e-6: "recognised"), then the
     guards shot 47. This is BM's illegal-action path: what an NPC SEES 47 do (change clothes, drag a body, draw a
     gun close) makes him know 47 at once; proximity is a separate, slow timer.
   - Changing unseen (the 7 NPCs near the bundle moved away for 10 s) gave a clean disguise: no records, bar 0.
   - **Same outfit as 47, standing still, 1.5 m** (the hat guard at the courtyard door): trust 1.0 -> 0.74 in 15 s
     = **0.0175 / s** (code estimate for factor 0.3 at 1.5 m: 0.017 / s). Bar 29.9 (the 30 floor) -> rising.
   - **Same guard, 47 running** (LShift+W held, re-placed each second, screen same_outfit_run): 0.592 -> 0.417 in
     11 s = **0.016 / s: running does not speed the drain.** The guard did set flag 0x08 (actor+0x9d8) after ~7 s,
     a separate "suspicious movement" flag (RunSuspiciousRange path), not part of the trust value.
   - **Different outfit (a class-0 worker), still, 1.5 m:** 1.0 -> 0.932 in ~4.5 s (~0.016 / s) until he looked
     away (watching bit off), then it refilled. Meanwhile the door guard's trust refilled 0.428 -> 0.575 in 11 s =
     **0.0134 / s** (code: 0.013 / s).
   - No same-outfit special case fired: NPC+0x944 stays 0 for all 71 NPCs even with 47 in their outfit, and the
     same-outfit guard drained at the plain class rate. BM's per-NPC "disguise template" (actor vfunc 0x6d4, flag 2)
     was absent for every watcher seen.
   **Conclusion for the owner's claim:** BM does see through a disguise from proximity alone, but very slowly
   (~30 s of standing 1.5 m in front of someone before the half-way "suspicious" mark with a class-1 outfit) and
   the same for same-outfit and other NPCs; the fast reactions players remember are the instant path triggered by
   illegal acts witnessed. Running does not speed the trust drain in BM (Contracts: x4).
Everything else in sections 1-6 is from code + data files, cross-checked between the decompile, ReVa and the binary.

### 8.3 What NPCs read off 47: the behaviour flag word (0x5f7580, every frame -> hitman+0xb7c / +0xb80)
Every ObjectVisible an NPC gets for 47 copies these two words into the event (0x638670: puVar3[1] / [2]); his
reactions (instant triggers, warnings, the guard's own flags) come from them. Bits of the first word (always
0x10000000 set):
| bit | set when | live |
|---|---|---|
| 0x8000000 | **trespassing**: 47's outfit not allowed in his current zone (hitman+0x12dc == 0), or a keyed area mismatch (+0x12e0 / +0x12e4) | most of M01's guarded estate is eZone3 (0x10), not allowed in 47's suit |
| 0x20000 | **running** (vfunc 0x3d4) | guard set actor+0x9d8 bit 0x08 after ~7 s of 47 running near him (8.2) |
| 0x10000 | crouch-sneak (movement flags 0x180800, not in states 0x1e01f) | same branch as light x0.25 |
| 0x800000 | another stance (vfunc 0x3d8; light x0.5) | |
| 0x40000 | doing a special action (states 0x0a, 0x0b, 0x0f, 0x11, 0x12, or +0x1033) | e.g. lock-picking / climbing (I) |
| 0x80000 | +0x1050 non-zero (carrying / dragging, I) | |
| 0x4000000, 0x100000, 0x400000, 0x2000000, 0x1000, 0x2000 | further states (movement bit 11, +0x1038, +0x102c, 0x5f6680 false, ...) | not mapped |
| 0x1000000 | anything in the second word's 0xb3000000 mask (held weapon / item states) | |
**For C47** this is the clean way to build the "illegal action" list: one bitfield of what 47 is doing, evaluated
once per frame, that every watcher reads when he sees 47.

### 8.4 Hearing, bodies, trespass (live where possible; difficulty Rookie because the level was started directly)
- **Gunshot, unsilenced, guard facing away** (one fresh guard per distance, one shot each):
  10 m: turned to 47 (45 deg -> 1 deg off), walked 5.4 m toward him, saw him; 15 m: moved 3.9 m but did not turn to
  47; 20 m and 30 m: no reaction. Fits Rookie ShotHearingRange 20 m (Normal 25, Expert / Pro 30). Silenced shots not
  tested live (no silencer fitted); code: ShotSilenced 7 m / 3 m entries, eSilent* types.
- **Footsteps behind a guard** (walk / run at 1.5 m and 3 m): inconclusive, because the test re-placed 47 every 0.5 s
  and so fought his walk animation. No guard turned to 47; one guard (walk, 1.5 m) moved 4.2 m away. Code: FootStep
  radius = CheckFootstepsBehindRange (2 / 3 / 3.5 / 4 m by difficulty) x the surface noise level (ENoiseLevel).
- **Bodies (code / data):** a body is a visible object type for the visibility manager; seeing it gives the voice
  classes SeeBody / BodyMoved / BodyLostClothes / HMNearBody (Interesting) and FindCorpse (Suspicious), guards run
  for backup (RunForBackup) and bag bodies (BodyBaggin). Stats Stat_BodiesFound / Stat_BodiesHidden /
  Stat_Witnesses / Stat_CoverBlown feed the end-of-mission rating 0x6cfe80 (each count clamped at 33, weighted
  through the curve at 0x7afcf8). Notoriety from notoriety.xml: witnesses 10, 5, 3, 2, 2 ... (counted up to 15 /
  20 / 25 by difficulty), caught on tape 20 / 10. Not tested live (needs a kill + a guard walking onto the body).
- **Trespass:** zones per room (section 4); the warnings themselves (voice Trespassing/FirstWarnings,
  SecondWarnings, ThirdWarnings) are driven by the 0x8000000 bit above. Their timers were not found in this pass,
  and not measured live (BM has no on-screen text for them; the probe can't hear voices). Open item.

## 9. Verdict
BM's stealth is more forgiving and more legible than C47's current meter mostly because (a) only disguise trust is
metered and it is slow (tens of seconds), (b) weapons and running only matter inside short ranges, (c) the HUD is a
smooth bottom-left bar, not a pointer. C47 can copy (a)-(c) with the numbers above inside c47menu without new engine
hooks; light needs the CalcLight work first. Highest value for the owner's list: 7.2 steps 1-3 (small), then 4 (Contracts-style disguise, with BM's two stages, group blow-up and bar on top).


## 10. Handoff (2026-12-05)
How to run: `python tools/re/bm_repl.py serve --scene M01\M01_main.gms` (env BM_CRASHLOG=1 to log asserts), then
`python tools/re/bm_repl.py run "<code>"`. In the run code: `import bmlib; bm = bmlib.BM(p)`; `bm.shot(name)` (PNG in
J:\GameDev\HBM-shots); `ke = bmlib.KeyEvents(bm)` (down / up / tap / send with DIK names); `ms = bmlib.Mouse(bm)`
(move dx, dy / click); `bmlib.remote_async(bm, bmlib.GIVE_ALL)`; `bmlib.teleport / wpos / cloth_records /
cloth_groups`; tools/re/bm_tests_lib.py (exec it) has place / behind / face / hold_at / drain / find_side. Started
directly, the level runs at difficulty index 0 (Rookie): write the Normal row into ZClothTracker +0x6c (1,1,1) if
needed. Colours are wrong on the hidden desktop (texture-pool workaround); geometry and HUD are right. Changing
clothes near NPCs = instant recognition: move them away first (8.2). One game at a time; QUIT=1 ends it.

**Proven live:** D3D9 on a hidden desktop (Ex redirect, pool remap, coop/Present OK); ClothTracker numbers per
difficulty; watching set by sight alone; disguise drain from proximity (real outfit, same and different outfit,
0.016-0.0175 / s at 1.5 m, class factor 0.3) and refill 0.0134 / s; running does not change it; instant recognition
when seen changing clothes; HUD bar (30 floor, colours); light x2.5 and crouch-sneak x0.25 below light 0.4; pistol
noticed between 4 and 6 m (Rookie/Normal guard); unsilenced shot heard at 10 m, not at 20 / 30 m (Rookie); blood
decals: wall + floor pair per hit, 32-ring.

**Code-only:** vision ranges / FOV, hearing table radii, notoriety multipliers, zones / allowed check, behaviour flag
bits other than trespass / run / crouch, body discovery and rating, decal saving, blood pools, frisking.

**Open, with the next step:**
1. Trespass warning timers: find the reader of hitman flag 0x8000000 in the NPC reaction code (search the actor
   ObjectVisible / update functions near 0x638670 / 0x63da70 for `& 0x8000000`), then time it live by logging the
   guard's flags while 47 stands in an eZone3 spot in his suit.
2. Silenced shot: GiveAll gives silenced weapons? check the inventory list (Stat_Custom*Silenced; weapon upgrade
   flags), equip one, repeat 8.4's behind-the-guard shot at 5 / 10 m.
3. Footsteps: do not re-teleport; place 47 once behind a standing guard facing the same way and hold W (walk) or
   LShift+W for 2 s, then read whether the guard turned.
4. Body discovery: kill a guard out of sight (6 m pistol shot from behind), then teleport another guard's patrol
   point near the body or wait; log the finder's flags and the Stat_BodiesFound counter.

## 11. Round 2 (2026-12-05): trespass, hearing, bodies, sedation (live on the hidden desktop + code)
**Test setup** (tools/re/bm_tests_r2.py + bm_tests_r2_init.py, exec'd in bm_repl; screens in J:\GameDev\HBM-shots, local).
Level started directly = difficulty Rookie. Cheat table built in 0x65bb00 ({name, target}): GiveAll 0x65ad50,
InfClip 0x99a928, **God mode = byte 0x99b344** (set to 1 so alerted guards can't end a run), Invisible 0x99b840,
Show enemy vision 0x99b848. Keys: `1` cycles close-combat items (fibre wire, sedative, poison syringe, extinguisher
...), `2` cycles pistols, right mouse holsters. Held item = hitman+0x834; any object's name = geom(obj+4)+0x6c.
Weapon templates (ZHM3ItemTemplateWeapon vtable 0x798f54, custom 0x79930c): **+0x19c = ESilencerType**, read live:
0 on every normal gun, **3** on Gun_Mauser_01 and Rifle_Airrifle_Tranquilizer_01, **4** on Gun_HKusp_Silenced_01 and
Gun_PropMauser_01. Tests write this field on the held Desert Eagle's template for one shot (restored after).
Lessons: alerts spread between guards and a gun seen once keeps the HUD at 100, so each topic needs a fresh game;
47's logical heading follows the camera only while he moves (the node bmtests `face()` writes is visual only), so
mouse aiming from a standstill is unreliable; NPCs can't be moved with `bmlib.teleport` (their node is rewritten).

### 11.1 Hearing (live)
Shots: standing guard facing away, 47 behind him at d with the gun pointed away, one shot, then 47 held 30 m up
(out of sight) so only the sound can explain a reaction; no-shot control first. Ammo counter checked (every click fired).
| shot | distance | guard reaction |
|---|---|---|
| silencer 4 (HKusp silenced) | 5 m | turned to the shot spot within 1 s (two games; control: nothing in 6 s); did not walk; 9d8 bit 0x01 |
| silencer 4 | 10 m | nothing in 7 s |
| silencer 3 (Mauser / tranquilliser rifle) | 2.4 m, 5.8 m | nothing (one late turn at 7 s at 5.8 m, likely routine) |
| loud | 10 m | turned after 3 s, walked to 0.8 m from the shot spot in 6 s (investigates) |
| loud (round 1, 8.4) | 15 m partly, 20 / 30 m none | |

Code: hearing records {id, name, radius m, flags, priority} from 0x80500c: id 1 Shot 20 m (ShotHearingRange per
difficulty, 0x69e410), id 2 ShotSilenced 7 m, id 3 ShotSilenced 3 m. Silencer 4 fits the 7 m entry; silencer 3
was not heard even at 2.4 m (quietest class: low-velocity / no-event). Which enum name (eNotSilent,
eSilentLowVelocityAmmo, eSilentUpTo20, eSilentOver20, eSilentWithNoEvent) each number is was not proven.

Footsteps (47 placed once 1.5-5 m behind a standing guard, facing away, unarmed, key held 2 s, no re-teleporting):
| movement | from | result |
|---|---|---|
| standing (control) | 1.5 m | nothing |
| crouch-sneak (LCtrl+W) | 1.5 m | nothing |
| walk | 1.5 m | guard A turned ~80 deg; guard B set 9d8 bit 0x20 for ~2 s without turning |
| run (LShift+W) | 1.5 m | guard A turned fully to 47 (9d8 0x20); guard B nothing |
| walk 3 m, run 3 / 5 m | | nothing clear (one guard was patrolling) |

So footsteps carry ~2 m at Rookie and depend on the floor (code: CheckFootstepsBehindRange 2 / 3 / 3.5 / 4 m by
difficulty x the surface's ENoiseLevel); sneaking is silent. Guard byte +0x9d8 bit 0x20 = "heard something".

### 11.2 Trespass (live)
Clean run: courtyard-stairs guard, 47 in zone 0x10 (not allowed in the suit), unarmed and still, 4 m in front of
him. 47's behaviour word (hitman+0xb7c) = 0x18000000 throughout (trespass bit 0x8000000). Guard fields logged every
0.5 s (whole actor diffed); screens r2_tres_5s / 15s / 30s / 44s.
| time | what the guard does |
|---|---|
| 0-2 s | turns to 47, walks up to 2 m, byte 9d8 = 0x20 |
| 1.0 s, 12.0 s, 24.7 s | **three warnings**: +0x208 (voice / gesture id), +0xad0 (face expression c <-> e = talking, setter 0x636090) and +0xb0c (float time stamp) change together |
| 14 / 22.7 / 24.7 s | alert level +0x92c 60 -> 70 -> 80 -> 100 |
| 24.7-27.2 s | +0x8f4 ramps 0 -> 0.9 (weapon raise), guard steps back to 3.2 m |
| ~27 s | opens fire; a second guard joins (r2_tres_30s) |

HUD bar: 30 floor, shown 60 (yellow) during the warnings, red 100 at 26 s. **BM trespass = notice ~2 s, three warnings
~12 s apart, attack ~2.5 s after the third.**
Other runs: a guard whose spot is zone 0x40 went to alert 100 within 1 s, no warnings (a "MegaForbidden"-type zone;
which zone bit is mega not proven); a guard who couldn't see 47 (a3e bit 0x10 off, dark doorway, 2-4 m) did nothing
for 45 s while the HUD bar drifted 60 -> 100 (trespass needs sight); at a zone edge +0x12dc flips as 47 shifts.
Code: +0x92c is the NPC alert level, set by 0x6369d0(level): 0/1 -> 0, 2 -> 30, 3 -> 60, 4/5 -> 100; the sight
test 0x632350 treats <= 30 as relaxed (and only when 47's flags & 0x50a0000 == 0). The 70 / 80 steps and the
warning timer itself were not located in code (measured ~12 s).

### 11.3 Bodies (live)
A real kill failed (shots missed, aiming issue above), so the victim X was put into the "down" life state directly:
remote call of NPC vfunc 0x570(2) (= 0x63e4f0 case 2 -> 0x5047f0), the call both death and the sedative end in.
Watcher Y stood 14.8 m away facing X. Snapshot diff of X: **+0x5e2 life state 1 -> 2**, **+0x68 0xff -> 2** (a slot
in the visibility manager: 0x52d300(actor, 4) registers him as object type 4 = body; table of 200 x 0x18 at
manager+0x127c0, 0x52d250), +0x28 bit 31, +0xa3c / +0x8d8 flags. He lies on the floor (r2_body_view2).
| time | Y |
|---|---|
| 1.8 s | alert 0 -> 30 (level 2, "suspicious") |
| 2-14 s | walks 14 m to the body |
| 14-31 s | stands at it (~17 s, 9d8 0x10 blip) |
| 31 s | alert 0, walks back to his post |
| later, 47 standing 2.5 m from the body in Y's view | alert 100 at once (HMNearBody) |

No alarm and no backup call here, but this was a forced state with no damage event (no death messages, no blood), so it
is the "found a downed colleague" path; a real corpse (FindCorpse, Stat_BodiesFound) is still open.

### 11.4 Sedative syringe (code; live use failed)
- Items (GiveAll): CC_Syringe_Anastetic_01 (sedative, 2 doses), CC_Syringe_Poison_01; HeartAttack, Antidote and
  Laxative syringes also exist. Action classes ZHitmanActionSyringe (vtable 0x79127c, main 0x60f7b0, refuses when
  victim+0xa34 == 4) and ZHitmanSedateCIAAgent (vtable 0x79187c).
- NPC damage handler 0x63e630, damage type at event[0x20]. **Type 0xe (14) = anaesthetic**: 0x63cc50 (apply), message
  "ActorInfectedAnastetic" (id at 0x9afcb8, registered 0x7457d0), **vfunc 0x570(2) -> life state 2 (down)**, vfunc
  0x61c(0), **0x52d300(actor, 4) = registered as a body**, vfunc 0x1e4(0), 0x634110(0), vfunc 0x6c0, message
  "InventoryOwnerUnconsious" to his inventory (his items become takeable), 0x639520, vfunc 0x68c.
- So a sedated NPC has the same life state and the same body registration as a corpse: guards find and treat him
  as a body (11.3 is exactly this state). The difference is the ActorInfectedAnastetic message, and life state 0
  (0x63e4f0 case 0: 0x63d360 / 0x63a390) is a revive path; no wake-up timer was found in the damage path (M01's
  script has Stand_Sedated / SitSedated animations for scripted drugging).
- Live: the fire button (0.08 s and 0.6 s) 70 cm behind three guards never used the syringe (still 2 doses) because 47
  could not be turned to face the guard; one guard noticed 47 behind him and went to alert 100.

### 11.5 For C47
- Hearing: loud shot 20-30 m by difficulty; silenced ~7 m (heard at 5 m, not 10 m); quietest class silent; footsteps
  2-4 m by difficulty x floor noise; crouch-sneak silent. A guard who hears turns first and walks over only for loud events.
- Trespass: notice ~2 s -> approach to 2 m -> 3 warnings ~12 s apart (alert 60 -> 100) -> weapon raise ~2.5 s ->
  attack; HUD yellow during warnings; some zones hostile at once; no reaction without sight.
- Bodies / sedation: one "body" object type for corpses and sedated NPCs; a finder goes suspicious, walks over,
  inspects ~15-20 s; 47 seen near a body = hostile at once.

**Still open:** a real corpse found by a guard (FindCorpse, Stat_BodiesFound, backup); using the syringe live (needs a
camera-yaw writer, e.g. find the camera object's yaw field, or walk-steer from open ground); which enum name each
silencer value is; the code of the warning timer and the 70 / 80 alert steps.

## 12. Round 3 (2026-12-05): turning 47, live sedation, life states, corpses
Helpers added to tools/re/bm_tests_r2.py (cam_yaw / set_cam_yaw / face_target / sneak_use / corpse_log / pair_test).
**Correction to 11.3 / 11.4:** NPC life state +0x5e2 is **0 = dead, 1 = alive, 2 = down (unconscious)**; 0x63e4f0
case 0 is the death path, not a revive (live: poisoned guards read 0, sedated ones 2).

### 12.1 Turning 47 (no input aiming needed)
47's own struct holds no yaw that the mouse changes; the camera does. ZHM3CameraSpring (vtable 0x78db90, the first
instance) +0x20 / +0x28 = the spring's x / z. Camera yaw = atan2(47.z - spring.z, 47.x - spring.x), and **47 walks along
camera yaw - 90 deg** (measured: offset -1.571 rad at three yaws). `set_cam_yaw(want)` closes the loop with mouse deltas
(converges to < 0.03 rad in a few steps); a W tap of 0.1 s then turns 47 to face that way. Writing 47's visual node
(bmtests `face()`) does not change where he walks or aims.

### 12.2 Live sedation
Equip the sedative (`1` key cycles close-combat items), place 47 2.6 m behind a standing guard, steer the camera at him,
then **crouch-walk up (LCtrl+W) until ~95 cm and press fire** (`sneak_use`). Teleporting into range and pressing fire
does nothing, and E (use) makes the guard turn round (alert 100): the action needs a walked approach. The injection
animation takes several seconds; then the guard drops his gun (pickup prompt "SHOTGUN", screen r3_syr_sneak2), life state
2, visibility slot +0x68 set (registered as body type 4, as in 11.4). Snapshot diff = the 11.3 forced state.
- **Wake-up:** a guard sedated in an empty area (nobody within 9.6 m) was still down after **228 s**; a guard lured next
  to him by a loud shot (alert 100, 0-5 m from him for ~75 s) did not wake him either. No timer field counts during the
  sedation (actor struct sampled every 1 s for 100 s; nothing monotonic), and the only "revive" code is the M04 mission's
  ZHitmanReviveCIAAgent. One earlier sedated guard (game 1 of this round) did return to life state 1 about 75-95 s after
  the injection while an alert-60 guard stood 2 m from him: cause still open (12.5).

### 12.3 Corpses: what registers them
- Death routine **0x63c330** (NPC): life state 0 (vfunc 0x570(0)), "Msg_SeerDel" (he stops seeing), 0x52cfe0, then
  **registers the body as visible object type 4 (0x52e6b0) unless actor+0xb49 bit 0x10 is set**, death message
  (id at 0x9afcc4), and tells GameData+0xa48. Other register calls: 0x6393b0 (a body put down after dragging,
  a3e bit 4) and 0x51ae10 (re-registers a moving body every so often).
- Unregister (+0x68 = 0xff) 0x52f630 is called from: back to life (0x5047f0(1)), picked up / dragged (0x639940,
  sets +0xa34 = 3), **hidden in a container (0x5c6a00: b49 |= 1, b4a |= 2, bodies-hidden counter 0x9b25c4++)**,
  0x5f0950 and 0x6587d0.
- Visibility manager 0x52da30: object types seen so far 1 (items), 2 (blood decals), 4 (bodies), 8 (47). The cheat
  "Invisible mode" (0x99b840) only hides type 8, so bodies and blood stay visible with it on (used below to keep
  47 out of the guards' sight during tests).

### 12.4 Poison kill, live
`pair_test`: poison syringe on a standing guard X while guard Y (15 m, facing X) watches, Invisible on.
- X's life state went to 0 about 6.6 s after the press.
- **Clean run:** Y stayed at alert 0. Two NPCs near X went to alert 30 and one to 60 within 8 s; everyone was back to
  0 within 60 s (alerts {0: 66, 30: 2, 60: 1} -> {0: 69}). Over the next 105 s, NPCs 0.7-15 m from the body, including
  a group of 8 walking past at 11 m facing it (4-18 deg), stayed at alert 0. X's body slot was **0xff** when checked
  ~4 min later (b49 = 0x88: bit 0x10 clear), so either it was never registered or it was unregistered after those
  first reactions; not settled.
- **Earlier runs, with Invisible switched off right after the kill:** Y saw 47. Y went to alert 60 then 100, walked
  ~20 m to 47's spawn spot, and **25-30 of 70 NPCs went to alert 60** within 8 s and stayed there for over 100 s:
  that level-wide alert comes from 47 being seen near the act, not from the body.

### 12.5 Where the AI behaviour lives: the mission script DLLs
The guard behaviours (reactions, warnings, searches, knock-outs) are not in HitmanBloodMoney.exe but in the compiled
mission scripts `Scriptcs/_gamerelease/Mxx.dll` (imported into ReVa as /M01.dll; M02 / M04 / M05 contain the same AI
code at other addresses). Each exports `ScriptImports`, a slot the engine fills with a copy of its 716-entry function
table (exe 0x7f1d20, handed over at 0x43c03b); the scripts call `[ScriptImports + offset]`. Behaviours are coroutines
(`FUN_1005879e` = this behaviour's frame, `FUN_100587bb(frame, next_substate, descriptor)` = run a child behaviour,
return -3 = yield). Useful engine table slots (byte offset from ScriptImports):
| offset | engine fn | what |
|---|---|---|
| 0x298 | 0x6a7810 | say voice event N (per-event cooldowns, below) |
| 0x3ec / 0x3f0 / 0x3f4 / 0x3f8 | 0x59c850 / 890 / 8d0 / 910 | set an actor's life state 1 (alive) / 2 (down) / 3 / 0 (dead) |
| 0xa28 | (not resolved) | game time in seconds (read by the knock-out wake check) |
NPC reaction classifier (M01 0x1003ab72): the hitman behaviour word from the sight event picks the reaction:
0x1000 -> 0, 0x200000 -> 4, **0x8000000 (trespass) -> 9**, 0x40000 -> 10, 0x80000 -> 3, 0x10000000 -> 2,
0x20000000 -> 11, 0x40000000 -> 14, bit 31 (within 1.5 m) -> 3 / 12; the 0x8000000 and 0x40000 cases are skipped when
the guard's flag byte+1 bit 2 is set.

### 12.6 The trespass warning ladder (code, M01 0x100324a1)
Per guard, a warnings-given counter at script-agent+0x183:
1. walk towards 47 until within **10 m** (child 0x1005e5e8 with 10.0);
2. if 47 is within 10 m and seen: counter 0 -> say event **0x29** (first warning), 1 -> **0x2a** (second),
   2 -> **0x2b** (third), then counter = 1 and switch to the escalation behaviour 0x10060114 (raise weapon / attack,
   params 2, 4);
3. between warnings: child 0x1005e7f4 = turn to 47, re-approach to 10 m, a gesture animation (0x10031dac and
   0x10031e79 play an animation for its length via 0x1005a650), then loop.
So **there is no fixed warning timer**: the ~12 s between warnings measured live (1.0 / 12.0 / 24.7 s, 11.2) is
approach + gesture animation + speech. The speech itself is gated by the engine (0x63b270 via 0x6a7810): an NPC speaks
only if now - his last line (+0xb0c, seconds) >= a per-event self gap and now - anyone's last line (0x9afbd0) >= a global
gap. Gaps per event group (self / global / third value): most reaction lines 3 s / 1 s / 30; event 3: 30 / 2 / 180;
event 4: 5 / 0.5 / 15; event 0x3a: 5 / 1 / 120; events 0x17-0x1a, 0x23-0x25, 0x30-0x38: no gap / 5.
The alert-level steps 60 -> 70 -> 80 -> 100 seen live are not written by this ladder (not located).

### 12.7 Why a sedated guard can get back up (code, M01)
The script's "unconscious" behaviour (0x10031617) loops while the NPC lies there and checks a **wake time** at
script-agent+0x18a (short, game seconds; -1 = never). When game time passes it, it runs the 3-step wake sequence
0x1005e7c8 (step 0x100318da calls the "set alive" import -> engine 0x59c850 -> actor vfunc 0x570(1), life state 1).
The wake time is set when the knock-out behaviour starts (0x10020c97 / 0x10020e75): **now + a duration handed in by the
trigger; duration 0 -> -1 (never wakes)**. Callers: 0x1004105d passes the duration from its event (event+0xc);
0x100413d1 passes 0. So BM supports both "out for N seconds" and "out for good" depending on what knocked the NPC
out. Live: one sedated guard woke ~75-95 s after the injection, two others stayed down over 228 s / 300 s, which fits two
trigger paths. **Live read (12.10): the syringe takes neither; a sedated guard wakes only when a colleague revives him.**

### 12.8 A shot corpse found by a patroller (live, Rookie)
Courtyard guard X killed with silenced pistol shots from 4 m (`shoot_dead`, camera-steered aim), Invisible on, 47
then held 30 m up. Patrolling guard P passes the spot on his route.
- X: life state 0, **body registered (slot 3)**, b49 = 0x88.
- About 1.5 min after the kill (between two logs) P walked past within 2.2 m and went to **alert 30**; at the same time
  **X's slot became 0xff** (the body leaves the visibility list once found, so it is reported once).
- P did **not** stop or raise an alarm: he carried on with his patrol at alert 30 for ~35 s (moving 2-20 m from the
  body), dropped to 0, passed the body again at 63 s (1.4 m) at alert 0, went back to 30 at 74 s and walked up to it
  again (1.3 m at 91 s). Over the 105 s log only 2 NPCs in the level were above 0 (both 30); civilians 10-25 m away
  never reacted.
- So at Rookie a found corpse gives a local "suspicious" (alert 30) with a look-around near the body, not a
  level alarm. The level-wide alert (25-30 NPCs at 60 for minutes) came only when 47 was seen at the kill (12.4).
  Not measured: Normal / Pro, a guard who sees the body from far (FindCorpse vs SeeBody voice), bodies found by
  several guards.

### 12.9 What C47 should copy (owner: BM for everything except proximity disguise detection, which follows Contracts)
1. **One behaviour bitfield for 47** evaluated every frame (8.3: trespass, running, crouch, special action, carrying,
   held weapon), copied into each sight event; every NPC reaction reads it. C47's suspicion.rs should produce this
   word instead of a single meter input.
2. **Reaction classes from that word** (12.5): trespass, weapon, running, body-carrying, special action each map to
   a distinct reaction, checked in a fixed priority order; distance gates (weapon 5 m Normal, 12.5 m Pro; running
   RunSuspiciousRange) before anything happens.
3. **Per-NPC alert level 0 / 30 / 60 / 100** (+0x92c): relaxed (<= 30) vs alerted vision (1.2: 30 m / 120 deg vs
   60 m), hostile at 100. Make the HUD bar show the highest watcher's level (BM: 30 floor, yellow / red).
4. **Trespass as a ladder, not a meter**: notice -> walk to 10 m -> warning 1 -> re-approach + gesture -> warning 2
   -> warning 3 -> raise weapon (~2.5 s) -> attack; ~12 s per step comes from the animations; some zones hostile at
   once; no reaction without sight. C47's rr_trespass already has warnings: align the distances and steps.
5. **Hearing table with per-difficulty radii** (1.3): loud shot 20-30 m, silenced ~7 m (low-velocity weapons none),
   footsteps 2-4 m x floor noise, crouch silent; hearers turn first and walk over only for loud events.
6. **Bodies as visible objects**: register on death (not for poison-style "accident" kills, b49 bit 0x10), drop the
   registration when found (counted once) or hidden in a container (bodies-hidden counter); finder goes to 30 and
   searches locally; seeing 47 near a body or the act = 100 and a level-wide alert.
7. **Sedation = a body that may wake**: same "down" state and body registration as a corpse; the syringe victim
   stays down until a colleague who finds him revives him (12.10, ~5-20 s at his side), never on a timer.
8. **Speech gating**: per-NPC and global cooldowns per voice event, so reactions don't spam.
9. **Disguise**: keep Contracts' proximity model (7.2), but feed it from (1) and show it in the BM-style bar.
10. Blood decals (re-bloodmoney-blood.md): wall + floor splatter per hit, ring of 32, AI-visible.

### 12.10 The syringe's wake path, read live (round 5)
Method (tools: HBM-shots wakehook.py / unchook.py / lifehook.py / sedrun2-5.py, local): code hooks in the running game
log (a) every write of the knock-out wake time agent+0x18a in 0x10020c97 / 0x10020e75 (both "never" and "timed"
branches), (b) entries into the unconscious loop 0x10031617 with its agent and wake value, (c) every call of the NPC
life-state setter 0x63e4f0 (vfunc 0x570) with its state and return addresses. Then guards were sedated with the
syringe (`sneak_use2`, Invisible on so 47 is never seen) and logged until they got up. Rookie, M01, 6 sedations in
3 games.
- **The syringe does not use the knock-out / wake-time path of 12.7 for the victim.** The unconscious loop 0x10031617
  ran only for one other agent (an M01 scripted NPC, wake -1 = never, the whole time). One knock-out write did follow
  each sedation, ~13-20 s later: behaviour A's "never" branch (duration 0) for agent 0x835220, the **same agent for
  two different victims** in one game, so it is some other NPC's state (not identified), not the victim's wake time.
- **Both life-state changes come from the mission script:** "down" (state 2) is set by M01 0x10035c30 (calls import
  0x3f0, return 0x10035c6e) after the engine's anaesthetic damage (11.4); "alive" (state 1) by M01 0x10035d1a (import
  0x3ec, return 0x10035ef2). 0x10035d1a is the **sedated loop**: every 0.5 s it checks a flag bit (bit 0 of the
  behaviour's shared flag byte, param+0x10) and asks the engine (import 0x5e0 = exe 0x6a8e90 -> 0x522ed0, which walks
  the NPC's attached-object list); every 20 s it plays a cue (import with 0x2e, 0x12). **There is no timer in it.**
  When the flag is set it runs the guard behaviour (`alllevels.guard`) or sets him alive and plays the get-up
  animation, then he returns to his routine.
- **What sets him off is a colleague, not time.** Wake times measured: 30-40 s, 44.5 s, 107 s, 119 s, 184 s, and in
  round 3 two guards never woke in 228 s / 300 s with nobody coming near. In the run that logged the nearest NPC
  (sedrun5): guard 1 woke ~6 s after an alert-60 colleague arrived and stood 1.0 m from him; guard 2 woke after a
  colleague (alert 30 -> 60) stood 0.7-1.2 m from him for ~18 s. A colleague who stood 0.7 m at alert 60 earlier did
  not wake him, and in round 3 a guard alerted by a shot stood 0-5 m away for 75 s without waking him. Most likely
  only a guard running the body-found reaction (11.3: walk over, stand at the body) wakes him; the revive animation
  itself was not watched on screen.
- So in BM a sedated NPC stays down **until a colleague finds him and revives him** (about 5-20 s at his side). Left
  alone, he never wakes. The timed knock-out of 12.7 belongs to other knock-outs (scripted, or the punch / CIA
  sedation paths; not identified).
- **Tranquilliser rifle / other knock-outs: not measured.** The rifle fires Ammo_Dart_Tranquilizer_01; whether its
  hit uses the same anaesthetic damage type (0xe) was not read. Fibre wire, poison and shots kill (state 0, 12.3).
