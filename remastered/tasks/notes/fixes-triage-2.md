# FIXES.md triage, part 2 (lines 737-1723)

Method: grepped every `- [ ]` / `- [~]` marker (and `* [ ]`) between lines 737 and 1723. Only 3 open items exist in this range (the rest of the range is `[x]` or prose). Evidence from the file's own status notes plus `git log --all`.

| line | item | verdict | evidence | next step |
|---|---|---|---|---|
| 1072 | Full save system (menu save, load any earlier save; branch saves) | OPEN (mostly delivered; tail remains) | Steps 1-5 DONE in-entry: doors 4318be5, world items 91fe00c (tests/test_saves_items.py), scene values efefa94 (tests/test_saves_scene.py), guard alert state 23d37ca; 269 saves commits since, plus tests/test_saves_all_levels.py, test_saves_respawn, messy soak. L1 "load without death/laptop" is reported as landed (61b9092 F9/QuickRestart use the game's restart, ffb9e3d no death-camera cut). The entry's own text still lists NOT done: per-character script member variables (iRefTarget, tLastSuspectPos, iStatus, timers) and rebasing saved System.GetTime() values; scene bools/global store | Retitle entry to the remaining gaps: (a) guard script state {state, members} save/restore, which is also the root cause of the patrol-facing bug at FIXES.md line 9 (feb5644 owner note), (b) time rebase, (c) bools. Size L (a), M (b). Owner: after playtest, confirm the entry can be closed as "good enough" |
| 1598 | BACK BURNER: zoom + pan gun preview in buy screen | OPEN (deliberately back burner) | "Not started"; no commit touches zoom/pan of the shop preview (git log grep: only unrelated shop-preview model commits 0b75bff, 8d95387, 0817c94). Unrelated map-zoom item at 1750 is [x] | Nothing until the owner promotes it. Size M (RE of helper object vtable 0x0feb7fa0 + input). Could be marked OWNER: ask "still wanted?" |
| 1601 | Higher-resolution HUD elements, laptop briefing text (FreeType glyph size) | OPEN (researched, not implemented) | Research notes only. Related but not equivalent: 6e3c065 (HUD/menus/laptop drawn without MSAA, clean text edges). No commit raises the FT_Set_Char_Size dpi | Implement plan: raise dpi 72*k in ZTTFont load (0xfd4cd90 / FT_Set_Char_Size 0xfe8e110), divide quad size + advance in the 0x60 glyph record; check page limit. Size L (needs RE) |

## Counts
- DONE: 0
- STALE: 0
- DUPLICATE: 0
- OWNER: 0 (items 1072 and 1598 each carry a one-line owner question, but kept OPEN)
- OPEN: 3 (1072 M-L tail, 1598 M, 1601 L)

## Top still-OPEN items
1. 1072 saves tail: guard script members + time rebase (fixes the C2_2 patrol-facing-backwards bug, line 9).
2. 1601 hi-res laptop/briefing text (FreeType dpi change).
3. 1598 gun preview zoom/pan (back burner).
(Only 3 open items in this range.)
