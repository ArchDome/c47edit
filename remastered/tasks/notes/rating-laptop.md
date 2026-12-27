# rating-laptop: 47's own laptop is not a new mission for the rating (autopilot shift 20:22, 2026-12-25)

Branch rating-laptop, off main f01d1a0c. A regression of f8605b8a (12-24), so in **043, 044 and pt-1226-final**.

**What the player lost:** the owner asked for "current stats on the laptop in mission" (FIXES.md 3050, 8c0ee4b). Since f8605b8a rt_draw takes every
step back of the game clock for a new mission. The laptop's scene starts that clock again, so opening it (or the map) in a mission
- hid the rating panel there: it is left out until a new mission's UI has run 60 frames, and that UI stands under the laptop;
- started the objective count, the pending target kills, the badass records, the slow-mo base and the level's target table anew.
Kills, bodies, shots and the play time are kept in the mission's own numbers and were not lost. The end screen was not looked at.

**Now:** a lower clock counts only in frames in which the mission's UI ran, two of them (mission_key_pure.rs, the file of branch
new-mission, unchanged: the two merge). A 47 who already had his fresh start in this copy (START_CUI) is not started twice.
Not taken over from new-mission: its test against LAST_HERO, which stays 0 with the rating switched off (the level table would not be read anew).

**Harness lesson:** after `g.lockstep(False)` also set `g.lock = False`: with it True `g.press` grants 5 frames and the game then stands still. That is
why the laptop step of test_new_mission closed the laptop only sometimes. And `capture_log` switches the debug panel on, which uses the
same counter as the laptop's panel.

Game results: at the end.
