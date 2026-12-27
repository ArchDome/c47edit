# J2 — Q24: No throwing after a load (analysis of `2f3f81f` / `throw_any.rs`)

> **Status note:** `tasks/QUEUE.md` (`8bc0839`) already closed Q24 as a build/preset error: playtest 041 was built with preset `none` (`[Throw] Enabled=0`) instead of `playtest023`. This note still audits `2f3f81f` (`combat-fix`) to confirm whether any code bug can leave throwing disabled after a load or focus loss.

## 1. What I read
- `git show 2f3f81f -- plugins/c47menu/src/throw_any.rs plugins/c47menu/src/window.rs`
- `plugins/c47menu/src/throw_any.rs:90-150, 410-510, 895-960`
- `tasks/QUEUE.md` (Q24)

## 2. Ranked hypotheses (latent code risks after `2f3f81f`)

### H1 (Confirmed root cause for playtest 041 — high confidence: 100%)
- **Missing `playtest023` preset** (`[Throw] Enabled=0` in playtest 041's `c47menu.ini`), so `ta_init()` returned early at `throw_any.rs:956` (`TA_ON == 0`) and `ta_key()` returned `None` on every `G` press (matching "no G key rows near it" in the session log). Fixed in `8bc0839` (`make_playtest.last_preset()`).

### H2 (Low risk — no permanent lock-out found in `2f3f81f`)
- **`ta_focus_lost()` (`throw_any.rs:145-149`, `window.rs:60`)**: on `WM_KILLFOCUS` / `WM_ACTIVATEAPP(0)`, clears `TA_RAISE = 0`, swaps `TA_DOWN_AT = 0`, and sets `TA_LET_GO = 1` only if `TA_DOWN_AT` was non-zero. Does **not** touch `TA_ON` or `TA_KEY`. Next `WM_KEYDOWN(G)` sets `TA_DOWN_AT = 1; TA_RAISE = 1` normally.
- **`stale_or_wait(now, at, slot)` (`throw_any.rs:423-429`)**: checks `if now + 5.0 < at` and clears only the one pending target/item slot (`TA_RETRY.0`, `TA_HIT.t`, `TA_DIE_CHECK.0`, or `knives` kill check). Does **not** gate new throws, and `at` for a new throw is computed from the post-load `now` (small positive float).
- **One minor edge case (not permanent)**: if a player holds `G` *across* an F9 load while the loading curtain is up, `load_lock.rs` swallows the key-up and `TA_DOWN_AT` can stay `1` until the next `WM_KEYUP(G)` (or focus loss), causing one missed throw on the next press — NOT a permanent disable.

## 3. Proposed fix
No code change needed for `2f3f81f`; `8bc0839` already fixed the playtest preset cause.

## 4. Experiment to confirm
Already confirmed by applying `playtest023` to playtest 041 and `test_make_playtest_preset.py` (`8bc0839`). For belt-and-suspenders coverage of throwing after F9: in a `C2_2` test with `[Throw] Enabled=1`, press `F5`, `F9`, wait for load completion, hold `G` for 0.3 s and release, and assert `c47menu_throw[13]` (G presses) increments and the item leaves 47's hand.
