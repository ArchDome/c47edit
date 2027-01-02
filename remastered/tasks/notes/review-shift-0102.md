# Second reading, shift of 2027-01-02 00:27 (by reading and git only, nothing played by the reader)

Read by the shift; the branches were written in the shifts of 01-01. Compared with b15-kept 954540b6e (base of build 16) and a3-16cure d48924433 (16r).

## stance-save 5ef52c00b: TAKE
- Bits: QUICK 16, MOM 17, DIFF 18, BIG 19, EASY 20 to 22, WI_WHOLE 23 (b15-kept), stance 24 to 27. No clash. The readers of Head.used in saves.rs, sv_pure.rs, mom_pure.rs
  and saves_menu.rs mask what they want (count = low 16 bits), so four more bits disturb none of them. 16r's save mark is in Ck.dress[38], another field.
- The head is written in the right order: ss_put clears and sets only its own four bits, the later tags are added after it.
- Left-over crouch (Ctrl held at the F9, key up in the load): load_lock's release does not raise CROUCH_GEN, so it does not make the waiting stance "moved". Right.
- An old save (no bit 24) leaves him standing, as before; an older build ignores the bits.
- Merges into b15-kept 954540b6e without a conflict (git merge-tree; not compiled together).
- Small points, none a reason to wait:
  1. F5 pressed after an F9 while the stance still waits (ladder, fall, body, full-body clip; 5 s at most) saves him standing: ss_put reads the 47 of that moment, not WANT. Rare.
  2. 16r's box check after an old save uses the standing box. An old save has no stance, so the two never meet; if that check is ever used for new saves, a 47
     crouched under something low would be pushed out.
  3. The author's own open points stand: no load from the list, the main menu or a respawn was played; the old pad layout's toggle needs one press more.

## c22-shadow-gun 0a8a2edbc, shadow.rs: reads right, waits for its games
- SOON is cleared at the top of each look and set only for reasons 3 (runs) and 4 (weapon) on dark ground; it changes when the next look comes, never what counts as seen.
- Cost: a guard who sees a running or armed 47 on dark ground is asked every 0.25 s instead of every 1 to 3 s, until he has noticed him. Not measured.

## storage-door 86f964d54
- Since laundry-play be2d81590 (read by account 2, TAKE) only tests, a clip script and notes changed: no second reading owed for code.
- Conflict with b15-kept only in tools/tests/test_scene_budget_static.py: RATCHET is 235 there and the branch adds 1 (RR_ViewAt, load-view). Count again after the join, do not guess.

## Others tried with merge-tree against b15-kept: lift-others, pad-save, ending-case, c22-shadow-gun: no conflict, one by one, not all together.

## For playtest046-page.md, if 046 becomes 16r (proposal, the page itself not touched)
- OUT: "do not load a C2_2 save from the main menu". 16r holds mission-name, which also names a wrongly listed older save right by its print (shown on branch mission-name, not on 16r).
- IN (one line): "Known: if 47 cannot walk after you load a save made in 045, load an older save from the list (F6). New saves are cured." Only if A3's rows on the old stuck save say so.
- The header (package, zip, checker) names 15p.
