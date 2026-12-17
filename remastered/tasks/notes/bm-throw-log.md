# bm-throw - session log, newest first (design and BM findings: bm-throw.md)

## 2026-12-08: playtest 018 fixes (G reliability, tap, pitch, primed pose)
- **G "mostly does nothing" - not reproduced.** Probe (scratch, test-results/pt018/probe_g.py) with the owner's own
  playtest 018 c47menu.ini and real posted G messages, C1_2: knife / pistol / SMG / shotgun thrown every time, standing
  and walking, with or without the raise clip. The failures seen in the probe were all probe artefacts (no rifle in
  C1_2's giveall -> "Nothing of that kind"; the limo cutscene ~40 s in; QuickTake=0 opens the item menu and posted
  Enter / click did not take). Owner differences not covered: items taken through the item menu with the mouse,
  after a save / load (load_diff 018 shows duplicated items), C1_4.
  Hardening instead: held_wrapper no longer needs the in-hand item [h+0x4c] to be in the inventory list (a loaded
  item may not be; thrown anyway, why code 5); refusals record WHY (dbg[48]: 1 no hero, 2 hero ids, 3 empty hands,
  4 no group ref); a throw's MSG_DROPITEM the hero ignored is re-sent once after DropRetryMs 1200 (dbg[50]); the F12
  snapshot JSON gets "throw_g": [taps, throws, refused, held ms, presses eaten, drop fails, why, why5 count, retries,
  raises, pose replays, elevation x10, flight ms, v0, taps-after-raise, camera pitch x10]. **Next playtest: when G
  does nothing, press F12 right after** - throw_g says which check refused.
- **Tap:** the raise clip now starts only once G has been held TapMs (was: on the press, so a tap played the raise
  and then the drop). test_throw_g C: taps +1, raises +0, clips +0.
- **Primed pose:** the raise clip (49..57) ended after ~0.5 s and the arm fell (probe screenshots). HoldPose=1
  replays frames RaiseTo-HoldFrames..RaiseTo every frame while G is down (from HoldAfterMs 250 after the raise);
  screenshots at 2.3 / 3.8 s show the arm still wound back. test_throw_g A: 60 replays in 2.5 s.
- **Pitch:** the camera's view matrix (first_person.rs c47menu_fpview row 0, all views) gives the pitch: 0 deg at rest
  in the shoulder view, +13.6 / +27.3 after 300 / 600 posted mouse counts up. Elevation = pitch + LiftDeg 12 (-60..75).
  Speed = what carries MinCm..MaxCm (by charge, from 47) on flat ground at LiftDeg (bisection), so a level camera
  throws as far as before. The parabola is traced with the scene ray in 1/30 s steps: floor / ledge = landing; a wall
  = WallBackCm short, ground below. fly_frame now sends the traced launch velocity (solving launch -> spot threw an
  up-throw that hit a wall DOWN at the wall's foot). Targets: a lob more than 220 cm above a guard's feet at his
  distance passes over him; hit time = the parabola's time there. test_throw_g B: camera 27.3 -> 39.2 deg, the
  pistol rose 241 cm over the launch (level throw: 43).
- **Range origin fix:** the speed is solved for (range - 40 cm) since the throw leaves 40 cm ahead (first version
  threw 40 cm long; test_throw_hits leg case caught it).
- Tests: test_throw_g PASS (--stock FAIL as expected); test_throw_any, test_throw_arc, test_throw_noise PASS;
  test_throw_hits arm / leg / chest PASS (alone; with 5 games at once its knife pick failed once). lint clean.
- BM clip port feasibility: bm-throw.md section 8 (about 2-3 days for a standing throw; walking while primed = open).

## 2026-12-07 (throw-debug, 2nd window): flight arc SOLVED with the debugger
- **How a dropped item's body moves (V, breakpoints + memory):** item component "ZGEOM_QRigidBody" (vtable
  0x0febc95c) takes messages by vfunc 0xc(0x80, &arg, id) and hands them to a separate dynamics object (vtable
  0x0fece324, +8 = the item, not reachable from the item; init 0x0fe66820 interns its ids at +0x10..+0x2c: Activate
  +0x20, SetVelocity +0x24, SetSndInfo +0x28). Its handler 0x0fe677f0: SetVelocity -> vfunc 0x58 = 0x0fe671b0. The
  body is Verlet: 4 particles at [[dyn+0x50]+0xf] + i*0x39 (i 1..4; +0xc position, +0x18 previous). SetVelocity sets
  previous = rotB * rotA^-1 * (p - centre +0xb8) + centre + (posA - posB) (arg = rotA 3x3, rotB 3x3, posA, posB,
  dt; dt unused). Measured by writing previous = p - 20 cm up: 18.1 cm the first frame, then -1.8 cm/frame^2
  (one step per frame; gravity ~1620 cm/s2 at 30 fps); horizontal drag ~1.1 % per frame (k 0.989).
