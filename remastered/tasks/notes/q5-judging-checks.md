# q5-judging-checks (c47-work-shift, 2026-12-22 14:45)

QUEUE Q5: two checks that could not fail (audit batch 10, tasks/notes/audit-batch10.md lessons 37 / 38).

## Plugin bug found on the way (loadscreen.rs, player-visible)
- The theme's fade-out after a load was cut short about every second load: ls_hide stores the fade start as
  `GetTickCount() | 1`; the stream thread computed `now.wrapping_sub(fa).min(FADE_MS)`. GetTickCount moves in ~15.6 ms
  steps, so the thread often reads the same tick (even tick -> fa = now + 1) or reads `now` just before the hide: the
  difference wraps to ~4e9, min() makes it FADE_MS, and the stream stops dead with no fade.
- Evidence before the fix (sound=True, this branch): 3 of 5 load_theme attempts failed "theme faded out" (curtain down
  and stream stopped in the same sample: 12.1 s / 12.1 s, 12.5 s / 12.5 s); the plugin-clock read-out
  c47menu_ls_fade_ms showed 4294967295 ms (= -1) on one of them.
- Fix: elapsed time signed and clamped at 0 (loadscreen.rs stream thread). New test export c47menu_ls_fade_ms (the last
  fade's real length); the test judges 1000-4000 ms on it instead of its own coarse sample times.

## test_saves_item_menu
- Before: every load's item menu was compared with the FRESH level's menu. A load restarts the mission, which hands
  47 the fresh loadout, so a load that gives none of his items back (SV_SKIP 128, checkpoint.rs ck_items) looked right.
- Now: before the first F5 47 is given the piano wire (tc.give; C1_4 starts with only the Hardballer + ammo, so taking
  the ammo away changed nothing in the menu - first try, 12-22); the saved menu must hold it and the fresh one not, and
  every load must list the items AS SAVED.
- MUTATE adds ("const", "SV_SKIP", 128) -> red at "the menu lists the items as saved".

## test_saves_load_theme
- Before: the game ran without sound=True, so c47menu_ls_gain was 0xffff and "muted", "sound back" and "fade in"
  passed by their `gain0 == 0xffff or` branch.
- Finding: OpenAL's listener gain is the wrong thing to judge. dsmute.rs (header) already says Sound.dll opens the
  SYSTEM DirectSound through COM, so the game's sounds are not OpenAL sources and the listener gain reaches nothing.
  With the DSOAL layer installed (test_loadscreen_f5f9 --dsoal, this branch, 12-22 15:00) the plugin's thread reads
  gain 0.0 before any load (no current OpenAL context on that thread). The DSOAL game did NOT die under lockstep this
  time (the 12-03 note says it did), but its F9 never finished in 240 s (C1_4 route; not followed up).
- Now: sound=True on the plain test install; the mute checks judge the DirectSound mute (dsmute.rs, what the player
  hears): hook in, c47menu_ds_muted on every curtain sample after the first + at least one mute, unmuted after the
  curtain. The gain is only printed. "fade in: the gain climbed" is gone: the game's sound comes back at once on
  ls_hide (ds_mute(false)); only the theme fades (still judged: "theme faded out after the curtain").
- Plugin: new ini key [Menu] LoadScreenMute (default 1, not written by build_mod; 0 = the curtain leaves the game's
  sound alone: no listener-gain mute, no ds_mute). It is the sabotage: MUTATE ("ini", "c47menu", "Menu",
  "LoadScreenMute", "0") -> red at "game sound muted during the load".
- Sampling: c47menu_ds_muted is read BEFORE c47menu_ls in each sample (ls_hide clears LS_UP before it unmutes; read
  after, the last curtain-up sample could see the unmute: first run had 6 of 7 samples muted).
- Owner-facing note: the owner's spec (12-10) asks for the THEME to fade out as play starts, which it does. The game's
  own sound fading back in was only ever done on the OpenAL gain, so players never got it: it snaps back. Ask the
  owner if a fade-in of the game's sound (ds level ramp in dsmute.rs) is wanted.

## Proof (2026-12-22, PC, worktree build f1e4a90 + this branch)
- `python tests/mutate.py saves_load_theme` -> "proven": baseline PASS; ini LoadScreen=0 red (verdict: curtain, art,
  turntable, red bar); ini LoadScreenMute=0 red (verdict: "game sound muted during the load"; that run also had 47 337 cm
  from the saved spot - seen once, not followed up).
- `python tests/mutate.py saves_item_menu` -> "proven": baseline PASS; feature_off saves red ("load 1 done"); const
  SV_SKIP=128 red ("the menu lists the items as saved" on loads 1-3; the old test compared with the fresh menu and had
  no way to see it).
- Fade fix: before, 3 of 5 load_theme attempts failed the fade (one read 4294967295 ms); after, 4 of 4 PASS (mutate
  baseline + 3 direct runs): fade 2000 / 2015 / 2015 ms on the plugin clock, stream stopped 1.9 / 1.9 / 1.2 s after
  the curtain sample (before: 0 s). DirectSound muted on every curtain sample (10/10, 9/9, 10/10).
- `python tools/lint_plugins.py` clean; build_plugins + build_mod OK.

## Not done / for the coordinator
- test_loadscreen_f5f9 --dsoal still reads the listener gain (and its "muted" row passed with the muted flag 0): same
  wrong-signal problem; not touched (out of Q5's files).
- No test of the DSOAL install path's sound mute (the player's install with eax_reverb on): dsmute hooks the system
  DirectSound, which DSOAL's dsound.dll replaces for Sound.dll? Unchecked.
