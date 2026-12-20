# One investigator per thrown-item sound (FIXES: "one thrown knife drew ~4 guards"; "many guards still investigate")

Owner ask: a sound in range makes the nearby guards turn their heads to look. Only ONE of them goes to investigate.
Gunshots and alarms stay stock.

## What was there already
- Thrown items (throw_any.rs `noise_frame`) and the coin (coin.rs) land with `coin::sound_event`. It posts the script
  event Msg_Sound type 21 to every character with a script brain within NoiseCm (1500). It uses
  `[[sysi]+0x38fd]` vfunc 0x64 (brain, "Msg_Sound" 0x0fef2d90, &event), the way the engine does at 0xfdfda59.
- Guard.sdl `case 21` (rr_coin.py) runs this check: if the guard is idle, can't see 47 and `RRLureFree(x, z) == 1`,
  he walks over (Alert.SlowApproachAiming, prints RRCOIN).
- RRLureFree (rr_lure.py CLAIM, 4553982 + d89c7a2, 2026-12-15/16) claims the spot for 12 s within 3 m, using scene
  floats. That landed AFTER the playtest 029/030 reports, so those reports came from builds without any claim.
- Listeners were told in object-list order, so the claimer was whichever guard came first, often not the nearest.
  The others did nothing visible.

## What changed (branch of this worktree)
- **coin.rs `sound_event`:**
  - With `[Throw] OneInvestigator=1` (default ON, the owner asked for it), it collects the listeners (up to 32) and
    tells them NEAREST FIRST. The first idle guard who can't see 47 is therefore the nearest such guard, and he
    claims the spot.
  - Before telling anyone it sets scene int `RR_Glanced = 0`. After each post it reads it back. If the guard
    glanced, it records him and resets the value. This works because the post runs the script handler synchronously:
    the test shows 8 of 8 glancers read back, matching the RRGLANCE logs.
  - `GlanceMs` later (default 4000), `lure_frame` sends each glancer that is still alive Msg_Sound **type 28**.
    lure_frame runs from ta_frame, or from co_frame when throw_any is off.
  - It also sets scene int `RR_NoGlance` to `!OneInvestigator` on each type-21 sound.
- **Guard.sdl:**
  - rr_lure CLAIM: RRLureFree also sets scene int `RR_LureBy = iRefThis`.
  - New `RRGlance()`: if there is a claimer, he is not me, and `RR_NoGlance == 0`, then `LookAt(claimer)`, set
    `RR_Glanced = 1`, print RRGLANCE.
  - rr_coin: the "taken" branch calls `RRGlance()`. New `case 28`: `if (iStatus == 0) LookAt(0);` and musthandle.
  - The bullet-impact lure (rr_lure LURE, engine records) is unchanged: no glance there, because nothing would send
    type 28 to end it.
- **Head turn:** the losers look at the CLAIMER (TrackLinkObj.LookAt takes an object ref, not a position; there is
  no look-at-position native. The natives are LookAt, FaceObject, AimWeaponAtPos and AimWeaponAtThreat). The claimer
  walks to the spot, so they look toward it and follow him for GlanceMs.
- **ini:** `[Throw] OneInvestigator=1`, `GlanceMs=4000` (build_mod.py). `OneInvestigator=0` tells listeners in
  object order with no glance. The script claim still holds.
- **Thrown-item victims' screams (noise.rs `victim_drop`).** This is the sound path that still bypassed the claim.
  - A knife that hits someone makes the victim scream: Sound.dll pain (3) / die (7) records, which reach the hearing
    stub at 0xfdfd93f.
  - Stock Guard.sdl `case 7` (within 20 m) and repeated `case 3` call `Ctrl.ApproachCrimeScene` for EVERY guard
    who hears it. That is most likely F12 009's "one thrown knife drew ~4 guards".
  - throw_any.rs now records `TA_VICTIM = (victim tlo, game time)` at both hit paths (hit_frame, and the knife
    flight's kf hit).
  - For 3 s after the hit, ns_decide drops pain / die records whose emitter is that victim. The item's own type-21
    noise at the hit spot (posted the same frame) already sends the nearest idle guard to look, and the others
    glance.
  - The stub is now also installed when `[Throw] Enabled=1` and `OneInvestigator=1` even with `[Noise] Enabled=0`.
    Then it answers "stock" (2) for everything except this rule.
  - `c47menu_noise[11]` counts the dropped records.
  - Shots, other characters' screams, and screams after 3 s stay stock.
- **Test export:** `c47menu_throw_test_noise(x, y, z f32 bits)` fires noise_frame's landing (metal impact sound,
  then Msg_Sound 21) on the next frame. `c47menu_lure[8]`: sounds, told, glancers last / total, nearest cm,
  stop-looks sent, ini.

## Test: tools/tests/test_one_investigator.py
- C1_4 copy: the TEST install's C1_4 with Guard.sdl re-patched by the current CLAIM + rr_coin.
- The noise lands among the 8th-floor guard-quarters guards (spot about -4472, 800, 3281). 9 characters are told,
  7 of them within 5 m.
- Every character's distance to the spot is printed every 0.5 s for 14 s.
- Results, 2026-12-19:
  - **PASS 2 of 2** (and 2 of 2 again with the victim rule added, C47_LOW_PRIO=1, the worktree's own TEST install). Exactly one walker (GuardQ12, the nearest), one RRCOIN, 8 RRGLANCE = 8 plugin glancers, 8
    stop-looking messages. The others did not move (all within 0 cm of their start).
  - **--stock** (OneInvestigator=0): FAIL as expected. One walker, but it is GuardQ13 (330 cm), not the nearest
    (214 cm), because the old script claim still allows only one. No glances.
- Odd but harmless: GuardQ12 reads 214 -> 139 cm in the first 1.5 s, then 906 cm, then walks in at about 1.2 m/s.
  The first readings look stale (his post is about 8.5 m away). Worth a look only if positions matter elsewhere.
- Run: `python tools/tests/run_all.py one_investigator`, or directly
  `C47_LOW_PRIO=1 python tools/tests/test_one_investigator.py`.

## What is left / for the playtest
- **The head turn is not seen in the test.** Only the script call is checked (RRGLANCE + type 28). Eyes on: do the
  others visibly turn their heads to the walker and back about 4 s later? Does LookAt(0) leave anyone with a stuck
  head? If LookAt on a guard who already looks at someone (guard_chat) looks wrong, limit RRGlance to guards not
  in a chat.
- **Victim rule, live:** checked only through the rule export, because headless tests have no Sound.dll, so no
  scream records exist. In the playtest, knife a guard next to 2-3 others while unseen. Expected: one comes to the
  body, the others look over. If several still come, the emitter in the stub may not be the victim's tlo. Print
  `c47menu_noise[11]` (0 = never matched), or widen the rule to pain / die records within 3 m of the hit spot.
- **Owner question:** is "nobody else answers the death scream" too forgiving? The finder of the body still raises
  the stock body alarm.
- **Not checked:** the real 3D impact sound (Sound=1, Sound.dll). It might also create engine sound records. A
  sound=True run with `[Noise] Enabled=1` and `c47menu_noise_types` before/after a landing answers it.
- Regression run: test_throw_noise PASS, test_coin PASS.
- Not run: test_noise_stance and test_drop_sound. They need sound=True (audible) while the owner plays. Run them
  before merging, because the stub's install condition changed.
- Not run: test_hear_bark.
