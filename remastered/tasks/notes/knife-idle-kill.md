# Knife kills on idle guards: the engine's death (ragdoll, kill credit)

FIXES (playtest 017): "Knife kills on IDLE guards don't reach being.sdl's instant-death branch (no ragdoll, no kill
credit; Die fallback)". 2026-12-20, c47menu throw_any.rs send_hit, [Throw] WakeIdle (default 1).

## Cause (found 2026-12-08 with a debugger, bm-throw-log.md; this session confirmed it and fixed the result)
- The converter 0x0fdfe170 is fine: it builds SE_ProjectileHit for idle and active guards alike and posts it
  (0x0fdfe514 -> [[sysi]+0x38fd] vfunc 0x64 = gsc 0x0fbf69e4 -> queue 0x0fc19a8x -> loop 0x0fc19b74).
- The queue loop looks the event up in the CURRENT STATE's handler table (VM [ctx+0x75]); not found -> that state's
  UnknownEvent ([ctx+0x95]) -> 0x0fc1ca54 runs it. C1_2's characters spend the first ~30-40 s in the limo state
  `C1_2_BlueBase.sLeaveCar` (a latent wait for CutSequence_End) whose handleEvent has an EMPTY `UnknownEvent`, so the
  hit is dropped there and being.sdl's class handler (SE_ProjectileHit, lines 641-683: "strangulate proj" ->
  Strangulated -> Killed (CheckBecomeRagDoll) -> Dead (ActorDeadRef, KillPerson, rr_stats' RR_StK*) -> SleepForEver)
  never runs. Bullets do nothing there either (stock). Any state with an empty UnknownEvent does the same.
- The dispatch is synchronous: dead right after the post = the engine's kill; still alive = swallowed. The old code
  then used the Die native 0x0fe009c0 (death clip, +0x76e = 1): no ragdoll, no Dead state = no kill credit.

## Fix
send_hit, a swallowed CHEST hit with WakeIdle=1: `saves::set_state(t, "Being.Idle", exact)` (gsc switchState
0x0fc1c55e; Being.Idle is empty and has no handleEvent of its own, so the class handler answers) and post the same
block again (still synchronous). Dead now = the engine's own instant death (dbg[64] woken, dbg[65] engine kills);
still alive -> the Die fallback as before. Limb hits are left alone. ini text: build_mod.py [Throw] WakeIdle.

## Tests (2026-12-20, lockstep, muted, hidden desktop)
- `tools/tests/test_knife_idle_kill.py`: a real G throw (chest) at (1) the nearest character still in sLeaveCar and
  (2) after the limo, an AreaGuard.Guard ~3.9 m off. Both: no Die fallback, dead, 16 ragdoll particles, the kill
  scene ints (RR_StKGrd + Civ + Tgt) +1, script in Being.SleepForEver. PASS 2 of 2 runs.
- `--stock --case=idle` (WakeIdle=0): swallowed +1, Die fallback +1, no ragdoll, kill ints +0, script still in
  sLeaveCar -> FAIL as expected.
- `test_throw_hits.py --case=chest` PASS (swallowed +1, no Die fallback now, knife by the body and taken back).
