p="tasks/notes/join-11d.md"; s=open(p,encoding="utf-8").read()
a="\n## The prompt's rows"
s=s.replace(a,'''- course_pure.rs: a2-course-par's words win ("computed target 38.0 s": worked out from the level, nobody has run it); test_words_par_static.py asks for them.
- test_scene_budget_static.py went red at 237 of 222: Boris' quiet way (part 1) patches guard.sdl, but only C2_2's copy, and was counted in every mission. Now it counts in C2_2 only,
  with two checks that this is so (build_mod's line; sleeping_bomb.rs writes nothing without that script's word). C1_4 stays 222, C2_2 has 209 of 512; the ratchet is not raised.

## Checks (no game)
- cargo check of c47menu after each merge: clean, 0 errors; at the end c47menu, c47hud, c47turn clean.
- test_plugin_units: 1157 unit tests pass; red only "a shipped .c47tt checked" (needs a build). test_signatures --static: 348 calls, 10 fields, 0 mismatches.
- Statics: 185 of 193. Red, the same lines as on 11c: chal_page_fix, clean_scene, draw_records, economy_dbg, lift_gates, paper_fit, rule9_keep, used_tags (draw_records and lift_gates want a built install).
'''+a,1)
open(p,"w",encoding="utf-8",newline="\n").write(s)
