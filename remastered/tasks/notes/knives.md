# knives (throwing knives) - session notes, newest first

## 2026-12-09 (later): d6e9a84 run (throw_repeat_020a.log) still hung at C1_2 #9 - placement removed
- **What the y logging showed:** both mid-level-save loads put 47 ~2 m under the floor: C5_1 #17 (save at y -28 ->
  -1158 after the F9) and C1_2 #4 (save of #2 at y -48 -> -2078). From then on every teleport beside a guard dropped
  him to that same depth (-2078 / -981 / -931), so the put-back "worked" - it returned him to where he stood, which
  was already under the world. The falling check passed at #6's F5 because he lay still at y -2078 (on something
  under the level), so F5 saved him there and #9's F9 of that save never finished. The first F9 of each level (the
  level-start save, no teleport before it) loaded fine. So: saves made after the test's teleport (TS.place_live,
  hero vfunc 0x5a0) load 47 under the floor - the teleport leaves something stale that the save keeps. For the saves
  session to judge whether real play can reach it; nothing points at the throw / knife yet.
- **Test now never teleports:** 47 throws from his level-start spot (Home); before each step / F5 he must be within
  150 cm of the home height and still, else he goes back home once and the step / F5 is skipped if that fails; a
  load that leaves him > 150 cm under the home height fails the test ("no load put 47 under the floor"). The rng
  draws are kept, so seed 20 still has #6 F5 in air (KnifePentagon) and #9 F9 after (PersuaderWood).

- **My earlier "PASS x2" was wrong about C1_2:** both runs logged `CHECK FAIL no hang` at C1_2 #9 (F9 after a
  PersuaderWood throw never finished, sv_state 0x10028, 47 dead falling at y -321k) and still printed PASS: the test's
  verdict ignored the soak helpers' failed checks (M.R.fails). The ship run hit the same #9, so it is seed-20
  deterministic, not load. The F9 loaded the save of #6's F5 (KnifePentagon in the air, 0.5-1 s after a teleport
  beside BlueLotusMember#SE4). Suspected soak bug C: face_place puts 47 at the target's y + 5 with no floor check,
  he fell, and F5 saved him falling (the "falling save" known issue, saves-solid.md). Not proven: no positions were
  logged. Other candidate: a save made with a knife in flight (KnifeFlight state) breaks the load - that would be mine.
- **C5_1 #2 `TimeoutError('remote call timed out')`:** timing (27.8 s throw line + 60 s + the 3 s except sleep = 90.9 s)
  puts it on `c47menu_throw_test_pickup`, an export that only stores a flag. inject.py runs every remote call on a new
  thread with ALL game threads suspended, so a suspended thread holding the loader lock (new-thread DLL_THREAD_ATTACH)
  stalls it to the timeout. Harness, most likely; heavier with packaging beside it. Not seen in 6 lone runs.
- **Test fix:** verdict counts the helpers' failed checks; placement backs out when 47 drops > 150 cm (move_47's rule);
  F5 is skipped while 47 falls; throw lines log 47's y; a remote timeout checks the game still runs frames (lockstep
  step, no remote thread) and retries once, and a frozen game fails. If #9 still hangs with 47 steady at #6's F5,
  the knife-in-flight save is the cause.

## 2026-12-09: playtest 020 crash F (soak: call to 0 / 1, hitmandlc+0xdb0ce on the stack) - fixed (branch knife-fix020)
- **Cause: throw_any threw 47's EMPTY-HAND object.** held_wrapper() took [hero+0x4c] and, when it was not in the
  inventory list, threw it anyway ("why 5", meant for items a load restored). After a take-out that does not happen
  (C5_1: hero vfunc 0x5c8 changes nothing there; 47 shows '?' in hand) [hero+0x4c] is a fixed non-item object, class
  0x0fec1e84 (not the 'Item' wrapper class 0x0fec78fc), with +0xb9 non-zero, so every check passed. MSG_DROPITEM with
  its ref went: 47's base handler 0xfda51c0 -> vfunc 0x5d0 (0xfda47a0) -> queue event 0x10000 (0xfd9b030) -> run queue
  vfunc 0x5b8 (0xfd9c4c0) -> 0xfd9d720 (the retrieve-weapon code) with that object as the item. A callee there popped
  8 bytes too many: pop edi = the return address 0xfd9c625, pop esi = the argument, `ret 4` -> EIP 1 (or 0). The
  stack list's +0xdb0ce is just 0xfd9c4c0's return address in 0xfd9b030; the soak's "read failed at 1d10a0" before each
  crash is the harness reading a game that is already dying (the debugger thread still holds it, alive() = True).
