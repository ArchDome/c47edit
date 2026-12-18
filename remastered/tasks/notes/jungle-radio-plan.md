# Owner ideas 2026-12-17 (after playtest 035) - queue

Order (each builds on the one before):
1. **Detection warning + distance tuning + GIFs, social stealth in C5_1, jungle-suit foliage camouflage** (still + by a
   tree or crouched in leaves = well hidden; moving cancels it) - helper running (tasks/notes/detection-warning.md when done).
2. **Top-down level map tool** (next free helper): the whole level from above with every guard's patrol route, live
   positions and view cones / sightlines. For us (tuning, testing) and for planning 47's stealth route. Also gives the
   zone grid the radio needs. Headless: render from level geometry + scripts' waypoints + live NPC positions.
3. **Jungle radio** (after 2): the C4 map split into named zones. A patrol that spots / loses 47 radios it ("Intruder
   last seen moving east in zone 4"), others answer ("Moving to intercept") and some patrols converge to secure that
   zone and search it; others keep patrolling (not everyone commits). Heard by the player (radio static + voice lines +
   subtitles). Builds on hunt_ai (rr_hunt_ai.py, hunt.rs). Voices: the owner chose to REUSE THE GAME'S BARKS (2026-12-17)
   (C4 soldier / guard sound banks), with subtitles carrying the zone details.
4. Hunt AI follow-ups: flank points on the walkable grid (needs c47pf.py cell placement), fire while dashing, test C4_2/C4_3.
