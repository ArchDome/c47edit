# FIXES.md triage, part 4 (lines 2685 to end, 3211 lines total)

Game-free, repo read-only. Evidence = commits on main (`git log`) plus the test file under tools/tests/. "(eyes)" = the commit exists but only a playtest can confirm the look/feel.

| line | item | verdict | evidence | next step |
|---|---|---|---|---|
| 2700 | Ship test debt 018: test_options_pad, test_throw_any, load-only fails, c47_split zip name | OPEN | options_pad fixed (51a2b94, 31ae4a6); build_mod.py:227 still writes `tempfile.gettempdir()/c47_split_<level>.zip` (fixed name, on C:) | make the name unique + off C: (S); re-run test_throw_any and the "fail only under ship load" list (S) |
| 2701 | Gun storage after a load: secure_gun ignores guns lying in the level | OPEN | Secure=0 shipped (312c027, build_mod.py:1704); no save of the loose-gun list found | only if guard gun storage is turned back on: save the loose-gun list (S) |
| 2707 | Mission statistics, ratings and the economy (design) | OPEN | stats + ratings built (429fa65, f2901ee; test_rating_stats, test_rating_screen, test_profiles), respawn "continue" removed (3e42274), autosave exists; no cleaner fee, no pay rebalance, no final-stretch respawn shop found | owner design call on pay/cleaner fee/final-stretch purchase, then build (L) |
| 2720 | C2_2 gate: show the "follow a guard through" trick | OPEN | no commit (back burner) | scripted two-guard gate scene at the first gate (M) |
| 2741 | First-person mode | DONE | steps 1-3 + wall clamp built; tools/tests/test_first_person.py, _aim, _pitch, _run, test_fp_jitter; b09e281 (FOV sliders) | none; remaining FP jitter handled at 3106 |
| 2874 | Enforcers in every level? (question) | OWNER | built as `enforcers_all`, OFF by default, test_enforcers_all | ask: all same-outfit guards / officers only / leave off? |
| 2925 | Frame rate (vsync, cap, ragdolls differ at 300 fps) | OPEN | no FpsCap/wglSwapInterval use in plugins; logic fixed 30 Hz; ragdoll 0.55 m at 300 fps vs 3 m at 30-144 unresolved | re-measure ragdolls at 165+ fps with a controlled hit; add optional cap only if they differ (S) |
| 2940 | HUD messages from the plugins (research) | STALE | superseded by the DONE line 2934 (c47menu Messages=1, test_messages); engine route parked | none |
| 3033 | Save/load must roll EVERYTHING back (C4_1 Lei Ling) | DONE | 3782204 Saves v2 lane 1, test_saves_c1_4 (rollback part), 6bafbff, test_saves_special_bodies | none |
| 3034 | Loading after killing Lei Ling crashed; stats rolled back? | DONE | test_saves_c1_4 crash part; f2901ee (saves keep mission stats); test_saves_menu_stats, test_rating_saves | none |
| 3036 | Alt-tab: blue loading cursor, nothing clickable | DUPLICATE | same as line 3116 (fixed there) | close with 3116 |
| 3037 | Mouse pointer appears in screen centre and pauses | DONE | 2c0486f hide pointer after Alt-Tab; 2798243 merge alttab; test_alttab_focus (eyes: windowed vs fullscreen) | none |
| 3039 | Load must be seamless (no laptop screens, mellow music, Silverballer spinner) | DONE | 053bc12, 456dd3f, bcafb6f, 91c5095; test_loadscreen, test_loadscreen_f5f9, test_saves_load_hush, test_saves_load_theme | none (eyes on look) |
| 3042 | C1_2 car bomb held: Q only re-highlights the bomb | OWNER | 8d7d2d0 "bomb Q not reproduced"; HolsterTwoHanded off by default (824d4cf); test_holster_key, test_holster_after_pickup | ask the owner whether it still happens in 041 |
| 3043 | Fire mode HUD text; sometimes can't switch semi/auto | OPEN | label done (c9a799e, test_fire_mode_label; F4 hides it a0d8ef5); the "jam" is not reproduced anywhere | try to reproduce the X jam with a held-X test; else ask owner (S) |
| 3049 | C1_2 SA: Blue Lotus guards must not count as guard kills | DONE | 6175fbb; tools/rating_targets.py C1_2 = ["BlueLotus","LimoDriver"]; test_rating_targets | none |
| 3055 | Crouch-walk leg bends unnaturally | DONE | 637db13 (CrouchLegs d6ee2ee, SneakLegs 4b0d27f); test_crouch_pose, test_crouch_slots, test_walk_feet | none (eyes) |
| 3057 | C1_4 female guard uses male line; mouths move | DONE | f375304; test_playtest007_lines, test_female_guard_slide; mouth anims = talk_anims prototype OFF | none (mouths only if talk_anims enabled) |
| 3058 | C1_4 Smith's curse comes too late | DONE | f375304; test_smith_escape, test_guard_curses | none |
| 3059 | C1_2 bomb cutscene skippable; detonator clips leg | DONE | f375304 (skip_hint, detonator_grip); test_skip_prompt | none |
| 3060 | C4_3 drug lord taunts in gameplay | DONE | f375304 druglord_taunts | none (eyes) |
| 3061 | EAX reverb too strong / high pitched | OWNER | eax_tuning built (6deb1cd, test_eax_tuning static, test_eax_variants opt-in); tuning is by ear | ask: which room/preset still sounds wrong in a real hardware+EAX run |
| 3064 | Esc-to-skip tooltip on first press; bottom left | DONE | 529ba9e, 8a7ca2e (bottom left, first-press fix); test_skip_prompt | none |
| 3066 | Rotterdam harbour: items/bodies stop at the water | DONE | 1b24eae (water_splash default yes), f367b64; test_water_splash, test_c2_2_water_walk | none |
| 3075 | Syringe: no refusal, asleep until shot | DONE | 9c17112 (TargetPolicy=2); test_syringe_sleep, test_syringe_sleep_saves | none |
| 3076 | Blood Money coin | DONE | 9c17112, d89c7a2, b5b2338; test_coin (feature `coin` off by default) | owner to turn on in a build |
| 3078 | Trophy: grab a weapon midair | DONE | a41db43; test_midair_trophy | none |
| 3079 | Bonus jungle mission: fog, short draw distance | OPEN | only a feasibility note (in 1dfc49e); no bonus level | decide whether the bonus mission exists, then fog/visibility patch (L) |
| 3080 | Wall health cabinets in long levels (back burner) | OPEN | no commit | pick spots + C5_1 cabinet model (M) |
| 3081 | Tzun's golden Deagle | DONE | 1dfc49e; test_tzun_golden_deagle (default off) | none |
| 3082 | Lean-shooting through walls | DONE | 0c3d337; test_lean_wall_shot | none |
| 3085 | Steady-turn script robotic | OWNER | 68301ec HeadFollow built, off by default; test_steady_turn | ask: try HeadFollow on, make it default? |
| 3087 | Quick-item squares over the laptop | DONE | 7152879 (not headless-testable) | owner glance near the C1_2 car |
| 3089 | Crash log for playtests | DONE | 3b80a3f; test_crash_report | none |
| 3093 | Brothel: Madam / patrol guard frozen after reload | DONE | 3782204 (walkers walk on), 6bafbff (patrol groups restart), 5981b95; test_saves_c1_4 walker check, test_saves_c1_4_staff. Remaining frozen = TribeMember6_2, LimoDriver (5b9489f); the C2_2 patrol-facing bug is a separate item at line 9 | none here |
| 3094 | Player-killed bodies gone after a load | DONE | 7557542, 7dcb254, 1f9710a; test_saves_bodies, test_saves_dead | none |
| 3095 | After a load 47 keeps trying to drop an Uzi | DONE | 8a6d935; test_saves_giveall_uzi PASS (no retry) | none |
| 3098 | Options pages clash with the menu style | DONE | 9850e29, c7a3d48 (native rows); test_options_menus, test_options_pages | owner eyes |
| 3099 | Esc mid-mission: blank menu | OWNER | test_esc_menu written (a726111, b5d7a6d); fixes-009 notes: no cause found | ask if it still happens in 040/041; if yes, snapshot |
| 3100 | Health HUD in auto-hide mode | STALE | auto-hide mode deleted (844eade); F4 toggle d4b6e26 | none |
| 3103 | Suspicion warning icon | DONE | 0e707a6; test_suspicion | none |
| 3104 | Remove patrol_checkin + arrow; add a meter | DONE | 65fffff / d1f4a33 (removed), 0e707a6 (meter); test_suspicion | none |
| 3106 | First person jittery | DONE | 096b007, eb1b420, d3141b8, d8aee45; test_fp_jitter | none (eyes) |
| 3107 | Walking janky when zoomed out (foot placement) | OPEN | movement card steps 2-5 merged (637db13, 013463c, dae8607; test_walk_feet) but plain walk with the zoomed camera not judged | owner eyes list for 041; check walk foot sliding at zoom-out (M) |
| 3109 | Unconscious bodies make sleeping sounds | DONE | 886b64d sleep_sounds (default off); test_extra_sounds | owner to enable |
| 3110 | Derringer sound effects | DONE | 886b64d, 7099b0a; test_derringer_live | none |
| 3116 | ALT-TAB cannot mouse back in | DONE | 2798243, 4d0befe, 2c0486f; test_alttab_focus, test_alttab_menu | none |
| 3117 | Upscale ALL textures with Real-ESRGAN | DONE | dddfbe6 (v2 pipeline + pack); test_textures_v2 | none |
| 3118 | Take AMMO out of a gun by right-click | OWNER | no code (fixes-audit-1219 also says no commit); text cut off | ask: is that Hitman 2 "unload"? |
| 3119 | Higher-poly character models | OPEN | smooth_head + limbs merged (4e25e1e, 5b99f12); bodies/suit/hair not started (1-3 weeks per re-model-fidelity.md) | owner looks at smooth_head first; then skinned bodies (L) |
| 3120 | Invisible in shadows + light meter | OPEN | no code; design inputs in tasks/notes/re-lighting.md | design: light sum at 47 -> [Detection] scaling + HUD meter (L) |
| 3134 | Blood splatter on walls | OPEN | only research (tasks/notes/re-bloodmoney-blood.md) | implement wall decals behind hit (M-L) |
| 3142 | SA UNLOCK TIP: which weapon 12/12 unlocks | OWNER | tip + progress done (profiles.rs, test_profiles); weapon unpicked | ask: which weapon (gold Silverballer?) |
| 3149 | Banana cheat | DONE | c6a5461; test_banana_cheat | none |
| 3167 | CHEATS core set built; stretch set, graffiti, trophies honouring CH_USED | OPEN | core a669f51 + test_cheats; extra cheats 170115f; graffiti and CH_USED trophy gating not found | graffiti + trophy gating (M) |
| 3180 | 7448x "unable to locate object 0" in C4_1 | DONE | ab48528, 47340e5; test_body_blame (e2d6b60) | none |
| 3183 | Guards step through trees; detected behind tree roots | DUPLICATE | same root cause as line 3184 (NPCs ignore world collision) | fold into 3184; sight-lines-through-roots still needs a test |
| 3184 | NPC collision: guards must not walk through what 47 can't | OWNER | prototype 3ea3ec3 (npc_collision, default off); test_npc_collision | one playtest with it ON; then fix muzzle-through-face (M) |
| 3186 | Run-stop-run hunter jitter | OPEN | 5cd2a01 partly; 71 -> 66 stops (test_hunt_move); 1.3-1.7 s standstill per move unexplained | split still-time by previous action, find the stance/search-anim cause (M) |
| 3187 | Guards run BACKWARDS / squad not looking | OWNER | not reproduced headless (0-1%) | ask for an F12 snapshot when it happens |
| 3188 | Hunters know 47's exact position (LKP) | OPEN | hunt_ai goes to last known spot (b640a4d); levelmap live layer e64b824; no cheat-proof check | audit LKP updates against line of sight with a test (M) |
| 3189 | After 47 shoots friends, guards look at nothing | OPEN | no commit | repro in hunt_ai, give them a destination (M) |
| 3190 | Guard running for backup does not fight in front of 47 | OPEN | no commit | repro + fix RRHunt backup state (M) |
| 3192 | C5_1 own suit: suspicion bar rises | OWNER | 682111c merged; test passes on the old build too (not proven) | confirm in a playtest (039/041) |
| 3199 | Dual pistols: reload both | OWNER | dd4df16, then mirrored left-hand reload d217f1c; test_dual_reload | eyes: both guns visibly reload, interrupts, first person |
| 3201 | C5_1 orderly line cut off after "office is upstairs" | DONE | 4f197c0, 77be1f1; test_portier_line | none |
| 3204 | Blood on the bandana tail | OWNER | efc9367, 7b92893: engine wound decals, not texture | ask: no blood on the bandana only, or fewer wound decals on 47? |
| 3205 | C5_1 theatre texture low-res | OPEN | 12cb0c5 tool only; pipeline 'boost' ec34193 is on an unmerged worktree branch | merge boost list into c47_tex_policy, in-game before/after (S) |
| 3210 | Tests teleport 47 with a mirrored matrix (head-down) | DONE | e007f8b fixed alpha_coverage, c2_2_water_walk, h1w_draw_distance, syringe, water_walls; test_suspicion earlier | none |

## Counts (69 open/in-progress items in the range)

- DONE: 35
- STALE: 2
- DUPLICATE: 2
- OWNER: 12
- OPEN: 18

(35 + 2 + 2 + 12 + 18 = 69)

## Five most important still-OPEN items

1. 3186 Run-stop-run hunter jitter (M): the hunt feel is the main complaint after playtest 038.
2. 3189 and 3190 (M each): guards staring at nothing / not fighting in front of 47. Same hunt-AI state work as 3186.
3. 2707 Mission statistics, ratings and economy (L): stats and ratings exist; pay rebalance, cleaner fee and final-stretch purchase are not started and need an owner design call.
4. 2700 Ship test debt (S): build_mod.py:227 writes a fixed-name zip to C: and collides between parallel builds.
5. 3107 Walking janky when zoomed out (M): part of the movement-first plan for playtest 041.
