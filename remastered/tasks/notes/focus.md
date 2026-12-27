# focus (branch `focus`): slow-mo bar -> "Focus", 2x refills, passive regen, slow-mo look

Owner 12-23: "make it easier to refill focus ... actions fill the bar up by 2x ... passive regeneration: easy 45 s,
normal 2.5 min, professional none ... visual effects for the slow motion, a cool tint with extra motion blur, look at
what Hitman Absolution does".

## What changed
- **Name.** Player-facing text says Focus: HUD label `FOCUS` (was `SLOW-MO`), keys page row and native key name
  `Focus (slow-mo)` (was `Bullet time`), Options row `Focus meter` (was `Slow-mo meter`), cheat name `Endless focus`.
  Internal names ([SlowMo], slowmo.rs, RR_SlowFill, BulletTimeKey) unchanged.
- **2x refills** (slowmo.rs defaults + `tools/rating_targets.py` SLOWMO_INI, which build_mod writes into c47menu.ini;
  ini clamp raised 100 -> 200):

  | action | old | new |
  |---|---|---|
  | Kill (gun kill, not a headshot) | 15 | 30 |
  | Headshot kill | 35 | 70 |
  | Takedown (other kill, sedated non-target) | 30 | 60 |
  | Objective done | 60 | 120 (= a full bar) |
  | Start (bar at mission start) | 100 | 100 (not a refill) |

- **Passive refill by difficulty**: `[SlowMo] RegenEasy=45`, `RegenNormal=150`, `RegenPro=0` = seconds for an empty bar to
  fill (0 = none). Difficulty = `rp_difficulty_now()` (the engine keeps it in the profile: current savegame entry +0x14,
  respawn.rs `difficulty()`; saves.rs mirrors it and the pause-menu Difficulty row changes it).
  Decisions: counted in **game time** (`sus_now`, the engine clock; fps-independent), only in played frames (no menu,
  laptop, load). **Pauses while Focus is in use** (the bar drains then). **Combat does not pause it** (kept simple).
  The endless-focus cheat leaves it alone.
- **Look** (c47gfx post.rs, `[Post] FocusLook=1`, `FocusFadeMs=200`): slowmo.rs tells c47gfx when bullet time starts /
  ends (`c47gfx_post_focus`); the picture fades over 0.2 s into a cool, drained look: desaturation, blue/teal tint
  (multiplier), darker vignette, a trail (each frame mixed with the last finished frame: a history texture copied from
  the back buffer after the pass) and in variants 2/3 a zoom blur toward the view centre. HUD stays clean (the pass
  runs before the HUD). FocusLook=0 = off. It patches the post pass in even with every other [Post] effect off, but the
  pass runs only on frames where the look is fading / on.
  Also shown with the meter off (bullet time still gets the look), but only in rated missions (sm_frame runs from
  rating.rs rt_draw).

  | variant | desat | trail | zoom blur | tint (r,g,b x) | vignette |
  |---|---|---|---|---|---|
  | 1 Cool (default) | 0.60 | 0.45 | 0.25 | 0.70 0.94 1.22 | 0.45 |
  | 2 Drained (Absolution-like) | 0.78 | 0.30 | 0.5 | 0.74 0.92 1.10 | 0.65 |
  | 3 Dream | 0.25 | 0.62 | 1.0 | 0.86 1.00 1.12 | 0.20 |

  Screenshots for the owner: `tasks/notes/focus-look/` (0_off, 1_cool, 2_drained, 3_dream; one game instant).

## Absolution reference (public descriptions only)
Instinct: a "flaming X-ray" view showing NPC positions and paths; NPCs outlined yellow, targets red (Hitman wiki,
review/preview articles). Point Shooting: time slows, you mark targets, then fire all shots with one press, sold
with a cinematic camera and "whirs and whines" (GameSpot review). From gameplay videos the world itself goes dark
and colour-drained while the marked people stand out. Taken as style only: drained colour + darker edges (variant 2),
no outlines/assets copied. Our version is cool-tinted (owner asked for a cool tint) to fit the CRT/graded low-poly look.