- **Proof:** tools/tests/test_throw_repeat.py (new; C5_1 + C1_2, 20 throws each, mixed items near guards, F5 just
  before / in the air, F9 right after; crash = exception + registers + raw stack). Before the fix the same seed
  crashed at C5_1 throw 4 twice (regs above: esi = ebx = an object of vtable dlc+0x201e84, edi = 0xfd9c625). A probe
  (scratch, not committed) showed: the engine's own MSG_DROPITEM on the inventory wrapper (throw off, or throw on
  with the hooks in) = alive; the plugin's G tap (60 ms, only MSG_DROPITEM of [hero+0x4c]) = crash; Anim=0 = crash -
  so not the clip, the sound, the flight or the bark. Item list probe: in C5_1 [hero+0x4c] stayed 0x...5954, class
  dlc+0x201e84, for every take-out.
- **Fix (throw_any.rs held_wrapper):** the hand object must be an 'Item' wrapper (vtable 0x0fec78fc, every inventory
  item's) or nothing is thrown (why 6, counted as refused). knives.rs' drop only uses listed items (safe); saves.rs'
  re-drop (line ~1706) is the saves session's.
- **Not throw bugs, seen in the same runs:** C1_2 F9 #9 after throws never finished (47 at y -322381, health 0 = soak
  bug C, saves session).

## 2026-12-08: playtest 020 ship, test_knife_flight wall case failed (branch knife-fix020)
- **Cause: the test's aim, not the flight.** The failed run's wall case printed `'err': 23.8`: face() gave up after 60
  tries with 47 still 23.8 deg off the wall heading (7+ games at once). The track shows the knife flying that wrong way
  560+ cm with no scene contact and resting 779 cm out (the wall was 357 cm out on the intended heading), so there was
  no wall on its path to stop at. No sign of tunnelling: segments were ~40 cm and every one was ray-tested (22 scene
  rays for 23 segments, all ending on the knife itself = clear air). The other four cases turn only a little and settled.
- **Fix (test only):** face() now adapts its turn gain (halves on overshoot / wrong-way, grows when a turn barely
  moves), up to 90 tries, plus one more round after re-activating the window; every throw records
  "<case>: 47 faced the aim within 2 deg (setup)" and prints SETUP FAILED, so an unsettled aim reads as setup, not
  as a flight bug.

