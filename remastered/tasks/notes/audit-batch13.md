# Test audit, batch 13: `test_textures_v2.py` .. `test_world_textures.py` (27 tests, game-free)

Claude, 2026-12-21, branch audit13. Method as in tasks/notes/test-audit-antigravity.md ("Batch 6-8: Claude's source
check"), lessons 1-34. **No game was run**: every row is "ready to prove" (`python tests/mutate.py <test>`) or "no
switch". Nothing is proven yet. Every key was checked in plugins/*/src (section + key + what the "off" value does);
"new" = a module switch added so the sabotage reaches it (the normal run is unchanged, no limit moved). STOCK switches
that read the clean install use `<C47>/Hitman Codename 47 GOG FRESH` (this worktree has no link to it: prove them in
the main checkout or a worktree that ran worktree_setup.py). All 27 compile; `lint_tests.py` on the batch: 0
unexplained findings.

| Test | What it judges | Verdict | MUTATE now |
|---|---|---|---|
| textures_v2 | v2 pack: replaced > 0, bad 0, luminance / black / white vs a TextureReplace=0 game | **leak fixed + new switch**: it rewrites the SHARED scripts/c47gfx.ini (start_early, ASI loader) for the whole run while RUN_ALONE was False: now RUN_ALONE (lesson 23). c47gfx comes in through the loader, so ini / no_plugin are NOT APPLIED (lesson 34): new const REPLACE (the v2 game's TextureReplace, texrep.rs:584) | const REPLACE=False (new) |
| throw_any | knife full / pistol part throw land at the spot, SMG tap = stock drop | ok: [Throw] Enabled (throw_any.rs:914, ta_init returns: installed dbg[8]=0). Private plugin folder: mutate edits the ini after the test writes it. No plugin_call crash (the exports exist with the feature off) | ini [Throw] Enabled=0 |
| throw_arc | one SetVelocity, 3+ samples in the air away from 47, rests at the spot | ok: [Throw] Arc (throw_any.rs:633/256/322; = its --stock) | ini [Throw] Arc=0 |
| throw_g | held pose replays, pitch = camera + LiftDeg, tap no raise | ok: HoldPose (:222) and Pitch (:352), one entry each (= its --stock) | ini [Throw] HoldPose=0; Pitch=0 |
| throw_hits | arm / leg / chest zones, kill, knife taken back | ok: Enabled=0 (installed red in every case) | ini [Throw] Enabled=0 |
| throw_noise | one landing noise, the guard told, one investigator walks to it | ok; added NoiseCm=0 (:543 returns before sound_event: dbg[32] stays) as the finer off | ini [Throw] Enabled=0; NoiseCm=0 |
| throw_repeat | crash soak: game never dies, loads finish, + C1_2 "items really left the hand" | ok: module STOCK existed (Enabled=0 in the soak's private ini). **Weak at core**: only the throughput check goes red; the crash checks have no switch (feature off = less to crash). Deletes the shared C47Saves (RUN_ALONE, lesson 7) | const STOCK=True |
| throw_secure | offer, pickup, store, no second offer | ok: [Throw] Secure (secure_gun.rs:353, = its --stock): installed red | ini [Throw] Secure=0 |
| throw_secure_c1_4 | the C1_4 storage spot | **judges nothing in run_all**: build_mod ships Secure=0, so it prints SKIP and exits 0 (lesson 33): baseline and sabotage both "pass". Prove with `C47_SECURE_TEST=1 python tests/mutate.py throw_secure_c1_4` (mutate.py passes os.environ on) | ini [Throw] Secure=0 |
| throwing_knives | enemy thrower 4 hits, player throw kills, knife lies | ok: [Knives] Enabled (knives.rs:489, = its --stock) | ini [Knives] Enabled=0 |
| training_tips | locale RRTips, MissionControl / Dummy patched, live RRTIP + RRTIPSHOW + HUD text | fixed: level-script + locale feature (lesson 10). New STOCK = the clean install for static (REL) AND live (a cached private copy of the clean C0_1, removed after) | const STOCK=True (new) |
| tzun_disguise | ZunSuspicious before ZunWarning1 | fixed: level-script (lesson 10). New STOCK puts the clean C1_4_Zun.sdl into the test copy after test_tzun_copy built it (as test_dinner: the --debug / --suit edits need the mod's script, so they run first) | const STOCK=True (new) |
| tzun_golden_deagle | Tzun carries the Deagle, golden meshes / textures / frame, then a game | fixed: level asset. New STOCK = the clean C1_4 (checked read-only: the same objects exist, 31 / 12 verts, Weapon 215 != 201: red by verdict, no crash). **Partial**: the in-game part only runs when the static part passed | const STOCK=True (new) |
| tzun_warnings | Warning1, Warning2, Attacks, 7.5 s apart | fixed as tzun_disguise | const STOCK=True (new) |
| unlocked_move | W/S/A/D camera-relative, no strafe, no snap | ok: c47turn [Camera] UnlockedMove (lib.rs:1622, = its --classic). plugin_set copies to a private test-results folder. no_plugin would crash (Bin exports) | ini c47turn [Camera] UnlockedMove=0 |
| waiter_chat | 5 lines in order, standing still, facing, walk on | fixed: level-script. New STOCK = the clean C1_4 for static and live; the build's two distance edits are skipped under STOCK (they are RR's own lines: the clean script would hit the assert, a crash not a verdict) | const STOCK=True (new) |
| walk_directions | speed / travel / hips / chest per phase | ok as it is (module STOCK; WalkDirections lib.rs:1592, ContractsSneak :1612, CrouchSpeed :1611 - 100 is the old pace vs shipped 85, lesson 17). Not edited (play-c13 may touch it) | existing |
| walk_feet | planted-toe slide, even speed, stance frames | ok as it is: CrouchLegs (:1633), StrafeRightClip (:1598, shipped 3) are the feature-offs; the two consts only prove the limits (lesson 4). Not edited | existing |
| water_splash | C2_2 harbour sheets Background 0 after open_floor, nothing else | fixed: --stock lifted to a module STOCK. **Leak fixed**: the saved copy went to the C: temp folder (tempfile.gettempdir(), lesson 20); now test-results, unique per pid | const STOCK=True (new) |
| water_walls | data: walls 10 km down; walks: 47 drowns | ok: module STOCK existed; added [Menu] Drown=0 (lib.rs:485, drown.rs:46: no drown count, he falls on alive). **Leak fixed**: data() saved 6 levels to the C: temp folder; now test-results. **Partial**: the data part is skipped under STOCK and no sabotage reaches it | const STOCK=True; ini [Menu] Drown=0 |
| weapon_sounds | 1: every built mission's weapon sound refs live; 2: synthetic C1_1 import | fixed: --stock lifted to a module STOCK (step 2 without rr_weapon_sounds). **Partial**: step 1 audits the built install either way | const STOCK=True (new) |
| weapon_sounds_live | imported M16 / AK47 shots make a SHOT noise record | fixed: --stock lifted to a module STOCK (in the cache key already) | const STOCK=True (new) |
| weapon_wheel | LB wheel up, stick selects, release takes | fixed: **its --stock was stale** (copied J:\GameDev\C47's c47menu.asi "from before the wheel"; main has the wheel now, so --stock proved nothing - lesson 31's kind). --stock now writes WeaponWheel=0. [Controller] WeaponWheel (pad_game.rs:112, read in pad_init's [Controller] closure, input.rs:188) | ini [Controller] WeaponWheel=0 |
| weapons_sink | guns dropped over water end under the surface | fixed: --stock (the clean levels) lifted to a module STOCK. C2_2 is the spot that goes red | const STOCK=True (new) |
| wheel_items | wheel opens the menu, no auto-take, number keys with the menu open | ok: [Menu] WheelItems (lib.rs:545); no_plugin is safe here (no plugin_call: memory reads only; = its --stock) | ini [Menu] WheelItems=0; no_plugin c47menu |
| witness_report | rr_witness_report.patch on the clean levels: once, after the anchor, idempotent | **no switch**: it tests the patcher function itself (like glb_import / levelmap), not the build | - |
| world_textures | flat blocks + 47's luminance vs the clean C3_1 | fixed: --stock (the playtest 015 count rule) lifted to a module STOCK | const STOCK=True (new) |

**Batch 13: 26 ready to prove, 1 no switch (witness_report).** 5 of the 26 are partial: throw_repeat (crash soak:
only the throughput check), throw_secure_c1_4 (skips in run_all), tzun_golden_deagle (game part not reached),
water_walls (data part), weapon_sounds (step 1). **Leaks fixed: 3** (textures_v2 shared c47gfx.ini -> RUN_ALONE;
water_splash and water_walls C: temp). **Judges nothing in run_all: 1** (throw_secure_c1_4, while Secure ships off).
Also fixed: weapon_wheel's stale --stock. 5 tests had a `--stock` inside main() only (NOT APPLIED for a const
sabotage, lesson 15) and are now module switches (water_splash, weapon_sounds, weapon_sounds_live, weapons_sink,
world_textures); 5 level-script tests had no stock mode and got a clean-install STOCK (training_tips, tzun_disguise,
tzun_golden_deagle, tzun_warnings, waiter_chat). 12 tests had no MUTATE and needed only the ini line.

Other shared files (not changed): test_walk_feet.ported_level (used by walk_*, unlocked_move) never removes its
private rrtest_*.zip copy of C1_4 in the TEST install; private_level sweeps them after 12 h, so it is disk only (left
for the walk owner). weapon_sounds_live runs sound=True, so the install's ASI loader may load scripts/*.asi beside its
private c47menu copy (as in other sound=True tests; not checked further).

Prove order: RUN_ALONE ones one at a time (textures_v2, throw_repeat ~15 min, unlocked_move, walk_*, weapon_sounds_live,
weapon_wheel, wheel_items); throw_secure_c1_4 with C47_SECURE_TEST=1; the clean-install STOCKs from a checkout that has
the GOG FRESH folder.

Possible plugin bugs: none found.

Lessons (batch 13):
(35) A test that SKIPs with exit 0 when the shipped default is off (throw_secure_c1_4) judges nothing in run_all, and
every sabotage "STILL PASSES". Prove it with its env override; mutate.py passes os.environ to both runs.
(36) A --stock that loads another checkout's binary by absolute path (weapon_wheel: J:\GameDev\C47's c47menu.asi) goes
stale once main gets the feature. Use the ini switch.
(37) Lesson 20 covers tempfile.gettempdir() too, not only mkdtemp(): water_splash / water_walls saved whole levels there.
(38) A clean-install STOCK must not run the test copy's own patch steps that need the mod's script (waiter_chat's
distance edits, tzun's --debug prints): skip them under STOCK, or swap the clean script in after the build (test_dinner),
so the stock run fails by verdict, not AssertionError.
(39) A crash soak (throw_repeat) can only be shown red through its throughput check; the "never died" checks have no
feature-off. Say so in the table rather than call it proven.
