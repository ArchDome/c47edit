# Antigravity test 2: the other 33 switched-off features (2026-12-20)

Same job and rules as tasks/antigravity_test_1.md (read that file for the commands, the columns and the token rules;
don't read anything else). Your 15 rows from test 1 were checked against the code and were right; keep the same care,
and keep saying "ask" when you can't tell.

Append to `tasks/notes/offswitch-audit.md`, under a heading "## The other 33", one row each for:

coin, knives, throw_any, elevator_body_ride, elevator_knife_exit, weapon_wheel, takedown_anims, profiles, eax_tuning,
suspicion, detection_tuning, noise_stance, alert_levels, notoriety, witness_reports, door_notice, patrol_checkin, lean,
playtest_debug, hd_textures, furniture_physics, furniture_break, smooth_head_2, smooth_limbs, squid_head, char_light,
talk_anims, hitman_pain_voice, garrote_drag, contracts_walk, fight_music, stencil_shadows, texture_filter_all

Known decisions to use instead of guessing:
- garrote_drag: the owner decided on 2026-12-20 to remove it (write **remove**, "owner decision 2026-12-20").
- contracts_walk: the movement review (tasks/REVIEW_PLAN.md, test card 1) decides it; write **ask**, "movement card".

Then add a short section "## Groups" (at most 10 lines): features that belong together and should be decided as one
(for example the suspicion / detection / alert / notoriety / witness family), each group in one line.

At the end, the same two lines as before: tool calls you made (count every command you ran), and quota before and
after (ask the owner, they can see it).
