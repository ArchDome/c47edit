# Alert levels + blown-disguise memory (feature `alert_levels`, default off) - compile-checked 2026-12-02, NOT run

Research: tasks/notes/re-gameplay-upgrades.md ranks 2 and 6 (branch re-objectives). Branch `noise`, on top of
`noise_stance`.

## Design

**Level** = scene int `RR_AlertLevel`: 0 calm, 1 on edge, 2 alarm / lockdown. It is kept by c47menu `alert.rs` on the
game thread (SwapBuffers hook, every 15th frame).

**What raises it.** The counters the scripts already keep (rr_stats.py, part of the `rating` feature) and noise.rs:

| event | `[Alert]` keys | result |
|---|---|---|
| a body found (`RR_StBodies` rises) | `Level1Bodies` 1 / `Level2Bodies` 3 | level 1 / 2 |
| an alarm (`RR_StAlarm`) | `Level2Alarms` 1 | level 2 |
| a guard heard 47's loud shot (noise.rs `AL_SHOTS_HEARD`, `noise_stance` on) | `Level1HeardShots` 1 / `Level2HeardShots` 3 | level 1 / 2 |
| a guard saw through a disguise (`RR_DressSeen` from the scripts, or a new `RR_StWit` while disguised, `BlowOnWitness=1`) | | level 1 + that outfit is blown |

**Cooldown.** One step down after `Level2CoolS` 120 / `Level1CoolS` 300 s without a new event (0 = never). The last
event's game second is scene int `RR_AlertAt`.

**Save / load.** Level and timer are scene ints, so F5 / F9 / respawn restore them with every other RR_ scene value;
saves.rs keeps what differs from the level start, and nothing changed there. After a load the counters go back too:
the plugin sees a lower count and resyncs without raising.

**What the level does:**
- **Suspicion meter** (needs `Suspicion=1`): rise rate × `Level1Suspicion` 1.4 / `Level2Suspicion` 2.0 (× `BlownSuspicion`
  3.0 in a blown outfit). This is suspicion.rs `rate()` × `al_suspicion_factor()`.
- **Guards** (rr_alert_levels.py; needs `guard_small_talk` + `script_size_limit`):
  - Any guard who sees 47 in a disguise within `RR_AlertRange` cm for `RR_AlertSpotMs` sees through it.
  - Half-way through, he shows a hint ("A guard is looking at your disguise closely - keep your distance.").
  - Then: "A guard saw through your disguise!", NewTarget + AttackTarget, and `RR_DressSeen = 1`.
  - The plugin writes the numbers:

    | situation | range / time |
    |---|---|
    | level 1 | `Level1Range` 500 / `Level1SpotMs` 4000 |
    | level 2 with `Lockdown=1` | `Level2Range` 800 / `Level2SpotMs` 1500 (level 2 without lockdown uses level 1's) |
    | a blown outfit | the bigger range / `BlownSpotMs` 800 |
    | calm | range 0 = stock behaviour |

  - Polls are the small-talk hook points (`RRBarkPoll()`), like rr_enforcers_all. It stacks with enforcers_all.
- **Toasts** (`Messages=1`): 43 on edge, 44 lockdown, 45 calmed down, 46 disguise blown.

**Blown-disguise memory.**
- The outfit names live in plugin memory (8 slots), cleared when a new mission starts (new CUI).
- `RR_DressBlown` = 1 while 47 wears one.
- **F5 / F9:** saves.rs is the saves session's, so it is not edited here. The saves session should call:
  - at save: `c47menu_alert_blown(i, out32)` for i = 0.. until it returns 0, and store the names
  - after a load: `c47menu_alert_blown_restore("")` (clear), then `c47menu_alert_blown_restore(name)` for each
- Until that is wired, a load keeps the current list. That is harmless within one mission; a restart / new mission
  clears it.

**Test exports:**
- `c47menu_alert[12]`: frames, level, raises, cooldowns, blown count, wearing blown, last event second, bodies /
  alarms / shots seen
- `c47menu_alert_force(level)`
- `c47menu_alert_blown`, `c47menu_alert_blown_restore`

**Files:**
- alert.rs (new)
- suspicion.rs (one factor in `rate()`)
- noise.rs (shot counter)
- overlay.rs (`al_frame` + 4 toasts)
- lib.rs (module + `al_init`)
- tools/rr_alert_levels.py (new)
- tools/build_mod.py (script chain after enforcers_all, locale lines, [Alert] ini, plugin gate)
- mod/features.ini (`alert_levels = no`)

**GSC notes.** Int-to-float goes through a float variable (`float f = iX;`) and every condition is a separate if.
Verify the script compiles: `compile_check.py` on a build with the feature on, MISSING must be 0.

## Tests to run (game slots; RUN_ALONE)
- **`python tools/tests/test_alert_levels.py --static`:** script patch on clean C1_2, alone and with enforcers_all.
  **PASS here.**
- **`python tools/tests/run_all.py alert_levels`** (headless, needs a build with `guard_small_talk` +
  `script_size_limit`):
  - calm 20 s: no RRALERT line
  - `c47menu_alert_force(1)`: "RRALERT doubt" then "RRALERT spotted" within 40 s
  - the plugin level is ≥ 1
  - `--stock` must FAIL
- **`python tools/re/compile_check.py C1_HongKong/C1_2.zip --errors`** on that build: no MISSING scripts (the GSC
  int / float lines).
- **To write when slots are free:**
  - (a) a real body find (kill a guard, let another examine it, as test_body_blame) → level 1 and toast 43; after
    `Level1CoolS` (set 20 in its ini) → level 0 and toast 45.
  - (b) F5 at level 2, cool down to 0, F9 → level 2 again (scene ints restored).
  - (c) a disguised 47 really seen through (C1_2 with a Red Dragon outfit) → blown count 1, `RR_DressBlown` 1; change
    back into the suit → 0; put the outfit on again → 1 and the guards spot within `BlownSpotMs`.
- **Regression for touched files:** `suspicion`, `noise_stance`, `rating_screen`, `laptop_page`, `enforcers_all`
  (the script chain), `small_talk`.
- **Build check:** `python tools/build_mod.py` writes `[Alert] Enabled=0` and all keys; with the feature on, the log
  shows "alert levels xN" per level.
