# Second reading: the kept level print (b15 item 2, f5fbf7f08) and WM_SV 17 (d465b9afb), on b11 (autopilot shift 01-01 20:27)

By reading and by counting files. No game was run for this note.

## The reason for the kept print does not hold
- "C1_4 has two prints, m8ceb25a8 and meec63c8b" (notes/saves-fix.md, 12-23) is wrong. eec63c8b is the print of the clean **C2_2**, 8ceb25a8 that of
  the clean C1_4 (XOR of the characters' group names, reckoned from the 13 clean level zips). The 20:51 save of 12-23 was made in another mission.
- All m*.sav files left in the 142 test installs under C47-wt (82 files): every one has the clean print of a mission, or 045's C1_4 twin
  (80eb25e0, four added men). Not one drifted print. That is no proof that it can never drift (most of these saves are made early in a mission).
- So "a save after a drift can vanish from F9, 045 / 046 too" has no case behind it that I know of. The other saves of that story were hidden by a wrong NAME:
  see job MU10 (branch mission-name).

## The change itself: no wrong key found in an ordinary game; two points
1. **After a load the kept print is taken from the world the load has restored** (looks start when CK_PHASE and SV_LOADING are 0). If a level did drift,
   that is the drifted print, and the saves made before under the first one are found neither by the key nor by the live print (both are the new one).
   So the cure would not cure the case it was written for. Cheap: after a load take the loaded file's own print (Head.level, unsalted) for the push.
2. sv_kept_frame does not look at scan_gen: a cut walk counts as a look. Two cut walks alike (same size and print) would keep a wrong print for the
   whole mission, where before only one key press was hit. Unlikely (a rested walk reads size 0 and starts the count again). One line: note scan_gen before the walk, drop the look when it moved.
Seen and fine: the second place under the job's and the home's salt; a 0 in sv_prints for free_slot (a file name nobody uses); list and pick take
the same file; KW_HERE and the load report compare like with like.

**Advice:** leave f5fbf7f08 out of build 15, or take it with both points cured. It adds a second truth to every save key for a fault nobody has shown.
The order "3 checks, a game row with a real drift" stands: without such a row there is nothing to cure.

## d465b9afb (no key ends in silence): TAKE
Each early end of the repeated key now says what a press would say. Nothing found against it.
