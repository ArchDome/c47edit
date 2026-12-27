# a3-units: unit tests for pure logic that needs no game (2026-12-24)

Newest first.

## What got tests

### Rust: pure helpers moved into their own files (tools/tests/test_plugin_units.py)
Each is a file with no crate imports that its plugin includes with `#[path]` (like tt_format.rs / texpath.rs), so
`rustc --test` compiles it alone. The code was moved unchanged (`pub(crate)` became `pub` inside the new private module;
the plugin re-imports the same names).

| commit | file | moved from | tests |
|---|---|---|---|
| 224d9eeb | plugins/c47gfx/src/winrect.rs | borderless.rs `rect_for` | 8: centring, odd gaps, too big on one or both axes, negative monitor origins, empty monitor |
| 175c0230 | plugins/c47hud/src/scale.rs | lib.rs `parse_scale`, `fmt_scale` | 10: auto / empty / 0, comma, second point, junk after the NUL, rounding, negative / NaN, 0.25 steps read back |
| 093137f5 | plugins/c47turn/src/angle.rs | lib.rs `wrap_pi`, `sin_cos` | 10: wrap edges, many turns, the short way round, NaN; sin_cos vs the library (worst 1.1e-5), symmetry |
| 201a3992 | plugins/c47menu/src/pad_btns.rs | pad_game.rs `BTN_*`, `BTN_NAMES`, `btn_bit`, `parse_btns`, `btn_text` | 11: names, aliases, separators, None / -, unknown names, page text bound / NUL / order, round trip |

How "behaviour unchanged" was checked: c47gfx and c47hud built to byte-identical sections (.text, .rdata, ...) before and
after. c47turn and c47menu: `cargo rustc --release -- --emit=asm` before and after gave the same body for every function
and the same constant data once the new module path is taken out of the symbol names (only function order and label
numbers moved). The compare scripts were scratch (tools/test-results, not committed).

Note: test_plugin_units.py needs a test install for its `.c47tt` check; this worktree has none, so I ran it with
`C47_GAME` pointing at the main checkout's test install (read only). Without that it reports FAIL on that one row,
as it did before these changes.

### Python: static tests of level-patch tools (tools/tests/test_<name>_units.py)
All use tiny made-up scripts built from each module's own anchors; no game file is read. Each was checked to FAIL with
a deliberate break of the module (monkeypatched in a scratch run). lint_tests.py: 7 ok.

| commit | test | module, what it covers |
|---|---|---|
| c9de9b0a | test_dodge_units.py | rr_dodge: 3 edits, LF / CRLF / mixed line ends per spot, exact unpatch, refusals, patch() filter |
| 19c23922 | test_pair_death_units.py | rr_pair_death: Columbian + Indian edits, both loops, exact unpatch, every anchor missing / doubled |
| becd36c5 | test_free_speech_units.py | rr_free_speech.transform: call matching, state placement (last one-tab handler), CRLF, re-run, assert |
| 6d0a43cf | test_talk_anims_units.py | rr_talk_anims: which RRSAY lines get an animation, the 01..04 cycle, CRLF, patch_swap |
| 65240bb8 | test_steps_units.py | rr_steps: surface, evened (median, cap, strength), even_steps / step_reach / restore on a fake SNDC |
| eca8fee3 | test_close_hunt_units.py | rr_close_hunt: needs RRHuntGo, placement, exact unpatch, refusals, patch() filter |

## Found while testing (not changed: the brief was tests and behaviour-identical moves)
- **c47turn wrap_pi never returns for a huge or infinite angle.** It subtracts 2 pi in a loop; for |a| >= about 1.34e8
  (and for +-inf) `a - 2pi == a` in f32, so the loop spins for ever on the game thread. Callers skip NaN (`d == d`) but
  not inf. Only a broken heading or mouse delta would get there, but it would hang the game rather than glitch the
  camera. Possible fix: return 0 (or `a % TAU` first) when `!(a.abs() < 1e6)`; angle.rs now makes that easy to test.
  **Fixed** (next commit): infinity or more than 1e6 rad -> 0, past 100 rad whole turns off at once, NaN stays NaN,
  up to 100 rad bit-identical. Test huge_and_infinite_angles_return; without the guard the test binary hangs (timeout).
- c47hud fmt_scale writes one integer digit: 10.0 and up would be saved as "0.xx". The scale is clamped to height / 480,
  so only screens 4800 px or taller could reach it.
- c47menu btn_text: with very many buttons on one control the text can end in ", " (the comma fits, the next name
  doesn't). Still bounded and NUL-terminated (tested).
- rr_steps evened(): raises on an empty list and on a surface whose middle volume is 0 (log10 of 0). Stock levels have
  neither; printed as info by the test.
- rr_pair_death / rr_close_hunt turn a file with mixed LF / CRLF into all CRLF (rr_dodge keeps each spot's ends). The
  built Guard.sdl mixes them, so after these patches it is all CRLF. Harmless as far as I know; printed as info.
- rr_talk_anims only animates a line shown with an assignment (`x = Dialog.ShowText(..)`); a bare
  `sleep(Dialog.ShowText(..))` after an RRSAY print gets no animation. No current RRSAY site uses that form.

## Left for later, and why
- More c47menu pure helpers: `stick_vec` / `stick_dirs` (pad_game.rs) need `first_person::sqrt_f` (a crate import),
  so they can't move without changing their shape; `radio.rs parse_i`, `knife_aim.rs wrap`, `meter.rs atan2`,
  `options.rs sin_approx`, `smooth.rs q`, `stencil.rs fl` are candidates for the same treatment.
- The other rr_*.py patchers without a static test (body_blame, coin, guard_chat, guard_curses, hear_bark,
  hitman_oneliners, small_lines, small_talk, secure, trespass, waiter_chat, ...) follow the same anchor-insert pattern;
  the six tests here can be copied for them. rr_swat_ids, rr_patdown and rr_hunt_ai were left alone (owned elsewhere).
- Nothing here needs a game run: the moves compile to the same code, and the new tests are static.