## 2026-12-08 later: landing / impact sound + "what was that?" bark (owner, via coordinator)
- **Impact sound (throw_any.rs impact_sound, [Throw] Sound=1):** at the landing (or the hit) a 3D one-shot plays at the
  spot: knife / gun = Impact_Metal, bottle / glass / vase / jar = Impact_Glass_small, other items = Impact_Wood, a hit
  on a person = Impact_Flesh (Impact_Undefined if a set is missing). Call chain, read statically from the engine's own
  leaf rustle (0x0fe636b0, block 0x0fe637af..83d): snd = [sysi+0x38f5], mgr = [snd+0x1c], set ref = mgr vfunc
  0xb4(name) (ret 4, inferred from the caller), set = 0x0fe4f730(ecx = ref), sound = set vfunc 8(), then the scene
  root [[sysi+0x59]+0x10a] vfunc 0x3b8 = 0x0fd6ffc0(&mat9, &pos, sound, 0, 0, 0) (ret 0x18, test_signatures +2 lines).
  Why thrown knives were silent: a dropped item's rigid body plays its DropSound once at its FIRST contact
  (SetSndInfo {ref, count 1}, collision step 0x0fe68bf0); knives and bottles have DropSound 0 (guns:
  DefaultDropSoundGun / Rifle), so they fall back to a material-pair table that is probably empty for them. Guns may
  now clatter twice (their own DropSound + Impact_Metal). A knife flight that meets a wall now makes its noise and
  sound at that moment and place.
  **Not verified live:** headless tests run without Sound.dll ([sysi+0x38f5] = 0), so they only show the call is made
  with the right kind (c47menu_tsnd). `test_knife_flight.py --sound` runs with Sound.dll (AUDIBLE: only with the
  owner's OK at that moment) and then needs played +1. If the owner's game crashes on a knife landing, Sound=0.
- **Hear bark (tools/rr_hear_bark.py, feature hear_bark = yes, needs coin or throw_any):** C47 has no "what was that"
  guard line, so Blood Money's generic guard "Interesting" lines (owner's extracted BM audio, HitmanAudioTool
  folder, All_G_G_A_Interest_01G..03G) are converted at build time like rr_voice's Lee Hong lines and appended to
  English.idx / .bin as AllLevels/GuardsHear/Interest/1G..3G (subtitles in locale.zip are GUESSES: "Huh? What was
  that?", "What was that?", "Hm? What's that?" - owner to check). Guard.sdl: rr_coin's case 21 calls RRHearBark()
  where an idle guard starts to walk over: Dialog.OneLiner of a random line, once per noise (scene float
  RR_HearBarkNext, 4 s cooldown; the landing reaches every guard in one go, so the first to react speaks), never over
  RR_SpeechUntil. No BM audio = no lines = silent (Dialog.ResourceExists). Ship note: like the Lee Hong lines this puts
  another game's audio into the built English.bin; the coordinator decides whether release builds keep it.
- **Tests:** test_hear_bark PASS (two coin landings ~28 s apart: 4 / 7 guards walk over, exactly one bark each, no
  script errors; --stock FAIL as expected); test_knife_flight reach / miss: flesh / metal sound asked for (muted).

## 2026-12-08: stage 4, the knife really flies (branch knife-flight; playtest 019)
- **What changed (throw_any.rs, [Throw] KnifeFlight=1 default):** a thrown knife is no longer aimed at anyone at the
  release and no longer appears at a body. It always leaves the hand like a miss: drop at the launch point by 47's
  chest + one SetVelocity (the rigid body then flies the traced arc at real speed, camera pitch + LiftDeg, speed from
  the charge). New `kf_frame` follows it every frame: its world position (Item vfunc 0x190) from last frame to this
  one = a segment, tested against a column round every living character (head HeadRadiusCm 20 above HeadCm 150, torso
  HitRadiusCm 40 from LegCm 90, legs 60 % of that; feet -10..185 cm) and the scene ray. First character reached:
  head / torso (his middle within ChestCm 25 of the knife's line) = send_hit's engine knife kill; torso further out =
  arm, below LegCm = leg: damage only. Then a zero SetVelocity (the knife drops where it met him) and the landing
  noise there. A wall / floor or a bounce first = tracking ends; the knife lies where the engine drops it and can be
  picked up; the miss noise stays at the traced landing time. 47's raise / primed pose / release clip unchanged
  (the release still uses the knife-swing frames RaiseTo..72; knives.rs' T throw stays off while throw_any is on).
  Other items keep stage 2's aim-at-release hits. Plugin defaults MinCm/MaxCm now match build_mod (150 / 750).
- **Findings:** the scene ray from the last to the current knife position ALWAYS hits at the segment's end (the knife
  itself): only hits 15 cm or more before the end count (KF_END_CM). The rigid body passes through characters (no
  collision), so kf_frame's test is the only hit. A hit sent AFTER the drop does kill through the engine (late case:
  engine kill, no Die fallback, Being.SleepForEver): the 2026-12-07 "hit after drop did not kill" was the limo state
  sLeaveCar swallowing it, not the drop. The zone's side offset must be the distance of his middle from the knife's
  LINE, not from the point it met his 40 cm column (first run called a dead-centre chest hit an arm).
- **Aim note for the owner's playtest:** the knife goes along 47's facing (+0x8c4), which differs a few degrees from
  his walking direction (25-30 cm at 2.85 m in the test before it aimed by the facing). If throws feel off-centre in
  the shoulder camera, aim the throw by the camera yaw instead (not done).
- **Test `tools/tests/test_knife_flight.py`** (C1_2, muted lockstep, one fresh game per case): reach (hold 1.0 s, chest
  hit at 145 cm, he dies, knife 28 cm from him), short (hold 0.2 s, lands 1.6 m out, no hit), miss (turned 26 deg
  off, no hit, knife 4.2 m from him, screenshot test-results/knife_flight_midair.png shows the knife in the air left
  of 47), wall (nearest wall 357 cm by a game-thread scan export, flight ended by a bounce, rests 341 cm out at the
  wall), late (after the limo state: chest hit, the engine's own kill). Exports: c47menu_kf (diagnosis),
  c47menu_throw_scan / c47menu_throw_test_scan; test_lat now turns a knife flight. test_throw_hits pins
  KnifeFlight=0 (it covers the stage 2 path).

## 2026-12-06 afternoon: stage 2 continued (visible knife, animation, sound; melee move/aim research)
- **Ragdoll after the knife kill: seen.** knives_kill_later.png (4 s after): the guard lies crumpled on the steps
  (being.sdl Killed -> CheckBecomeRagDoll), HUD offers "Pick up Pentagon knife".
- **Visible knife: PASS in game** (run19 / run20). At the throw 47 drops the knife in hand (MSG_DROPITEM via
  saves.rs hero_item_msg, now pub(crate)) and drop_spot.rs's hook puts it 50 cm short of the victim (ds_expect). The
  drop lets go a moment later, so the knife appears at the body after the hit (no flight visual). It lies 98-127 cm
  from where the guard died and can be picked up again. lib.rs installs drop_spot when [Knives] Visible is on too.
  Pitfall: a ragdoll's char_pos read garbage 4 s later (run18: "91 km"); the test measures from where he died.
- **Throw animation: PASS (clip starts).** 47's own knife swing: hero vfunc 0x52c(handle [h+0x2e29], 1, f64 49,
  f64 72, f64 0, f64 1.0) - the first of the stab's three windows (0xfde8750: 49-72 / 75-100 / 100-129, unlock frames
  57 / 83 / 108, lock bit 0x8000000 in [h+0x3034]). No lock-out here. knives_throw_anim.png shows the arm mid-swing.
  BM's UB_Throw_Item_Release_Straight port is still open (anm tools port Contracts, not BM, so far).