- **Why the 2026-12-07 attempt did nothing:** item vfunc 0x248("ZGEOM_QRigidBody", 1) = 0x244 + flags: it ADDS a
  new component (ours had +0x1c = 4, a fresh body). The dropped knife held two QRigidBody components; only the one
  47's drop made gets Activate. A SetVelocity to any other never reaches the moving body.
- **Fix (throw_any.rs):** a jmp at the drop's epilogue 0x0fd9e8cf (after its last rb message SetSndInfo; 6 bytes
  pop edi/esi/ebx, mov esp ebp, pop ebp + ret 4, checked) to a stub that records edi = the drop's component (with its
  geom ref +0x38 = the item's ref). A miss now drops the item at the launch point by his hand (drop_spot, chest height
  40 cm ahead), and on the first frame it is out of his hand fly_frame sends SetVelocity {I, I, 0, v dt, dt} to that
  component: v ballistic to the landing spot in dist / SpeedCmS (min 0.25 s), gravity 1620, drag-compensated.
  Probe: a full throw flew 14 m in an arc (172 cm high) and came to rest 59 cm from its spot. Hits (a target on the
  line) are unchanged: the item still drops at the victim's feet after the hit. ini [Throw] Arc=0 = stage 1 (appears at
  the spot). The noise now comes 0.43 s later (the drop's let-go).
- **Tests:** new tools/tests/test_throw_arc.py PASS (knife: one SetVelocity, 4+ frames in the air between 47 and the
  spot, rests 95 cm from it; --stock = Arc=0 FAIL as expected). test_throw_any PASS, test_throw_hits --case=chest
  PASS, test_signatures PASS (+ the component's vfunc 0xc line), lint clean.
- **Engine kill through a real throw:** test_throw_hits --case=late PASS: waits until no character is in sLeaveCar,
  picks one standing still (AreaGuard.Guard), walks to ~3.3 m, throws: zone chest, engine kills +1, swallowed 0, Die
  fallbacks 0, he dies and ends in Being.SleepForEver. (Its ini widens ChestCm 60 / LegPct 99: the turn is ~2 deg off
  and a wall behind him cut the throw to 419 cm; the case judges the kill, not the aim.)
- **Not run:** test_throw_noise dies in headless capture_log before any throw (`struct.pack("<I", listener.hwnd)`:
  the LogListener window was not made, ctypes OverflowError on CreateWindowExW arg 11), every run; a harness issue
  after the main merge, not throw code. The landing noise's +0.43 s is therefore untested.

## 2026-12-08: knife kill on "idle" guards SOLVED with a debugger (branch throw-debug)
- **Cause (V, live breakpoints, muted lockstep C1_2):** the "idle door guard" of the tests is a
  `BlueLotusNegotiator` still in C1_2's limo state **`C1_2_BlueBase.sLeaveCar`** (~30-40 s after level start;
  test_checkpoint's wait_limo knows this window). That state sits in a latent wait for `CutSequence_End` (VM state
  [ctx+0xff] = 4, awaited event name at [ctx+0xb1]) and its handleEvent has only `CutSequence_End` + an EMPTY
  `UnknownEvent`. So SE_ProjectileHit is matched to that empty handler and dropped; being.sdl never sees it (a bullet
  does nothing there either: stock behaviour). Nothing was wrong in the converter or the block.
- **Trace:** converter 0x0fdfe170 runs for the guard (blk = 0, 0, HitmanGround 0x4046a, knife group ref) ->
  post at 0x0fdfe514 = [[sysi]+0x38fd] vfunc 0x64 = gsc 0x0fbf69e4 -> ctx vfunc 0x44 (gsc 0x0fc19a8x: queue the event;
  dropped if [ctx+0xff] == 6) -> queue loop 0x0fc19b74: handler index = lookup 0x0fc150d9([ctx+0x75] = the CURRENT
  STATE's handler table, name), -1 -> UnknownEvent index [ctx+0x95] -> 0x0fc1ca54 (pc = [ctx+0xd3] + offset,
  [ctx+0xf9] = 1) -> run the VM (interpreter 0x0fc16efe, opcode dispatch 0x0fc16fdc: eax = opcode, esi = pc + 1,
  ebx = ctx). Idle guard: one opcode, 0x84 (end) at code offset 0x7943 = the empty UnknownEvent. **It is synchronous:**
  the whole handler (being.sdl's "strangulate proj", Die native 0x0fe009c0, "str anim", Strangulated) runs before the
  post returns. InheritedHandler / parentHandler are resolved at compile time (gsc 0x0fc0cd0b is the compiler).
- **Control:** the same guard after sLeaveCar (state `C1_2_BlueLotusNegotiator.Begin`), the same block (sedative's
  test export): "strangulate proj", DIE, Strangulated -> Killed -> Dead -> `Being.SleepForEver` = the engine's own
  kill (ragdoll via CheckBecomeRagDoll, ActorDeadRef + KillPerson). C1_4's DoorGuard passes unknown events on
  (DenyAccess and the class handler), so he is not affected.
- Brain context fields seen: +0xb9 current state name ("Class.state"), +0x89 class name, +0x75 state handler
  table (+0x4 its name "X.state.handleEvent", +0x38 / +0x3c entries), +0xb1 awaited event of a latent wait.
- **Fix (throw_any.rs send_hit):** right after the post, a chest hit with +0x76e == 1 = engine kill (dbg[38]);
  still alive = swallowed by his script state (dbg[39]) -> the Die fallback on the next frame (was: 0.3 s later for
  every hit). test_throw_hits --case=chest PASS (its C1_2 guard is in sLeaveCar: swallowed +1, Die +1) and now
  checks the hit is classed. Scratch debugger (DR0-3 on all threads, own attach thread): outside the repo, in
  C47-wt/throw-debug-tmp/dbg.py + probe1.py / probe2.py (`--wait` = until he leaves sLeaveCar, `--direct`).
- Open: a test of the engine kill through a real THROW (the guard walks off after the limo; needs a still target
  after ~40 s). Flight arc: not started this session (usage limit).
## 2026-12-07: stage 4 (guards secure loose guns), branch throw-stage4
- **Rule (C47's own; BM's is in undecoded mission scripts):** plugin secure_gun.rs scans every 0.5 s for loose guns (VT_ITEM
  wrappers under a level group, weapon group type 1..4). Guns lying at level start / after a load, and guns already secured,
  are ignored (forgotten when 47 picks one up or it moves 1 m). A gun must lie still ~1 s and not belong to disarm.rs.
  The nearest living character within [Throw] SeeCm 800 (scene ray clear, or within 2.5 m) gets Msg_Sound type 25 (spot);
  Guard.sdl (tools/rr_secure.py, after rr_coin) accepts only when idle (iStatus 0, 47 not his target) and answers scene int
  RR_SecAck. One offer at a time, one guard per gun; a silent character is skipped 20 s.
- **Guard walks:** RRSecureGun (walk, Crouch_Down, RR_SecPickReq) -> plugin carries: rigid body removed, re-parented under his
  group (disarm.rs pickup call), local pose (0,100,30) so it rides at his chest; 47 cannot take it; saves.rs does not list
  it -> RRSecureStore (walk to storage, crouch, RR_SecPutReq) -> plugin puts it back under the gun's old level group at
  his feet (lState 7, 0x4c4, 0x160, 0x120), ignored from then on. Carry > 60 s or guard dead = put down where he is.
- **Storage spots:** rr_secure.STORAGE[level tag] = [(x,y,z)], nearest to the gun; EMPTY for every level now (needs
  walkthrough picks); fallback = his post (GuardPoint). Test uses the fallback.
- **Test test_throw_secure (C1_2, muted, lockstep): PASS; --stock (Secure=0) FAIL.** Offer ~2 s after the throw, pickup ~5 s,
  put ~9 s. The nearest idle character was the door guard himself (but check s[7]: other characters stand near).
  Pitfall: an idle guard's TLO +0x7d2 is 0 (holstered), so the plugin cannot filter on "has a gun".
- **Finding:** a gun put down at the C1_2 test post (a gentle slope) rolled ~5.5 m in a second even without waking a rigid
  body of my own (lState 7 does it); real storage spots must be on flat ground.
- **Not done / limits:** saves: a gun still carried when a save loads is gone (~10-20 s window); secured guns on the floor
  are ordinary level items (witems). test_saves_uzis not run (the feature is off by default there). The whole-level script
  compile (test_guard_patch_stack, ~7 min) not run with rr_secure. No pickup anim (Crouch_Down/Up only), no storage spots yet.

## 2026-12-07 late: flight arc attempt (reverted, not working)
- **SetVelocity (V, disassembly of the death drop 0x0fdf6550 at 0x0fdf68de..0x0fdf69d2):** after events 1 / 2 /
  "Activate" / "SetSndInfo", rb vfunc 0xc(0x80, &arg, id) with id = [[sysi]+0x59] vfunc 0xf8("SetVelocity" 0x0fef2900,
  file 0x0fef1914, line 0x51e); arg at ebp-0x94 = { rotation A 3x3 (copied from the remembered hand +0xaa4), rotation
  B 3x3 (the hand now), position A (+0xa98), position B (hand now, then += (0,1,0) * dt * [0x0feb0ea0]), dt (game
  time since death) } = 0x64 bytes. rb = item vfunc 0x248("ZGEOM_QRigidBody" 0x0fee17cc, 1).
- **47's drop lets go 400-433 ms after MSG_DROPITEM** (measured: drop_spot's 0x160 hook fires for the item; the item
  then appears at the registered spot).
- **Tried:** drop at a launch point 60 cm ahead at chest height (150 cm), then on the frame drop_spot placed it, the
  message above with identity rotations, A = launch, B = A + v dt, v ballistic to the landing spot; dt 50 ms once, and
  dt 1000 ms on 5 frames. No effect at all: the item fell straight down from the launch point (top 162 cm, landed
  ~60 cm in front of 47). So either the wrapper's rigid body ignores the message after Activate, the arg is read
  differently than decoded, or a different object needs it. Reverted (it would drop items at 47's feet).
- Next for the arc (RE): break on rb vfunc 0xc for the death drop's SetVelocity in a debugger and compare the arg and
  rb with ours; or look at the QRigidBody message handler for "SetVelocity" (find xrefs to the 0x0fef2900 string /
  the id) to read which fields it uses.

## 2026-12-07 late: the knife kill on idle guards - converter RE (not solved)
- **Converter 0x0fdfe170 (V, decomp + disassembly):** no condition that could reject the idle guard. With hit-info
  ptr block[0] it first aims (vfuncs 0x6c0 / 0x904); then, if he has a brain [+0xa43] and is not dead (+0x76e != 1):
  ecx = block[2] (shooter, HitmanGround) -> ref resolver 0x0fdf3380, none = "Unable to locate shooting person" and
  return; the weapon block[3] -> resolver; weapon type +0xd9: 5 = no damage, 6 (knife) with no hit info = Damage
  -2 (instant), 6 with info = the zone factor, else gun damage. Hit anim name = tlo vfunc 0x6c4(&zone, instant,
  weapon), copied into SysMem ([0x0feb0008] vfunc 0x2c); then ALWAYS [[sysi]+0x38fd] vfunc 0x64(brain,
  "SE_ProjectileHit", &event) - event = pos3, dir3, Damage, owner, Hitanim*, AmmoType, LinkNum (11 dwords). The TLO
  handler 0x0fdf34d0 calls it for msg [+0x899] whenever the brain exists (no other check on that path).
- **Script chain (C1_2 door guard = RedDragonMember extends AreaGuard extends Guard extends ArmedPerson extends Man
  extends Being):** every level passes SE_ProjectileHit / unknown events on (RRSpeech's handler, AreaGuard.Guard's
  UnknownEvent, Guard.sdl's RR quip -> InheritedHandler, Armed / Man UnknownEvent) to being.sdl's global handler,
  which on Damage < 0 prints "strangulate proj", Strangulated, Die, PlayAnimSegment(Hitanim).
- **Measured:** DieMs=0 (no fallback): the door guard is still alive 20 s after the knife hit. On test_coin's level
  (script prints captured: RRCOIN from the same throw's landing noise) a chest hit on the ~3 m character printed no
  "strangulate proj". So being.sdl's branch is not reached for idle characters, while knives' test kill (an active
  guard) works with the identical block. Unexplained.
- **Posting the event myself** (test export, removed again): every variant crashed the game (static Hitanim string;
  SysMem string; hit anim via vfunc 0x6c4 - even the preparation alone crashed; a no-op control did not). Not
  localized; needs a debugger session (breakpoint on 0x0fdfe170 / the vfunc 0x64 post for an idle vs an active
  guard, to see whether the converter runs and what the script engine does with the event).
- Kept: ini [Throw] DieMs (300; 0 = no fallback), test_throw_hits --nofallback / --coinlevel / --log / --ini=K=V /
  --alert.

## 2026-12-07 night: stage 3 (landing noise); the knife kill on idle guards (coordinator's request)
- **Noise: PASS.** When a thrown item lands (a miss: throw length / SpeedCmS after the release; a hit: at the hit)
  everyone within [Throw] NoiseCm (1500, 0 = off) gets coin.rs' Msg_Sound with NoiseType (21 = the coin's), so
  Guard.sdl's rr_coin patch answers it. coin.rs' landing loop moved into `sound_event(nv, spot, radius, type)` (coin
  calls it too; test_coin PASS). build_mod patches Guard.sdl when `coin` OR `throw_any` is on (needs
  script_size_limit). test_throw_noise (test_coin's level, invisible, a pistol ~8 m, no target): 10 told, RRCOIN
  logged, the door guard walked from 311 cm to 4 cm of the spot; --stock FAIL as expected. test_throw_any,
  test_throw_hits PASS after the change.
- Pitfall: in test_coin's level two characters stand ~3 m from 47 (not the door guard, who is ~11.5 m off); the test
  picks the character nearest 12 m and shifts the target search 300 cm aside (c47menu_throw_test_lat).
- **Flight arc: not done.** The item appears at its spot when 47's drop lets go (drop_spot). A real arc = start the
  drop at the hand and replace the rigid body's "SetVelocity" in 47's drop 0x0fd9e2a0 (disarm-pickup.md: the death
  drop's sequence ends with SetSndInfo / SetVelocity) with a ballistic velocity; the release delay after
  MSG_DROPITEM must be measured first. Needs RE: proposed as its own step.
- **Knife kill on an idle guard (coordinator: try knives' ProjectileHit before Die):** that IS the first path:
  send_hit's block is byte-for-byte knives.rs knife_hit's (no hit info, HitmanGround, the held wrapper's +0xb9 group
  ref 0x404bb, type 6), sent to the TLO handler 0x0fdf34d0; Die only 0.3 s later if he still lives. Results:
  test_throwing_knives on this build still PASSes with the engine kill (kill path 1; his guard had walked up to
  120 cm after the enemy-thrower phase). On the idle door guard: Die fallback every time, also after 4 s of
  knives' thrower export (--alert; he stayed at 291 cm). being.sdl kills on any negative damage with no distance
  check and AreaGuard's Guard state passes unknown events to the parent, and the idle door guard DOES handle script
  events (the rr_coin Msg_Sound lured him). So the event most likely never reaches the script as an instant death:
  next = the converter 0x0fdfe170's conditions (RE). The knives level has no script log, so "strangulate proj"
  (being.sdl's print) could not be checked (--log flag left in test_throw_hits for a testcopy-built level).

## 2026-12-07 evening: stage 2 done (hits)
- test_throw_hits PASS (arm: zone 2, limb hit, lives, knife 98 cm from him, taken back; leg: zone 3, limb hit, lives;
  chest: zone 1, kill, knife 99 cm from him, taken back). Each case in a fresh game (after a limb hit the guard reacts
  and walks off). --stock FAIL as expected. test_throw_any PASS again (its "new item" filter now also matches the model: the knife and pistol now land at one spot in front of the guard).
- **Open problem 2 fixed:** the item was dropped 40 cm in front of the victim, inside his body: MSG_DROPITEM then
  never let go (the knife stayed in 47's inventory, parent ROOT). Dropped 100 cm in front of him (min half the throw)
  it lies in the world. The drop still waits until after the hit.
- **Open problem 1 worked around:** a chest hit that has not killed him 0.3 s later calls the Die native 0x0fe009c0
  (dbg[31]). Limit: Die = death clip only, no ragdoll and no kill credit (the same as knives.rs' fallback). The
  engine's own knife ProjectileHit does not kill an idle AreaGuard (not even sedative's test export); not decoded.
- Take back: the stock pickup needs 47 at the item (within ~60 cm), and it goes to the inventory, not the hand.
- Limb damage itself is not measured (the idle guard shows no health change we read); the test checks the hit is
  sent with hit info and that he lives.

## 2026-12-07 later: stage 2 WIP (hits) - superseded by the entry above
- Built: throw_any.rs target search (first living character within ArmCm 60 of the throw line, up to ReachCm past the
  landing, LOS), zone (off > ChestCm 25 = arm, along > LegPct 80 of the throw = leg, else chest), knife hit sent after
  the flight time: chest = ProjectileHit with no hit info (engine instant kill, knives.rs knife_hit's block), limbs =
  with hit info at the limb (engine picks bone/zone, knife damage = zone factor). Non-knife items: no damage. With a
  target the item drops only after the hit (hit_frame), at the victim's feet. knives.rs kn_key: T off while throw_any
  is on (coordinator OK). ini keys SpeedCmS / ReachCm / ArmCm / ChestCm / LegPct in build_mod.
- Test tools/tests/test_throw_hits.py (C1_2 door guard ~2.85 m; flags --chest-first --diag --noanim --miss --direct
  --close). Results so far: targeting and zones work (arm: zone 2 off 48 cm; chest: zone 1).
- **Open problem 1:** the chest knife kill does not kill this idle guard: not even sedative.rs's own test export
  c47menu_syringe_test_hit(guard, 0x404bd) (the same block knives.rs uses) kills him, at 285 cm or 137 cm. The
  converter 0x0fdfe170 posts SE_ProjectileHit unconditionally and being.sdl treats damage < 0 as instant death; the
  knives test kills the same guard only after he was alerted (he had walked up to 47). Suspect: his idle state
  (AreaGuard.Guard -> Guard.sdl) does not reach being.sdl's handler. Next: check Guard.sdl state Guard (line 627)
  and the AreaGuard chain for SE_ProjectileHit; or fall back to the Die native 0x0fe009c0 after 0.25 s (knives' Die
  fallback: no ragdoll, no kill credit).
- **Open problem 2:** after a hit the thrown knife ends up back in 47's inventory (parent ROOT), hand empty, even though
  the drop is sent after the hit while it is still in his hand. A throw that misses drops fine (--miss).
- Test pickup (c47menu_throw_test_pickup) only works near the item (from 12 m it did nothing).

## 2026-12-07: stage 1 done (5ae5498 on 480f22d)
- `plugins/c47menu/src/throw_any.rs`, feature `throw_any` (off), ini `[Throw]`. Hooks: keys.rs (ta_key after the pad's
  keys), overlay.rs (ta_frame), lib.rs (ta_init; drop_spot installed when [Throw] is on).
- G (the mod's DropItemInHand) is eaten in missions; the hold is timed in game time on the game thread. Tap < 200 ms =
  MSG_DROPITEM (stock drop at his feet). Hold = charge (full at 800 ms); release = MSG_DROPITEM with drop_spot told
  the landing spot 300..1500 cm ahead, cut 60 cm short of a wall (scene ray, mask 2), on the ground under the spot
  (a ray down from chest height). Knife-swing frames 49-57 (slow) as the raise, 57-72 as the release.
- **Finding:** a spot at 47's foot height on higher ground (C1_2's steps) made the item vanish from the world after
  drop_spot placed it (fell through the floor). The downward ray fixed it.
- **Test pitfall:** quick keys need QuickTake=1 in a test ini (the default only highlights in the item menu), and
  after a throw the next quick key can take nothing for a few seconds (47's drop still playing).
- test_throw_any (C1_2, muted, lockstep): PASS x3 (knife full charge lands 2 cm from its spot, pistol at charge 500
  lands 5 cm from its spot, SMG tap at 47's feet); --stock FAIL as expected. Limit: in the test spot both throws hit
  the same wall at ~6.4 m, so the charge-to-distance link is checked by the exports, not by two distances.
- Next (stage 2): knife hits (head/chest kill, limbs damage, the knife stays at the body), other items knock.
  Then disable knives.rs' T throw while throw_any is on (a one-line check in kn_key; knives is another session's module).
