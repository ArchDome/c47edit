# The shop's [2x] box (branch dual-2x, 2026-12-25)

Owner: bring the 2x (bring two) option back for pistols, and it must not clip through the shop text.
Marks: (M) measured, (R) read from code or files, (G) guessed.

## Why it was off
- (R) It was never switched off: `dual_pistols = no` is the default since its first commit 0acc8916 (12-10); only the
  playtest preset had it on (playtests 040-043: DualBuy=1). Now `yes` in features.ini.

## The overlap
- (R, M on a 640x480 test picture) The old x was 356 minus the list's screen place, worked out ONCE at Activate, before
  the windows are laid out (36 short: drawn at page x 392, not 356). Only y was followed later (d8a48497, "done" at 030).
- (G) On a wide screen (853x480 units at the owner's 2560x1440) the page is centred, 106.5 further right. If that is in
  the sum at Activate, the box is at page x 285: on the Hardballer, silenced Beretta and Desert Eagle names. No picture
  of a wide shop page with the boxes exists. `test_shop_dual.py --old --shape wide_hud` settles it: overlaps = right.
- The old test only ran at 640x480, where nothing overlaps.
- (M) The old "2x" also sat ~4 units under the text line and on a half unit (letters lost lines).
- (R) [FILL] had the same fault (kept at SCREEN x 500, so 106 too far left of its place on the owner's screen). Fixed too.

## Now
- The box is a child of the list, placed from the row's live "-" button: right edge 6 units before it, on the ammo
  count's line, `[2x]` in the row's font; dim = off, bright = on. No screen numbers. dual_pure.rs has rule + money.
- A pistol name that would reach it is shortened with ".." (whole name on the (i) page). No stock name needs it (M, 640x480).
- Click area = the drawn text, one row high, cut at the list's edge. Arrows / D-pad stop on the boxes and [FILL].
- Rows with no checkbox (above 47's price class) and every non-pistol row (the coin too) get no box.

## Money and hand-over
- Old 2x click on a ticked gun unticked and ticked it: that also sold the ammo picked for it (R 0x0fd32c60). Now only the
  second gun is paid / given back. Too dear = the game's own flash, nothing changes.
- Old hand-over: a message to 47 within 60 s of the laptop closing; a slow start lost a paid gun, a restart never had it (R).
  Now the second gun is on the game's own list of bought items (lSelectedItems), so it is loaded like any bought gun.
- Restart / retry goes through the laptop: the pair is bought again with the game's own re-tick, if the money is there.
  Remembered while the game runs, not across quitting it: then the first gun is ticked again and 2x is off.

## Known worries (combat-fix.md 45-46)
- #5 [FILL] x scans: only checkbox clicks sync now. #6 address reuse: the page build resets everything.

## Which pistols
- Pair: Hardballer, Beretta 92, Beretta 92 silenced, Desert Eagle, Derringer; Silverballer + Silverballer SD only with
  new_silverballers (default no). Only where that laptop sells them.
- Not: Uzi (the game refuses it in the left hand), sawn-off (dual works in a test, but no second copy), everything else.

## Saves
- (R) Items are saved by name and the level's print is made from the characters: a save with two pistols has both; a save
  from a build without the copies loads. No format change.

## Game steps, in order (none run yet)
0. ship.lock gone. `python tools/build_plugins.py` (it rewrites mod/assets/dsoal/c47load.dll: `git checkout` that one),
   then build TEST from this worktree (dual_pistols = yes comes from features.ini; new_silverballers stays no).
1. `python tools/tests/test_shop_dual.py --old --shape wide_hud` : must FAIL (overlap). If it passes, the cause above is wrong.
   `--old --shape stock` should pass its overlap checks. Keep wide_hud_old_top.png = the real "before".
2. `python tools/tests/test_shop_dual.py --shape wide_hud`, then `--money`, then the whole test with no options.
3. test_shop_menu_fixes, test_shop_fill, test_shop_fill --dual, test_shop_buy, test_shop_stale_state, test_signatures
   (live part), test_dual_quickkeys, test_dual_reload, test_saves_giveall_uzi.
4. Old save: F5 in a build with dual_pistols = no, F9 with this one. Not scripted.
5. D-pad on a real pad over the boxes. Not scripted. 
6. `python tools/tests/mutate.py shop_dual`.
7. Last: `python tools/re/clip_dual_buy.py` (refuses unless step 2 passed whole). Mock-up until then:
   tools/scratch/mock_shop_dual.py.

## For the merge
- coin-shop makes `entry` in dual_buy.rs pub(crate): same line here, keep that `pub(crate)`.
- FIXES.md 82 ("2x text overlaps the gun name" done) was only true on 4:3.
