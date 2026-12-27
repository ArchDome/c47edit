# a3-review2 (2026-12-24): three readers over 23f8002a..next-merge (ab3b5e77)

Read only, no game runs. Reader 1: plugins/. Reader 2: build_mod.py, rr_laptop_silverballer.py, the glTF importer
(c47_glb.py), c47_tex_redraw.py / c47_tex_options.py, test_glb_import.py, test_patch_anchors.py. Reader 3: clashes
between the seven merged branches. Each finding below was checked again in the code by me (account 3) unless it says
"reader only". throw_any.rs, disarm.rs, takedown.rs and rr_enforcers.py were left out.

**Bottom line:** no crash, no F9 / level-change fault and no double or skipped patch that the code shows. Two save
edge cases, one wrong trap log after a DataHeal repair, and a list of raw patch sites that remain.

## Findings (checked in the code)

1. **DataHeal repair makes the write trap's next log wrong** (shown; playtest logs only). data_trap.rs:128-134 `arm()`
   copies the page only when it re-protects it. heal_tick (lib.rs:792, before trap_tick) makes the page writable
   itself, writes through write_nofault and puts 0x02 back (data_heal.rs:52-60): no fault, so the trap's COPY still
   holds the damaged bytes. The next caught write on that page reports the repair as part of its diff and may add
   "KNOWN SPOT CHANGED" (changes(), data_trap.rs:112-127). test_data_heal's playtest game does exactly this (spot 3 on
   page 0x23c000 after spot 2 was repaired). Fix idea: after a repair with the trap on, refresh the trap's copy of
   that page (call arm() or copy the 4 KB). data_trap.rs is no-touch for us: for its owner.
2. **Save: a failed final rename leaves the slot empty** (shown, rare). saves.rs:664-671: sm_archive moves the old
   save to archive\ first, then MoveFileExA(tmp -> slot). If that fails (antivirus or indexer holding the file), tmp
   is deleted and the function returns false: the slot is empty and the old save is only in archive\, which the
   browser does not list yet. Nothing is lost for good. Fix idea: archive after the rename succeeds (rename the old
   one aside first, put it back on failure), or keep tmp on failure. saves.rs is no-touch: for its owner.
3. **Save: the loose-item check after a load can duplicate or drop an item** (possible, timing). saves.rs:2682-2722
   witems_verify, called from WM_SV 10 (:1468) up to 6 times 0.5 s apart: a saved loose item that is not a world item
   counts as a lost drop. If 47 picks it up in those ~3 s, `have > want` drops it again. If a guard or a script takes
   it, 47 is given a copy (MSG_ADDITEMTOINVENTORY) and the next round drops that copy: two in the world. A drop that
   takes over 0.5 s to land does the same.
4. **Raw "VirtualProtect, plain write, put back" sites remain** (shown for saves.rs:976-979; the rest reader 3's
   list). startup-death-1224.md:78 names only c47gfx trace.rs and playtest.rs as not converted. Also: saves.rs:976
   (system.dll's GetAsyncKeyState import slot, the same slot load_lock.rs now writes with write_slot),
   npc_collide.rs:169-171, dsmute.rs:127-131, first_person.rs:663 / :737, c47gfx cloud.rs:26, rast.rs:54,
   sway.rs:63, playtest.rs:874 / :1589 / :1663. Job 22 (branch a3-vprot-test) makes a test of this list.

## Possible, not reachable today (reader only)

- DataHeal's promise "the trap has logged the writer by then" (data_heal.rs:7) holds for one write: trap_tick waits a
  tick each time RN moves (data_trap.rs:175), so a busy writer can be repaired before it is logged ("nothing changed").
- build_mod.py:1120-1124: `if hm:` runs stock_pistols and texture_all_faces on every hand-made laptop (today C1_1,
  C1_2, C4_1), not only C1_2 as the comment says. A no-op on C1_1 and C4_1 today (checked against the data).
- rr_laptop_silverballer.py:108-118 texture_all_faces: a mesh with lightmap faces and no uv2 space would get uv2
  pointed past CVUP; today's meshes have none.
- c47_tex_options.py:58: a SIGNS entry set to "redraw*" needs PNGs that are not in git (FileNotFoundError stops
  the texture step). No sign uses it.
- startlog.rs quit_facts reads System.dll's import slot at RVA 0x33024 without ok() or a version check (the
  GetMessage gate already did the same; not new).
- vprot write_nofault assumes a 4-byte WriteProcessMemory lands as one store (not guaranteed, no failure shown).

## Checked, nothing

vprot.rs (no endless write_code / write_nofault loop; init before every caller), c47gfx focus.rs / startlog.rs /
glcount.rs / post.rs, c47turn crouch_legs.rs / feet.rs / lib.rs (jmp lengths, patch order), c47menu data_heal.rs,
playtest.rs, sv_pure.rs, checkpoint.rs, load_lock.rs, items.rs, overlay.rs, shop_rows.rs, cursor_aim.rs; build_mod
got() (no patch skipped or doubled, NOT APPLIED only notes), stock_pistols, c47_glb fill_untextured (counts and
bounds unchanged), c47_tex_redraw.py (not imported by the build). Between branches: no two patch the same HitmanDlc
address; the 8ab8184b hand merge of test_plugin_units keeps both sides; the C47_ALONE headless lines appear once;
GameGone is still caught by the old except clauses; the new [Saves] keys and DataHeal are each defined once; vprot
COUNTS are per plugin, so heal retries cannot touch test_vp_race.

## Test gaps (reader only)

- test_patch_anchors stubs voice_ready=True and forces disguise_enforcers off, so a build without the voice wavs and
  the real C1_4 stack under rr_enforcers are never checked (also in a3-huntcheck.md).
- test_data_trap_session.py leaves DataHeal on, which weakens its byte check (line 63); the KNOWN SPOT check holds.
- test_glb_import.py:48's comment puts the 6 untextured faces in c47edit's slide; they are in the hand-made C1_2
  laptop's SD and Silverballer Slide.glb.

Process: ab3b5e77's trailer says "Claude Opus 5.6"; the rules ask for 5.5.