- **Sound: not working yet.** PlaySound = actor vfunc 0x8e4 (0xfdff5d0 -> 0xfdfc500) looks the pattern up in the
  actor's sound list [a+0x8c1] (set by vfunc 0x8e0 = 0xfdfc9b0, from level data at 0xfdf3fxx). 47 and C1_2's guards
  have none (0), so no call happens. Options: find which object holds the level's Shuriken_Throwing entry (a weapon /
  ammo template?) and play through it, or PlaySoundA (2D, one voice: cuts the fight music - not preferred).
- test_signatures: + TLO 0x8e4 (1), hero 0x52c (10). It caught that the HERO slot 0x8e4 is another function (5 args):
  the sound call now goes to characters (TLO vtable) only.
- **Melee move + re-aim (owner via coordinator): research.** BM (BM.exe, now fully analysed in the knives project):
  hero anim slots set by 0x5ef470: knife = +0xc08 /CloseCombat/UB_TightenKnife, +0xc18 UB_Hold_Knife, +0xc10 Stab_02,
  +0xc20 Stab_01; other melee weapons have UB_Tighten_* / UB_Hold_* / UB_Miss_* plus full-body Stab_* / Swing_*
  (and *_Behind). The wind-up, hold and miss are UPPER-BODY (UB_) clips, so the legs keep their locomotion: 47 walks
  and turns (mouse) while swinging; only a connecting hit plays the full-body Stab/Swing (paired with the victim's
  /Die/Knife_0x). Item use / attack input = 0x603340 -> 0x5ed2c0 (builds an action with three clip refs and starts
  it with vfunc 0x37c). C47 by contrast plays a FULL-body clip (0x52c on +0x2e29) and sets the lock bit 0x8000000 until
  the unlock frame, so 47 cannot move or turn. Plan (not built): while the lock bit is set by a knife swing that hit
  nothing, apply mouse turn to 47's yaw and a slow move from the move keys ourselves (or clear the bit after the
  first frames and check whether the walk clip overrides the swing), ini [Knives] SwingMove / SwingSpeedCmS.

