# Q59 / Q60 / jump clock finding (2026-12-24 night, branch worktree-agent-aa3148eb456386598)

## Q59 and Q60 were already merged; checked on current main (a6725e7b)
`run_all.py lr_modkeys messages menu_overlap take_menu_lock jump_clear test_signatures`: all PASS.
- lr_modkeys "L Alt bullet time" False: the TEST was stale (Left Alt is Jump by the owner's wish). 15879729 writes JumpKey=0
  in its ini.
- messages, empty fast forward band: the TEST was stale (held Left Alt; fast forward is the middle button). 15879729.
- menu_overlap, keys page row 19: the PLUGIN was wrong (the middle button's name ran into "Fast forward (hold)"); now "MMB"
  (options.rs, 5a27e834). test_keys_page's name table follows.
- take_menu_lock: the TEST's timing was wrong (samples taken past the end of the hold), 5b096a7c, tasks/notes/q60b-take-timing.md.

## Jump: the game clock going back mid-hold (Antigravity, REVIEWS.md, jump.rs:147)
Right, and worse than the nit says. `gt - JP_T0 < 0` made `expf` take a large positive argument (the `.max(-10.0)` only
bounds the other side): the hero's charge became NaN and stayed there. A release after it jumped with the old hold.
Fix (jp_note): `charging && gt < JP_T0` drops the hold (charge 0, nothing answered); a key still down starts a fresh one
on the next update. A clamp alone would have left the charge at its minimum until the clock caught up.
test_jump 9: the engine rewrites its clock every frame, so the test moves the hold's start into the future instead
(c47menu_jump[11] = &JP_T0). Without the fix: charge [nan x 8], both part 9 checks FAIL.
Not tried: a real load while the key is held (with Left Alt, pressing F9 cancels the hold before it can happen).

## Running build_mod.py by hand in a .claude/worktrees checkout
It needs `PYTHONPATH=J:\GameDev\mind palace\tools` (c47_to_glb) and cwd `tools/`; run_all refuses a test install older
than the plugins.

## Final runs (with the fix as committed)
- `run_all.py lr_modkeys messages menu_overlap take_menu_lock jump jump_clear test_signatures`: 6 of 7; jump failed only on
  the release check, with an earlier variant of the fix that restarted the hold in the same update (the posted key-up is
  seen one update later, so a tiny new hold was released). The committed fix answers nothing on that update.
- `run_all.py jump jump_clear menu_overlap` (rebuilt): 3 of 3 PASS (menu_overlap's second pass tonight; no write failure).
