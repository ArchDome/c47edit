# Syringe "knock out, finish with a shot" + coin lure (re-weapons, 2026-12-03)

## IMPLEMENTED 2026-12-03 (second window) - see "Built" below; the research hand-over that led to it follows.
`syringe = yes` in the preset since 2026-12-03 (owner test below); `coin = no`. Both data parts need
`script_size_limit` (BIG_SCRIPTS).

### Owner test plan: the syringe (2026-12-03)
Level **C5_1 "The Setup"** (the sanitarium; the syringe exists only in C5_1 / C5_2's data and the shop sells it in C5_1).
1. Level list -> The Setup -> briefing laptop -> **Equipment**: the **Syringe** is in the close-combat list (free).
   Take it, start the mission. You get **2 doses** per mission ([Syringe] Uses; a toast says "last dose" / "empty").
2. **Knock someone out:** select the syringe, walk right up to a person (about half a metre, facing him - from behind
   so he doesn't see you), click to attack. He struggles ~2 s and goes down like a body. Easy first victim: the patient
   watching TV in the TV room ("Madman - Tv2").
3. **While he sleeps:** he lies there and reports nothing: no death message, the body is not counted as killed, no
   "target dead" objective. You can drag him and take his clothes as with a body; guards who find him react as to a
   body.
4. **Finish him:** shoot the sleeping body with any gun (aim at the body on the floor, where he fell). That shot kills
   him: it counts as a kill (rating), and for a target his death message / objective happens now, not at the syringe.
5. **A target:** do 2 + 4 on Dr. Kovacs (the professor's assistant, object `Scientist_Assistant`): no refusal; while
   he sleeps the SWAT call (his death script) does not happen; it happens on the finishing shot.
6. What to report: anything that wakes him up, a sleeper counted as a kill before the shot, a shot that does not
   finish him (several shots on the body), a stray guard bullet finishing him (known: any bullet counts).
- **Known, don't test yet:** loading a save in C5_1 (F6 load) does not complete right now (the restart stalls after
  the load, see below; saves session). Sleepers ARE written into the save (fixed today), so this follows once the load
  works.

### Built: syringe sleep ([Syringe] TargetPolicy=2, the new default)
- **Hold point = being.sdl's Dead state** (identical in all 12 mission levels). Every death report leaves from there:
  OnDead() (C1_4 ObjectiveCompleted, C2_2 BorisKilled, C4_3 DrugLordKilled, C5_1 ActivateSwats, ...), ActorDeadRef
  (C1_1 / C1_2 / C1_3 / C3_1 C++ ActorDead checks, body count, `b<Name>`), KillPerson (laptop kill fee). C5_2's
  Scientist / Clone override Dead but are entered the same way. So holding the switch to Dead holds every level's
  objective without per-level code.
- `tools/rr_sleep.py` (build_mod, feature `syringe` + BIG_SCRIPTS): member iRRSedated; in SE_ProjectileHit's damage -1
  branch `if (tLastHit.iDamage == -1 && Com.GetSceneInt("RR_SedHit") == 1)` -> take the flag, iRRSedated = 1;
  Killed (after the ragdoll, iDead = 1) -> state RRSedated instead of Dead; RRSedated sleeps, and a projectile hit ->
  iRRSedated = 2, scene int RR_SedKill = iRefThis, Dead. Prints RRSEDATED / RRSEDKILL.
  - Wire kills take the same damage -1 branch: the flag tells them apart.
- `sedative.rs`: policy 2 never refuses. RR_SedHit = 1 is set BEFORE the strike call (the victim's script runs the hit
  inside it - the first run set it after and the flag was never seen) and cleared again on a miss / after SedateMs.
  `sd_frame()` (game thread, overlay.rs ov_swap): RR_SedKill -> resolve the ref (0x0fdf3380), drop him from the
  sedated list (rating.rs then counts a kill; a target kill if he is a target). Export `c47menu_syringe_sleep`
  (finished | flag pending << 16 | policy << 24).
- **The finishing hit needed a plugin hook** (found by re-asleep.md, branch nonlethal fda658e, and confirmed here): the
  ProjectileHit -> SE_ProjectileHit builder 0x0fdfe170 returns early for a dead body (`+0x76e == 1`), so a sleeper's
  script never heard bullets (22 shots, nothing). `sd_hit` replaces its one call (0x0fdf39c3, rel32 checked): for a
  sedated body hit by 47 (shooter ref = scene int HitmanGround, or resolves to the hero) +0x76e is 0 for the call,
  then 1 again. Exports `c47menu_syringe_hitdbg`, `c47menu_syringe_shooter`, `c47menu_syringe_test_hit(tlo)` (the
  engine's ProjectileHit message from 47, for tests).
- Without the script patch (BIG_SCRIPTS off) policy 2 behaves like 1 (sedating = the stock death).
- **Tests (in game, PASS 2026-12-03):** `test_syringe_sleep` (C5_1 TV-room patient: hit, RRSEDATED, body down and
  no Dead state for 12 s, then 47's shots -> RRSEDKILL -> Dead, plugin: finished 1, sedated 0. Aim at the ragdoll is
  luck: its stored position stays at the standing spot, so the test shoots from the strike spot and falls back to
  `c47menu_syringe_test_hit`; it prints which one finished him. This run: an aimed shot). `test_syringe` still PASS.
  Static: rr_sleep applies to all 13 levels' being.sdl, idempotent, chains with rr_garrote_drag / rr_stats.
  Not tested: an actual mission TARGET (C5_1 ProfAss) - same code path as the patient (his OnDead message held).
- Not done: saves (the sleeper's script state after F5/F9 is the saves session's; the name exports exist); a
  sleeper hit by anyone's bullet (a guard's stray shot) also "finishes" him (the script can't tell the shooter).

### Follow-up 2026-12-03 (later): target, save / load, lean walls
- **A real mission target, PASS in game:** `test_syringe_sleep.py --target` sedates C5_1's Dr. Kovacs (the character
  running ProfAss.sdl, object `Scientist_Assistant`; confirms rating.md's name). No refusal; his own OnDead (the
  target script's death message, ActivateSwats; a test-only print RRTARGETONDEAD) does NOT run while he sleeps and
  runs right after 47's aimed shot finishes him (RRSEDKILL -> Dead -> OnDead). C5_1's "Kovacs" objective itself never
  completes in stock (re-objectives.md), so his OnDead is the objective-side message to watch there.
- **Save / load (code done, NOT verified in game):**
  - saves.rs (locked by the saves session, not edited) already saves / restores the sedated names through
    `c47menu_sedated_name` / `c47menu_sedate_restore`, and replays every dead character (sleepers included) with the
    Die native, so after F9 a sleeper is a body again with a FRESH script (iRRSedated 0).
  - New here: `sd_hit` also knows a loaded sleeper by group name (`sd_is_sedated_name`); around 47's hit on him it
    sets scene int RR_SedFinish = 1, and rr_sleep's new check at the top of being.sdl's main SE_ProjectileHit handler
    takes it and finishes him the same way (RR_SedKill, Dead). The API the saves session needs: nothing new (the two
    name exports).
  - `tools/tests/test_syringe_sleep_saves.py` (patches the worktree's TEST install C5_1 for the run and puts it back).
    **2026-12-03, ship 008 failures diagnosed:**
    - `OSError: read failed at 1d10a0` was NOT a freed pointer: the game had exited. `headless.menu_start_level`
      clicked x 120, past the end of the short "The Setup" label (rows are clickable on their text only), so Enter
      started the default C1_1, and that path quit the game. Fixed in headless.py (x 60). C5_1 is not locked and does
      not crash (the earlier "greyed out / crash" reading was this miss).
    - A real plugin bug: sedative.rs registered a sleeper only if he went down within SedateMs of WALL-CLOCK time after
      the strike (GetTickCount). The knock-out takes ~2 s of game time, so a pause, a slow frame rate or a lockstep test
      let the wall clock run out first: the sleeper was never recorded, and a save then kept nothing ("sedated in the
      file 0"). Now game time. With it: sedated, saved with 1 sleeper, finished after the save - all PASS.
    - Console giveall/god/invisible typed after the menu route do nothing: the test passes them at boot (ini).
    - **Still FAIL, saves side (restart.rs / saves.rs, not mine):** after F6 -> load in C5_1 the plugin's restart
      (restart.rs state 1: Enter through the death screen until `ButtonPower` is shown) sees **no shown buttons at
      all** for 60 s (test export `c47menu_shown_buttons`; the first briefing laptop shows ButtonOk;ButtonPower;
      ButtonMenu;SlideButton), so RS stays 1, the checkpoint replay times out together with the load (sv_err 7) and
      the sleeper is not restored (the dead are). A test Esc on the laptop made it worse (it started the mission
      behind the restart's back), so the test now presses nothing after the load. C1_2's test_saves passes, so this is
      C5_1-specific (or timing). Handed to the saves session.
    - The test hit after a load: the syringe's weapon ref changes (new items), so `c47menu_syringe_test_hit(tlo, 0)`
      takes the ref from 47's held syringe at the offset where the strike's ref was found (test-only).
  - rating.rs (rating session) note: with the [RatingTargets] fallback a sleeping TARGET already counts as a target
    kill (dead flag + table); with the objective rule (OBJ_OK) he counts only once his objective flips (the shot).
- **Lean through walls (stage 2), NOT verified with a real wall:** `test_lean` PASS (the gate refuses a lean with a
  wall within reach: 30 refusals at a 30 m reach). New `tools/tests/test_lean_wall_shot.py` (draft) + export
  `c47menu_lean_ray`: it looks for a wall with the gate's own ray and stands 47 past it facing a guard. In C1_2 that
  failed twice over: (a) the ray (FirstPersonWallMask) "hits" things bullets pass (G was killed from 47's upright
  stance with nothing visible between them, screenshot lean_wall_on_l.png); (b) with a gun drawn the engine set no
  lean bit at all (keys reached the gate, the gate allowed them; hero +0x3034 = 0x24000100). So: the gate works as
  coded; whether a lean SHOT can pass a wall is still unanswered. Next: a hand-picked C1_2 spot (a corner by a wall
  with a guard behind it) from the owner / a playtest, and find why the armed lean didn't engage in the test.

### Built: coin (feature `coin`, [Coin] Enabled / Key=89 (Y) / ThrowCm=900 / RadiusCm=1500 / FlightMs=700)
- No emitter RE needed: `coin.rs` posts the guards' script event itself, exactly as the engine's hearing does
  (0xfdfda59): `[[sysi]+0x38fd]` vfunc 0x64(script object `[tlo+0xa43]`, "Msg_Sound" (0x0fef2d90), &event), event =
  fx fy fz, iSoundType 21 (new), fDistance (m), rOwner 0, 0, 0. To every living character with a script within
  RadiusCm of the landing spot (ThrowCm ahead of 47's facing; 47's matrix row 0 = -forward), FlightMs after the key.
- `tools/rr_coin.py` (Guard.sdl main handler, `case 21`): bHitmanVisible -> not fooled (RRCOINSEEN, LookAt 47); else
  idle and 47 not his target -> walks to the spot with Alert.SlowApproachAiming (the noise lure's approach), RRCOIN.
- Key hook: keys.rs calls `co_key` (never eats the key). Test export `c47menu_coin` (throws, landings, told, last
  told, spot xyz, installed) and `c47menu_coin_throw`.
- Not done: a coin model / landing sound (nothing visible or audible yet), a wall check for the landing spot.
- **Test (in game, PASS 2026-12-03):** `test_coin` (C1_2 door guard, Guard.sdl patched): seen -> RRCOINSEEN, the
  watched guard stays (302 -> 302 cm); invisible -> RRCOIN, he walks to the spot (332 -> 4 cm); 5 more throws = 5
  landings. Note: every guard within RadiusCm hears it (7-10 told in C1_2), so several may come.
  Static: rr_coin applies to all 13 levels' Guard.sdl, idempotent.

### test_drop_sound (asked for first): ran 2026-12-03, sound on: **baseline FAIL** - the noise stub saw no record even
for a gunshot ("fire: nothing", "drop: nothing"), so it answers nothing about drops (the hook or the ASI-loader double
load, noise.md "unverified"). The coin does not depend on it.

## Research hand-over (written at 81% of the first window)
This was the starting point.

## 1. Syringe: targets can be sedated; a shot finishes them (TargetPolicy change)
What exists (branch `nonlethal`, tip 3d4aa3b; tasks/notes/nonlethal.md, re-nonlethal.md):
- A sedated character is **engine-dead**: a corpse, plus the plugin's sedated list (sedative.rs, also tracked by group
  name). C47 has no unconscious NPC state.
- `[Syringe] TargetPolicy=0` refuses the syringe on targets. The reason: objectives complete from the target's OWN
  death path, which is different per level:
  - C1_1 / C1_2 / C1_3: C++ name compare in the level's ActorDead;
  - C2_2 / C4_3: level messages;
  - C1_4 / C3_1: scripts.
  The syringe's death fires these at once.

Owner's new rule: a sedated target stays asleep and counts as NOT killed until he is shot; the objective completes
only on that shot.

Proposed design (needs RE, step a first):
- **a. Sedate a target without firing his death path.** Find out what the syringe death calls: the Die native
  0xfe009c0 / TrackLinkObj.Die vs `Msg_InstantDeath` in being.sdl. being.sdl's `Msg_InstantDeath` sets iDead, calls
  BecomeRagDoll and switches to the derived Dead state.
  - Test which of these trigger the level's ActorDead / OnDead per level (C1_2 limo target is a good first case).
  - If a ragdoll WITHOUT the script/engine death exists (BecomeRagDoll alone, or the TLO dead flag +0x76e without
    the ActorDead message), use it for targets: the body is down and draggable, and no objective has fired.
- **b. Catch the finishing hit.** Every hit on an NPC passes the track-link's conversion **0xfdfe170**
  (SE_ProjectileHit; see re-weapons-knife.md):
  - `param_1` = the TLO; weapon from the block (FUN_0fdf3380); weapon type at +0xd9.
  - A stub there (or at its caller 0xfdf39b8, `push "SE_ProjectileHit"`) can check "this TLO is a sedated target"
    and then run the REAL death the level listens to, so the objective fires now. That is the Die native, or
    whatever step a found is skipped.
  - Then count it in rating.rs as a target kill, not sedated.
- c. If step a is impossible generically, the fallback is per-level hooks on each target's death path (listed
  above). That is costly, which is why TargetPolicy=0 was chosen.
- Saves: sedated targets must survive F5 / F9. The exports `c47menu_sedated_name` / `c47menu_sedate_restore` exist;
  the saves session has not wired them yet.
- Hitman 2+: the H2 decompile is `J:\Tools\ghidra_projects\decomp\hitman2.exe.c` (from the memory dump, see
  re-lean.md). Not searched for sleep / sedate yet.
- Tests: a target sedated -> alive in objectives (no objective message), body down; one shot -> objective message,
  rating counts a target kill; a non-target as before (test_syringe).

## 2. Coin (Blood Money): infinite, thrown, guards who hear it investigate
What exists (tasks/notes/re-gameplay-upgrades.md rank 9 and §2; noise.md; branch `noise`):
- Hearing: the frame's sound records reach each guard as script event `Msg_Sound` (send at **0xfdfda59**; the
  per-type hearing switch is at 0xfdfd93f). Fields include the type (iSoundType), fDistance and the emitter.
- noise.md: a stub there (`ns_decide(watcher, record, emitter)`) already decides deliver / drop.
- Guard.sdl / being.sdl: types 8 / 9 make a guard react if `bHitmanVisible || fDistance < 4.0`; the alert group
  reacts to type 4 (footsteps).
- **Open RE item (blocks the coin):** where sound records are CREATED (the "emitter side"). The coin needs a record
  of a suitable type at the coin's landing spot, emitter = the coin, not 47.
  - Leads in re-gameplay-upgrades.md §2: writers of a record with `[+0xc] = type`, and callers of the frame's sound
    list builder.
  - `tools/tests/test_drop_sound.py` (on branch `nonlethal`, not main) shows whether a dropped item already makes a record.
- Proposed design:
  - The coin is an item 47 always has, never used up (a quick-key slot or the Hitman.cfg throw key).
  - Throw = MSG_DROPITEM with an impulse (drop_spot.rs already sets a drop's transform at 0xfd9e5c9; add a
    velocity), or a straight placement at the aim point at about 10 m.
  - Landing = a sound record of type 8/9 at the spot (once the emitter is known), or a direct `Msg_Sound` post to
    guards within N m via `[ZSys+0x38fd]` vfunc 0x64 (post script event), as the 0xfdfda59 send does.
  - "Guard who SEES 47 throw it is not fooled": at the throw, guards with `bHitmanVisible` (ObjectVisible on 47)
    get no lure event, or get a suspicion bump instead (notoriety / suspicion feature).
  - Guards who hear it: the stock reaction to types 8/9 within 4 m is "investigate". A bigger radius needs the
    Msg_Sound fDistance faked, or rr_lure's bullet-impact path (rr_lure already sends guards to a spot).
- Tests: a guard 6 m from the landing spot, 47 hidden -> he walks to the spot; a guard watching 47 throw -> he
  doesn't go (or his suspicion rises); the coin count never drops.
