# Flyer drop and casing lifetime (2026-12-19, FIXES lines ~90 and ~348)

## Casings: done (debris.rs cl_hook, ini [Menu] CasingLifeMul, default 4; 1 = stock; max 12)
- ShellDrop's runtime object (0x9c bytes, vtable 0xfecbef8; vfunc 0x1c = frame handler 0xfe20160) removes the casing
  (parent vfunc 0x368, arg 1) when it is older than 3.0 s (`fcomp qword [0xfeb8590]` at 0xfe20181) OR it is not among
  the 10 newest casings (serial [+0x98] vs the global counter 0xff05ef0, `add eax,-10` at 0xfe201c3 and 0xfe201d6).
  Both limits matter, so both are scaled.
- 0xfeb8590 is shared by 8 other places, so only this operand is re-pointed at a plugin-owned double (3.0 * N); the two
  counts become -(10 * N). Install checks the stock bytes first (else nothing is touched).
- tools/tests/test_casing_life.py: reads the patched code back in a running C1_2: lifetime 12.0 s, counts -40. PASS 2/2.
  The lifetime itself was not measured with real casings (read-back only).

## Flyer: not reproduced - already droppable (no code change)
- test_drop_flyer.py (C1_4, flyer picked up with MSG_PICKUPITEM, item menu -> flyer in hand, G): the flyer leaves the
  inventory and lies at 47's feet (within 1 m). PASS 2/2. The engine's MSG_DROPITEM also works on it directly.
- C1_4 scripts only read it (Item.GetRef "BrothelInvitation" in HallRoomFlyerGuard / Pimp; the Hitman script's
  SCR_PICKUPITEM only tracks FigureJade / BottleFoodpoison): nothing refuses a drop.
- Not covered: the real bartender flow (walk_c1_4 s_flyer cannot reach the bartender headless, "could not reach
  AsianBartender"). If the owner still sees it, ask for the exact steps (G tap vs hold, item menu vs context menu).