## 2026-12-06 later: stage 2 (coordinator: LOS first, then ragdoll, visible knife, animation, sound)
- **Line of sight: PASS in game** (run16 02:27). The scene ray (vfunc 0x3c0, LosMask 2), chest (+140) to chest,
  starting 100 cm out: from 50 cm it hit 47 himself (probe hit/len 63/338 when he faced away). Test probes run on the
  game thread (from the test's remote thread the ray said "blocked" for everything). Clear to the guard in the open,
  the floor blocks, walls at 5-24 m around the C1_2 street. Player candidates behind walls are skipped, the enemy
  holds his throw.
- **The real knife kill: PASS in game.** 47's weapon in hand = item [hero+0x4c], group ref item+0xb9 ->
  ZITEMGROUPWEAPON (0x0fec827c), type +0xd9 == 6. That ref goes in a ProjectileHit block to the TLO message handler
  0x0fdf34d0 (sedative's test-hit call): the guard died before the Die fallback (kill path 1), death clip on screen.
  This is being.sdl's instant-death path (Strangulated -> Killed -> CheckBecomeRagDoll -> Dead: ActorDeadRef to 47,
  KillPerson to LevelControl), so kill credit / objectives should follow; ragdoll after the clip not yet seen on a
  screenshot. Without a knife in hand: Msg_InstantDeath post (did nothing on an idle guard, --nofallback 01:49) then the
  Die native.
- test_signatures + 0x0fdf34d0 (2 args): PASS. Lint clean.
- Next: visible knife (drop + per-frame transform fights the rigid body: 47's drop releases seconds after
  MSG_DROPITEM), throw animation, Shuriken_Throwing.wav.

## 2026-12-06
- Research + plan: `tasks/notes/throwing-knives.md` (f7b9047). BM player = hold G (ZHitmanActionThrowItem), collision
  damage kill; Eve = M11 0x10061651 (no throw under 1.5 m, finite knives, release on anim event 18).
- Stage 1 prototype: `plugins/c47menu/src/knives.rs` (feature `knives`, `[Knives]`, default off). Wired in lib.rs
  (kn_init), keys.rs (kn_key), overlay.rs (kn_frame, next to co_frame). No new engine calls (reuses coin's script-event
  post, sedative's scene store / resolve, restart's rs_kill).
  - Player: T + knife in hand -> nearest character in a 10 deg cone within 15 m gets Msg_InstantDeath after d/2000 s.
  - Enemy: scene int RR_KnifeThrower = his ref -> throws at 47 (1.5-15 m, cadence, damage, count, dodge).
    Hook sent to the airport-mission session (local_70d5235d...).
  - Test `tools/tests/test_throwing_knives.py` (enemy phase via export c47menu_knife_test_thrower, then player
    away / facing). **PASS in game 2026-12-06 01:07** (C1_2, muted headless; `--stock` = FAIL as expected):
    enemy 4 throws / 4 hits / 20 health lost / stops when told; player kills the faced guard at 285 cm.
    **Finding:** Msg_InstantDeath posted through [sysi+0x38fd] vfunc 0x64 does NOT kill on its own (export [11] = 2):
    the Die native fallback 0x0fe009c0 (0.25 s later) does it. So kills are the death clip, no ragdoll. Stage 2: find
    what the engine's own InstantDeath sender (0x0fdf53a8, a deferred message object, vtable 0x0fecb2c0) does
    differently, for the ragdoll.
    C1_2's street: facing away from the guard can still target someone else behind 47 (the test judges by target).
- Open (stage 2): visible knife + arc, line of sight, throw animations (BM UB_Throw_Item_Release_Straight /
  _Special/Throw_Knife via anm tools), Shuriken_Throwing.wav, knife leaves the inventory and drops at the victim,
  kill credit for rating, the RR_KnifeThrower scene-int path tested from a real level script (Kim Bo).
