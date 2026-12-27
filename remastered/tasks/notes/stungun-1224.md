# stungun-1224: the stun gun puts people to sleep (job J24; branch stungun-1224)

## What the stock game does (HitmanDlc at 0x0fcc0000)

- `CloseCombatStungun` is a weapon group with Hands 1 (+0xd9), so it goes the pistols' way. The hero's weapon update
  (vfunc 0x88c, 0x0fde6f70) queues a shot on FireWeapon, aims the arm (vfunc 0x758), and when the aim is reached the
  callback 0x0fdf2270 jumps to hero vfunc **0x818 = 0x0fde3030** ("fire": item state 5, sound, hero +0x2f80 = now).
- No projectile leaves it, so nobody gets a ProjectileHit: 47 holds out his arm and nothing happens (playtests 030, 042).
- In the stock levels that have one (C0_1, C5_1, C5_2) it has HeroCanPickup 0: in the built C5_1 with `giveall` the item
  menu shows "Stun Gun", but clicking it left 47's hand empty (test run 12-24 03:16). The armory import
  (rr_armory_groups.py SECRET) sets it to 1; the owner's playtest 042 has the armory on, all 13 missions with it.
  **With `armory = no` (features.ini, the release) 47 cannot hold it**, so there this feature has nothing to act on.

## What the mod does (plugins/c47menu/src/stungun.rs, [Stungun], feature `stun_gun`)

- A wrapper on hero vtable slot 0x818. After the engine's own fire, with a group named *stungun* in hand: the nearest
  living character within RangeCm (300), ConeDeg (45) either side of 47's facing, at most 120 cm higher or lower, and with no
  wall between the two chests (scene ray, mask 5 = walls only; WallCheck).
- He gets the syringe's hit: sedative.rs `sd_sleep_hit` sets RR_SedHit = 1 and sends the engine's ProjectileHit from 47
  (track-link message handler 0x0fdf34d0). rr_sleep.py's being.sdl takes the flag inside the call -> asleep, recorded as
  sedated. The syringe's doses are not used. sedative.rs only gained this entry (and `record`, cut out of `sd_tick`).
- Damage -1 ("goes down at once") needs weapon type 5, and the fall clip Die_Poison needs a name with "Poison" (hit builder
  0x0fdfe170, clip chooser 0x0fd9c1f0). The stun gun's group shows type 5 and that name only during the call, then gets its
  own values back (the test checks this). No Die_Poison on the victim's skeleton: Die_Carrot, the wire's longer clip.
- Without the sleep path (syringe off, or TargetPolicy not 2) it does nothing: damage -1 would kill.
- "Alive" means what it means for the syringe: the engine's dead flag is set (a ragdoll: drag, clothes, guards find him),
  but no death is reported (no OnDead, ActorDeadRef or KillPerson) and the rating counts him as sedated. A later hit kills him.
- A mission target sleeps too, as with the syringe; his objective waits for the finishing shot.

## Proof (tools/tests/test_stungun.py, built C1_4 + the armory's stun gun)

Four cases on guards that are awake, one click each; every shot must reach the fire hook. Final run 12-24 04:55: PASS.
- Wall between them (blocked at three heights, from both sides), 5 m away, and 1.5 m away but facing away: nobody goes down.
- 1.5 m in front: only he goes down, RRSEDATED, sedated +1, both syringe doses left; no death reported in 12 s; then a hit
  from 47 finishes him (RRSEDKILL, RRDEADSTATE), so he was alive until then.
- In the runs looked at in detail all four cases used the same guard (RedDragonMemberStafetVipBalcony).
- Sabotages (mutate.py), all red: Enabled=0, [Syringe] TargetPolicy=1, RangeCm=600, ConeDeg=180, WallCheck=0.
- test_syringe, _c1_4, _sleep, _sleep_saves, _target: 5 of 5 pass. test_signatures: 0 mismatches (rows added for hero 0x818
  and character 0x47c).

## Open

- The victim plays the engine's strangling sound (*DieStrang*, being.sdl's damage -1 branch), as with the syringe.
- Ammo is not looked at (the test fired four times; what an empty magazine does was not tried).
- The arm animation from Contracts is a separate job.
- Not looked at by eye: the test's camera stands against a wall, its picture does not show the man on the floor.
