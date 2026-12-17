# Knife damage buff (playtest 007): hand-over for account 2 (from re-weapons, 2026-12-03)

**Already fixed and committed on branch `re-weapons`: f0b4afe** (before the coordinator re-assigned this item).
test_knife_damage passes in game. Please review / merge that commit rather than start again. Free to change or
revert it. I will not touch the knife code again.

## Cause (measured in game, C1_2)
- An NPC's hit reaches its script as `SE_ProjectileHit` (being.sdl: `iHitPoints -= ev.damage`). The damage is
  computed in the track-link's conversion, HitmanDlc **0xfdfe170**, by the weapon's type (weapon +0xd9):
  - guns: `weapon vfunc 0x4e0(distance) x body-part factor (char vfunc 0x6c8)` (0xfdfe30b..0xfdfe325);
  - **type 6 = knives: `ftol(body-part factor)` alone** (0xfdfe3f1 `call [edx+0x6c8]`, then ftol). No weapon
    damage at all.
  - type 5: damage -1 (instant death). No hit info: -2.
- So nothing set on the knife ever counted: knife DamageMul x1 / x15 / x1000 and AmmoKnife NearDamage (ammo +0xdd)
  set to 10 all gave the same stabs to kill.
- The earlier "fix" (c47menu DamageMulAllRanges, 0xfdafa0f) only changes 0x4e0, which a stab never calls.
  test_damage only calls 0x4e0 directly, so it passed without proving anything about stabs.
- The 1-2 stab kills seen at stock are the instant kill (unaware / from behind). FUN_0fde8750 sends ProjectileHit
  with no hit info, and the script treats damage < 0 as instant death.
- Not the path: 0xfddf6f0 / 0xfddf800 is 47's OWN hit handler (MSG_SETHITPOINTS, "rOSD"). NPC health is the
  script's iHitPoints, not +0x3024.

## The fix in f0b4afe
- `plugins/c47menu/src/damage.rs` `kd_hook`: the 6-byte call at 0xfdfe3f1 becomes `call stub ; nop`. The stub:
  - `inc [c47menu_knife_hits]`
  - `push [esp+4]` (re-pushes the factor call's argument)
  - `call [edx+0x6c8]`, then `sub esp,4 ; fstp [esp]`
  - `push 0 ; mov ecx,edi ; mov eax,[edi] ; call [eax+0x4e0]` (edi = the weapon there: knife damage at 0 m =
    NearDamage x DamageMul via dm_hook)
  - `fmul [esp] ; add esp,4 ; ret 4`
- Installed in lib.rs inside the DamageMulAllRanges block (`mem.add(0x100)`). Setting: `[Menu] KnifeWeaponDamage=1`
  (0 = stock).
- `tools/build_mod.py`: knives DamageMul x15 -> **x3**. In game, x15 = 1 stab from the front; x3 = 2 (sometimes 1).
- Tests:
  - new `tools/tests/test_knife_damage.py`: 4 standing guards, from 4 sides, each must die within 4 started stabs,
    and the stub must be hit at least once;
  - `test_damage` now expects 9 for the knife (3 x 3). It FAILS on an install whose levels still have x15, until
    the levels are rebuilt.
- Pitfall: the first stub version forgot the re-push and `ret 4`, and crashed the game on the first stab.
