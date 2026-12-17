# Playtest 022 full checks (main 1889191, 2026-12-10 09:15-10:36)

69 runs: 65 PASS, 4 FAIL. Logs: tools/test-results/checks-022/ (not in git).

FAILS:
- saves_falling 0/2: falling flag never comes up on a real drop (y 562 -> 344), F5 mid-air saved. Stairs/landed checks ok. -> saves lane
- disarm 1/2: run 2 'fetch: no second gun' FAIL (all else PASS). -> disarm lane
- throw_repeat 1/2: run 2 C1_2 '47 not found (no level loaded?)' at throw #9 after F9s (QuitLevel route?). -> saves lane

Not run: make_playtest --check (creates a folder; runs as part of the build), sneak_head_probe (no such file).

```
saves_ragdoll	run1	rc=0	29s
saves_ragdoll	run2	rc=0	31s
saves_drag	run1	rc=0	80s
saves_drag	run2	rc=0	82s
saves_dead	run1	rc=0	69s
saves_dead	run2	rc=0	67s
saves_special_bodies	run1	rc=0	91s
saves_special_bodies	run2	rc=0	91s
saves_uzis	run1	rc=0	85s
saves_uzis	run2	rc=0	88s
checkpoint	run1	rc=0	97s
checkpoint	run2	rc=0	97s
saves_respawn	run1	rc=0	80s
saves_respawn	run2	rc=0	80s
quick_restart	run1	rc=0	8s
quick_restart	run2	rc=0	8s
saves_f9_early	run1	rc=0	62s
saves_f9_early	run2	rc=0	66s
saves_falling	run1	rc=1	48s
saves_falling	run2	rc=1	48s
saves_input_lock	run1	rc=0	52s
saves_input_lock	run2	rc=0	52s
saves_c1_4_staff	run1	rc=0	270s
saves_c1_4_staff	run2	rc=0	269s
saves_load_theme	run1	rc=0	138s
saves_load_theme	run2	rc=0	132s
disarm	run1	rc=0	38s
disarm	run2	rc=1	26s
walk_feet_ported	run1	rc=0	64s
walk_feet_ported	run2	rc=0	46s
walk_feet_ported_crouch	run1	rc=0	100s
walk_feet_ported_crouch	run2	rc=0	100s
head_follow	run1	rc=0	22s
head_follow	run2	rc=0	22s
head_follow_armed	run1	rc=0	25s
head_follow_armed	run2	rc=0	25s
badass_rating	run1	rc=0	69s
badass_rating	run2	rc=0	64s
grade_keys	run1	rc=0	6s
grade_keys	run2	rc=0	7s
post_crt	run1	rc=0	4s
post_crt	run2	rc=0	4s
map_pad	run1	rc=0	11s
map_pad	run2	rc=0	14s
map_zoom	run1	rc=0	9s
map_zoom	run2	rc=0	10s
map_hand	run1	rc=0	4s
map_hand	run2	rc=0	4s
throw_repeat	run1	rc=0	407s
throw_repeat	run2	rc=1	451s
knife_flight	run1	rc=0	117s
knife_flight	run2	rc=0	117s
throw_hits	run1	rc=0	73s
throw_hits	run2	rc=0	42s
crouch_turn	run1	rc=0	31s
crouch_turn	run2	rc=0	21s
steady_turn	run1	rc=0	5s
steady_turn	run2	rc=0	4s
crouch	run1	rc=0	16s
crouch	run2	rc=0	10s
sprint_omni	run1	rc=0	7s
sprint_omni	run2	rc=0	6s
walk_directions	run1	rc=0	23s
walk_directions	run2	rc=0	23s
load_timeline	run1	rc=0	47s
soak_seed1	run1	rc=0	229s
soak_seed2	run1	rc=0	134s
DONE
```
