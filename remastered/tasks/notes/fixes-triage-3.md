# FIXES.md triage, part 3 (lines 1724-2684)

Read-only, game-free. 21 open (`[ ]`) items found in range; no `[~]` items. Evidence from git log / tests/ file listing (tools/tests).

| line | item | verdict | evidence | next step |
|---|---|---|---|---|
| 1904 | Input actions + controller support (planned) | DONE | Stage 1 9fc5abf (test_controller_menus.py); stage 2 gameplay sticks 3a22adb/38edf7b, tests test_pad_game/pad_mission/pad_sticks/controller_game; the item itself already has "[x] STAGE 1 DONE" inside | Tick the box (stage 2 done) |
| 2030 | In-mission save / load (BACK BURNER) | DONE | a70c806 "one save system - F5/F9 quicksave", respawn loads newest save; many later saves fixes (9a90fea, b39100f, 0fecf5f test_saves_poison_dinner) | Close box; research text is historical |
| 2340 | C1_4 "Change Tzun voice preset" (SoundSet 1290) | OWNER | no commit | Ask: which character's voice should replace his? |
| 2341 | C1_4 render distance (Far 4000 / Draw_Distance 6.0) | OWNER | Measured 2026-11-29: not the camera Far; no fix commit | Ask: exact spot in the garden where Lee Hong vanishes |
| 2358 | Turning jitter -> steady_turn; crouch+turn stand-up not reproduced | OWNER | 99a9033 (turning no longer on a dime), SteadyHead in c47turn, test_crouch_turn gate (e9dd110); owner confirmation still pending | Ask: is turning still jittery in latest playtest; which key/level makes 47 stand up |
| 2366 | Restored Death Sounds - which sounds | OWNER | nothing found; text says needs clarification | Ask: which death sounds / level |
| 2367 | Fixed holes in Find Uwa | OWNER | no commit | Ask: which level / where in C4_x |
| 2368 | Guards yelling at you in Pablo's drug den | OWNER | f375304 "drug lord taunts in the world" touches dialogue only | Ask: level (C4_3?) and when (disguise?) |
| 2369 | Make Bomb Illegal item / bomb remote crash | DUPLICATE | same as 2676 and 2679 | See 2676 / 2679 |
| 2393 | Fix muted derringer audio (C1_4) | DONE | 7099b0a + 17eac73 weapon_sounds, Derringer = pitched-up Beretta; tests test_weapon_sounds, test_weapon_sounds_live, test_derringer_live (c2dadd0) | Owner listen-check only; tick box (line itself says owner to confirm) |
| 2417 | Remove invisible walls around guard tower (C1_4) | OPEN | no commit; blockers are pathfinder_pos ZBoxPrimitives; needs real-shot ragdoll test | S-M: remove/shrink those boxes, test a shot off the tower |
| 2421 | Make the sea wider than a puddle (C1_4) | DONE | d7d7114 wide_sea (edges 400 m further, UVs re-projected); 0470952/f49ed8c sea NoWalk 0; no dedicated test | Owner eyes-on: does sea look wide enough (commit says "not seen in game yet") |
| 2436 | Lower rooftop railings for better sniping (C1_1) | OPEN | no commit; mesh vertex scaling known to work | M: need which rooftop (ask owner), then scale parapet vertices |
| 2439 | Tribe chief crown / earrings (C4_1) | OPEN | only findings df31d9a; mesh/texture surgery not done | M-L: add back faces to crown, use texture alpha on earrings |
| 2448 | "Not started yet" list (railings, Diana rules, C1_2 kitchen/crane, C1_3 key/knife/shutter shadows, C1_4 safe/car, suit routes, C4_1, C4_2 jaguar, economy, Oyabun grip, disguises, briefing) | STALE | Status roll-up from 2026-11-30; most sub-items tracked elsewhere (2417, 2436, 2439, 2676) and many later done | Delete; re-triage any survivor as its own item |
| 2520 | Display modes: Sharp vs Retro with CRT | DONE | 9d3aa42 CRT=1..3 presets, 344d104 CrtOnHud, e54a49d Settings window with display mode | Tick box |
| 2550 | Retro mode needs your choice (hook DDraw vs dgVoodoo/ReShade) | STALE | Superseded: c47gfx in-plugin CRT (9d3aa42) shipped, see 2520 | Close |
| 2554 | Optional: shrink/move menu swirl (--cam-z -400) | OWNER | nothing found | Ask: is the menu logo swirl size fine now |
| 2557 | Silverballer as a separate shop item | DONE | 87aa51d ShopSilverballers follows new_silverballers; 0817c94 Silverballer SD in shop; tests test_silverballer_sd_model, test_silverballer_names; line 785 shop model done | Tick box |
| 2676 | Make bomb/suit illegal (engine DoesObjectCarryWeapon; C4_1 suit) | OWNER | no commit; text asks | Ask: which suit in C4_1; should a visible bomb make guards hostile like a gun? Then M: guard-side check in ValidateAttackForGuard |
| 2679 | CONTRACTS.xlsx: crash when pulling out bomb remote | OWNER | not reproduced 2026-11-29; 8d7d2d0 "bomb Q not reproduced" in playtest 007 | Ask: which level/situation crashed |

## Counts
- DONE: 5 (1904, 2030, 2393, 2557, 2520) + 2421 (code done, owner eyes-on) = 6
- STALE: 2 (2448, 2550)
- DUPLICATE: 1 (2369)
- OWNER: 8 (2340, 2341, 2358, 2366, 2367, 2368, 2554, 2676, 2679 = 9 listed; 2369 is duplicate)
  Correct count: OWNER 9
- OPEN: 3 (2417, 2436, 2439)
- Total 21 = 6 + 2 + 1 + 9 + 3

## Five most important still-OPEN (or owner-blocked) items
1. 2676 bomb/suit legality (OWNER decision, then M) - gameplay rule affecting C4_1 and bomb use.
2. 2679 bomb-remote crash - possible crash, unreproduced; needs a repro from owner.
3. 2417 C1_4 guard tower invisible walls (S-M) - affects shooting guards off towers.
4. 2436 C1_1 rooftop railings (M) - needs owner to name the rooftop.
5. 2439 Tribe chief crown/earrings (M-L) - visible mesh/texture defect in C4_1.
