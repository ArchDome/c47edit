# Swarm plan (owner OK'd 2026-12-22 ~13:30: start it right after the owner's next usage reset)

Coordinator (this session): Q28 start-up race fix; merge q12-pause-difficulty, q13-keys-page, play-c13 with proof;
merge each swarm branch on its proof; full run_all + playtest 042 at the end. Every session: Opus 5.5, effort high,
own worktree (tools/worktree_setup.py), brief per tasks/BRIEF_TEMPLATE.md, code first, game runs share the slots.

| # | Session | Queue items | Main files |
|---|---|---|---|
| 1 | audio | Q36 pain grunts, Q37 SWAT chatter in C1_2 (UNMUTED tests, hidden desktop) | tools/rr_extra_sounds.py, speech / bark code |
| 2 | firemode | Q34 mode in the weapon name text, Q31 binoculars M off | c47menu firemode.rs, overlay.rs, binoculars |
| 3 | m60 | Q35 hi-res M60 from the shop pieces, golden picture | new tools/rr_m60_model.py (pattern rr_new_pistols.py) |
| 4 | saves | Q26 C1_4 waiter stuck after a load, Q18 C1_4 health after a load, Q20 + Q38 load-lock races (Antigravity J7) | c47menu saves.rs, load_lock.rs |
| 5 | crash-c22 | Q27 C2_2 crash in the dog bite (HitmanDlc+0x9f710) | crash record, c47menu dog / alert code |
| 6 | rating | Q21 slow-mo level tag regression, Q14 take_menu_lock | c47menu rating.rs, slowmo.rs, badass.rs |
| 7 | jungle | Q32 C4_1 detection ranges, stuck guard behind a tree root | c47menu detection / suspicion (C4_1) |
| 8 | movement | Q42 NaN on sneak after a standing turn (FIRST), Q16 crouch_d slide, stairs jank, strafe slide | c47turn crouch_legs.rs, walk code |
| 9 | gfx | Q30 load-screen turntable shimmer / z-fight, Q15 soft_shadows, Q40 ExitProcess start-up log | c47menu turntable.rs, c47gfx |
| 10 | tools | Q22 monitor-independent resolution tests, Q23 own clips in build_mod (Antigravity J6 note), Q29 music 90 + the stray 00:32 run, Q39 test-step budget (Antigravity J4), Q41 headless own_profile timing (Antigravity review of Q12) | tools/tests, tools/build_mod.py, make_playtest.py, tools/re/headless.py |

Game-free alongside: Antigravity J1-J7 (comms/JOBS-1222.md), Qwen nightly first look, the c47-work-shift routine.
Second window: whatever is still open, then the full run and playtest 042.