## Tests
- `tools/tests/test_focus.py` (new, RUN_ALONE): shipped numbers 2x; regen rate per difficulty against the mission
  clock (RR_StPlayMs); regen paused in bullet time; look amount 1 in bullet time / 0 after; pixel check (centre
  blue/red ratio up >= 6 % during, back after); variant shots. MUTATE: RegenEasy=0, Headshot=35, [Post] FocusLook=0.
- `test_slowmo_meter.py`: uses the build's refill table, expects Headshot 70; runs on Professional (no regen).
- `test_slowmo_cheat.py`: runs on Professional (regen would refill the "emptied" bar).
- `test_keys_page.py` / `test_hud_bars.py`: new labels; hud_bars runs without regen (its golden bar is 50 %).

## Status (newest first)
- 12-23 10:16, branch focus-crt (on main a4f75b37): review fixes.
  - Trail blended last: its own pass (P_TRAIL, GL_BLEND alpha = trail*k, history texture) after composite / CRT /
    vignette / grain / FXAA, so it no longer feeds those back into themselves. Test switch
    `C47GFX_FOCUS_TRAILLAST=0` = old order inside the composite. `c47gfx_post_focus_trail_set(0..100, >100 = variant)`.
  - `C47GFX_FOCUS_HISTFIX=0` brings back the pre-a4f75b37 per-frame history clear (for the mutation).
  - `rp_difficulty_now()` = plain load via new `saves::sv_difficulty()` (no swap race with sv_set_difficulty).
  - test_focus step 6 (CRT 1 + CrtOnHud): Focus 49 / trail 49 / CRT end passes 49. Step 7 (Vignette + CRT in the
    scene pass, still frame): edges 43.4 -> 43.4, centre 52.6 -> 52.6, mean |diff| 0.23 with the trail.
  - Proof: test_focus PASS (fresh build); slowmo_meter + pause_difficulty 2/2 PASS. mutate --only 3 (HISTFIX=0) red
    on "trail runs with a CRT on"; --only 4 (TRAILLAST=0) red on "trail adds no extra vignette / scanlines" (these
    two ran on the build from 6 s before post.rs was last saved; the pass on the fresh build is above).
- 12-23 ~02:30: commits 11a6b6a8 + this one. Proof:
  - test_focus PASS: Easy +21.2 % in 9.60 s game time = 45 s to full; Normal +6.4 % in 9.33 s = 146 s (~150, 0.1 %
    read-back steps); Professional +0.0 % in 9.60 s; regen +0.000 % during bullet time; look 1.000 in bullet time,
    0.000 after; centre blue/red 0.646 -> 1.445 in Focus, 0.645 after; colourfulness 28.6 -> 20.7 -> 28.7.
  - test_slowmo_meter, test_slowmo_cheat, test_keys_page PASS. test_hud_bars: everything ok except "NO GOLDEN": the
    worktree has no goldens folder; main has hud_bars/bars.png, and the bar is kept at 50 % so it should still match.
  - mutate.py test_focus: proven, red under every sabotage, each on its own rows: RegenEasy=0 -> "regen" + "Easy"
    FAIL; Headshot=35 -> "refills are 2x" FAIL; [Post] FocusLook=0 -> "look on in bullet time" + "picture cooler"
    FAIL (the first two-entry try timed out at 900 s while the slots were full; re-run with C47_TEST_TIMEOUT=2400).
- Screenshots: `tasks/notes/focus-look/` (git-ignored, so copied to the main checkout's tasks/notes/focus-look too);
  `focus_variants_sheet.png` = off / 1 Cool / 2 Drained / 3 Dream side by side.
- Open: owner picks a variant (default 1 Cool). The trail only shows with motion, so a still shot can't show it.
