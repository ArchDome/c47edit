# Second reading, 01-01 morning shift: coin-gesture, searchlight-2, load-view-2, shared-audit

Read only: no game, no build, no tests run. Each branch read as its diff from b11-j10 18d7e0783 (A3 with four helper reads; every
finding below re-read by A3 in the branch itself). Line numbers are those of the branch heads: coin-gesture 367f4d627, searchlight-2
988443903, load-view-2 0594a4419, shared-audit 226fb4b03. PROVEN = follows from the code; nothing here was seen in a game.
Points looked at per branch: what a player meets with the switch OFF; a pointer kept across a load; a flag, state or time scale
left set; a test made easier; files outside the branch's job.

**Verdict: coin-gesture TAKE, searchlight-2 TAKE, load-view-2 TAKE, shared-audit FIX FIRST (the audit tool and its note only;
its reader change, installer hook and test can go as they are).**

## Findings, worst first

1. **shared-audit: the audit never turns `script_size_limit`, yet the note says every level switch was turned.** PROVEN, shared-audit
   - Where: `tools/re/shared_audit.py:61` starts recording the switches asked (`B.F.seen = set()`) only when `build_mod.main()` reaches
     its level loop (`for rel in sorted(rels)`, build_mod.py:2184). `script_size_limit` is read only before that, at build_mod.py:2142
     (`BIG_SCRIPTS = on("script_size_limit") and patch_gsc(...)`) and :2145, and nowhere else. So it is never in `asked`, and the
     turned set at `shared_audit.py:130` (`asked | {"bake_pistol_slides"}`) never holds it. `BIG_SCRIPTS` decides 58 places in
     build_mod.py, most of them level edits in patch_level (lines ~607-1266).
   - What a player could meet: an install with script_size_limit = no, or one whose gsc.dll is not known (build_mod.py:2145 then turns
     BIG_SCRIPTS off by itself), builds the levels down a path the audit never built. An edit lost there is, since a2ff1dd1e, only a
     "Note:" line in the player's installer (`tools/installer/c47rr_install.py:790`) and the install finishes with that detail as
     in the original. Not shown that such a loss exists: only that this path was not looked at.
   - The note (`tasks/notes/shared-audit.md:1`, "Every level switch turned round alone") and its table ("101 of 101" etc.) then claim
     more than was done. Its "Not covered" list does not name it.
   - Cure: add `script_size_limit` to the forced set at :130 as `bake_pistol_slides` is (or record `seen` from `load_features` on), run
     the levels again with it, and name it in the note. The other switches read before the loop were checked: they are preconditions
     (missed() lines) or ini text, not level edits; `script_size_limit` is the only one that changes levels.

2. **shared-audit: a build that failed quietly counts as clean.** PROVEN that it is not looked at, GUESS that it happened (note)
   - Where: `shared_audit.py:78-79` store each build's `missed` lines and its built zips, but `report()` (:135-141) prints only LOST and
     ERROR. build_mod turns some failures into a `missed()` line and goes on (e.g. hideout_zip's try / except, build_mod.py:1740-1749),
     and a level that was not built at all has no lost edit either. "0 errors" in the note does not rule these out.
   - Cure: report a row whose `missed` differs from its level's default build, or whose `built` lacks its level.

3. **coin-gesture and shared-audit: the player's installer now goes on after a lost edit.** PROVEN, a decision to confirm (note)
   - Where: commit a2ff1dd1e (in both branches: coin-gesture carries it, shared-audit has the same change cherry-picked):
     `tools/c47spk.py:406-407` calls `ON_SHARED_EDIT_LOST` instead of raising when it is set; `c47rr_install.py:790` sets it to print
     "Note: ...". Our own builds still stop. This is outside coin-gesture's job ("review of join10"), and it is what item 1 leans on.
   - The player sees: on a mix of switches nobody tried, one small edit stays as in the original and one "Note:" line among hundreds
     says so, where before it was "Install failed". The commit says this is wanted (as before 12-31); worth the owner's word once.

4. **coin-gesture: the coin item's model changes for every player with coin = yes (the default).** PROVEN, note
   - Where: commit aa8f685c9, `tools/rr_coin_item.py:208-220`: the coin's mesh gets a ZGEOM_ItemState routine, so 47 now holds a coin he
     can see. It does not depend on coin_gesture. It is the coin-stays fix the branch builds on, and it needs the levels built again
     (mission and laptop zips). Take it knowing that it changes the default game.

5. **coin-gesture: a throw is counted before it is known to happen.** PROVEN, test counter only (note)
   - Where: `plugins/c47menu/src/coin.rs:227` `*dbg(0) += 1` before `way(h)` is asked; when no way is found nothing is thrown but the
     counter moved. A player sees nothing; a test reading dbg(0) as "thrown" could read one too many.

## Checked and clean
- Switch off:
  - coin-gesture: `[Coin] Gesture` defaults to 0 (coin.rs:733, into coin_hand::init; CH_ON stays 0). The throw goes down the old path.
    build_mod and features.ini: coin_gesture = no.
  - searchlight-2: `sl_init` returns at Enabled=0 (searchlight.rs:65). `sl_install` returns while ON=0 (:71), so there is no BeginView
    hook. build_mod's level pieces (:774) and the Enemy.sdl patch (:1211) are both behind `F.get("searchlight", False) is True`.
  - load-view-2: `ViewAfterLoad` defaults to 0. view_load.rs `on_save` only clears an RR_ViewAt an earlier switch-on save left
    (:84-117), and `after_load` returns when off. c47turn's `view_kept` acts only on a change of c47menu_view_load[0], which stays 0.
- Loads:
  - coin-gesture: `coin_hand::reset()` runs on every new copy of the mission (coin.rs:206).
  - searchlight-2: the pieces are re-checked every picture and dropped when 47's pointer changes; the GL objects are rebuilt when the
    context changes.
  - load-view-2: FOLLOW_CAM is this frame's camera. It is set just before its only reader.
- Flags: none left set in the three. VKEEP_LEFT lasts at most 30 camera frames. The searchlight's GL state is pushed and popped.
  - searchlight (helper note, not a fault): the next-look and next-sound times are cleared only when 47's pointer changes. The note's
    F5 / F9 run shows the sound back after each load.
- Tests:
  - None made easier. test_coin_stays is stricter (the coin is taken away before F9 and the load must bring it back).
  - test_scene_budget_static: RATCHET 228 -> 229, for load-view's RR_ViewAt, as its header asks for a new scene int.
  - test_patch_anchors: searchlight's OWN_CASE row still FAILs without its C2_2 change.
  - test_shared_dbl_static: gains 1d-1f.
- Scope: searchlight-2 and load-view-2 touch only their feature, test, clip, note, build and installer labels. coin-gesture also
  carries c60298c2b (two static tests follow the code), c4b600e3f (W25, the rope gun) and a2ff1dd1e (item 3). Those are tests, notes
  and the installer line.

## Not proven here
No game or build was run for this reading. load-view-2's own note lists what is still open: no person has played it, the sniper
scope was not run, and there is no load during a film.
