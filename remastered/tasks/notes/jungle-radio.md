# Jungle radio (feature `jungle_radio`, C4_1 / C4_2 / C4_3; 2026-12-18)

Owner (2026-12-17): "guards in the jungle communicated with eachother over the radio and you could hear that ... hey
intruder last spotted moving east in zone 4 ... another patrol would say ok moving to intercept ... multiple patrols
trying to secure a zone ... not all patrols should commit." Voices: the game's own barks; subtitles carry the details.

## What happens in game (C4_1)
1. A soldier of a radio unit **spots 47** (his AttackTarget starts) or **loses him** (a hunt call, rr_hunt_ai). After
   `DelayMs` (1.2 s) his radio plays: a walkie-talkie version of a Colombian bark, and a RADIO line (bottom left,
   green, above the subtitles):
   - `Patrol 1: Contact! Intruder in zone 10, North trail, moving north.`
   - `Patrol 1: Lost visual on the intruder - zone 10, North trail, last seen moving east.`
   - `... Intruder now in zone 8, Patrol crossing ...` (47 seen again in another zone).
   Heading = 47's motion over the last ~2 s, 8-way, +X east / +Z north (levelmap). No heading when he stood still.
   Outside every zone: "grid F6" (the zone file's grid).
2. `ReplyMs` (2.6 s) later the nearest `Commit` (2) **mobile units** (Patrol 1-3) other than the speaker's own answer,
   2.2 s apart: `Patrol 2: Copy, moving to intercept in zone 10.` (bark: "Heh!"). Their men get a radio order: the
   first man goes to the spot, the others to points up to `SpreadCm` (25 m) from it towards the zone's nearest edge
   midpoints (exits), then each sweeps there (rr_hunt_ai's search: `SearchS` 60 s, radius `RadiusCm` 15 m growing,
   no "he got far away" cut-off; the run may take `GoS` 90 s).
3. The `Reserve` (1) patrol farthest away never commits; on the first report it says
   `Patrol 3: Copy. Holding our route.` (bark: "Hey!") and keeps walking.
4. A re-report (new zone, or a contact after `GapS` 20 s) redirects the committed patrols silently.
5. When a hunter gives up (stock StandDown) and nothing was reported for 8 s: `Patrol 1: Lost him. Back to patrol -
   stay sharp.` ("Caramba!"). The incident closes; the next sighting starts a new one (new answers).

Who may be sent: a soldier who is not fighting, can't see 47 and is not already hunting (or is on a radio sweep: a
re-report redirects him). 47 becomes his target in the outfit he wears **now** - the radio only fires from a fight or
a hunt that started on that outfit; changing clothes ends the sweep (rr_hunt_ai's outfit check).

## Barks used (the soldiers' own sound bank, made into radio versions at build time)
| sound | source (C4_1 bank) | line |
|---|---|---|
| RR_RadioReport (random) | ColumbianSAttack4 / 5 / 3 / 8 = Into Alarm 5G / 7G / 3G / 1G | "We have a situation here!", "Back up! I need back up!", "This guy is loaded!", "He's packing!" |
| RR_RadioCopy | ColumbianSHey2 (Into Alarm HEH3) | "Heh!" |
| RR_RadioHold | ColumbianSHey1 (HEH2) | "Hey!" |
| RR_RadioLost | ColumbianSCaramba | "Caramba!" |

Radio effect (rr_jungle_radio.radio_wave, pure Python, deterministic): 420-2900 Hz band (2x2nd-order HP + LP), tanh
clip, faint hiss, a made squelch before (key-up click + 0.16 s noise burst) and a 0.22 s noise tail after. No
existing radio squelch in the game data fits: C5_1's `InterCom1-3` (Swat_Com*.wav, C1_2 calls one `RadioTalk`) are
1.1-1.2 s of continuous chatter, `TV_Noise` is 11 kHz static loop - so the squelch is made at build time.
Range: `jungle_radio_range` (features.ini, default 500 m; the stock barks are 62-95 m): positional at the speaker, so
you hear where he is, quieter far away. The sounds go into the "ColumbianSoldier" sound set (the soldiers' sound list,
[tlo+0x8c1]); c47menu plays them with the scripts' PlaySound native (TLO vfunc 0x8e4(name), knives.rs).

## Keys
features.ini: `jungle_radio = yes` (needs `hunt_ai`), `jungle_radio_range = 500`.
c47menu.ini `[Radio]`: `Enabled`, `DelayMs=1200`, `ReplyMs=2600`, `GapS=20`, `Commit=2`, `Reserve=1`, `SearchS=60`,
`GoS=90`, `RadiusCm=1500`, `SpreadCm=2500`, `Voice=1` (0 = text only), `Text=1` (0 = no RADIO lines), `TextS=6`,
(`Level=C4_1` only for headless tests: their private level copy has no scene name).
`[Radio_C4_1]` (written by build_mod from tools/levelmap_zones/C4_1.json + the level): `Grid=x0,z0,cellcm,cols,rows`,
`Zones=12`, `Zn=id|name|x,z;x,z;...`, `Units=25`, `Un=name|mobile|charname@x,z;...` (Patrol 1-3 mobile, Post 1-20 =
the paired guards' groups Soldiers_NN, Bridge, Escort).

## Code
- `tools/rr_jungle_radio.py`: Guard.sdl patch (on top of rr_hunt_ai: member iRRRadio, case 33, sweep settings,
  RR_RadioSpot in AttackTarget, RR_RadioGiveUp at give-up), `apply_sounds`, `ini_text` / `units`.
- `plugins/c47menu/src/radio.rs` (rd_frame / rd_draw from overlay.rs, rd_lost from hunt.rs hu_frame, rd_init lib.rs).
- **Script refs differ per run** (object table index | generation << 18; level object 918 is ref 263711 in game), so
  units are matched by the engine's character name ([tlo+0x44]+0x34) and, for same-named ones (the posts'
  "ColumbianSoldier_01" x20), the start position nearest to the ini's (30 m). Test: 66 of 66 resolved.
- Level: `playtest::level_from_scene()` (as rating.rs).

## Test (`tools/tests/test_jungle_radio.py`, 2026-12-18) - PASS
Headless C4_1 (built level, god 1). 47 provokes Patrol 1 (zone 10, north), jumps 45 m down the trail, then waits in
the U'wa village:
```
20.2 RADIO Patrol 1: Contact! Intruder in zone 10, North trail, moving north.
22.7 RADIO Patrol 2: Copy, moving to intercept in zone 10.
24.9 RADIO Patrol 3: Copy. Holding our route.
25.9 RADIO Patrol 1: Lost visual on the intruder - zone 10, North trail.
56.4 RADIO Patrol 1: Lost him. Back to patrol - stay sharp.
```
- reports 2, commit replies 1, radio orders 8 (4 men x contact + lost), holds 1, lost lines 1; zone id 10 = levelmap
  zone_at(S). Units resolved 66/66.
- Patrol 2 (173-193 m from S at the call) came 172 / 155 / 184 / 82 m closer (3 of 4 within 25 m) inside 75 s;
  Patrol 3 never committed and kept walking.
- Voices: 5 of 5 played with `--sound`; muted runs (default) get 0 from PlaySound (no sound device), text only.
- Map / GIF (`--gif`): tools/test-results/jungle_radio/C4_1_radio.png / .gif (git-ignored).
- Also: compile_check C4_1 OK (16 scripts); test_hunt_ai PASS; test_signatures PASS (+ radio 0x8e4 line);
  lint_plugins clean.

## What the owner should try
- C4_1: get seen by a patrol in the north (Patrol 1) or near the crossing, then break line of sight. Listen for the
  crackly bark from the soldier's direction, read the RADIO line, then watch a second patrol come to that zone and fan
  out while the third keeps walking. Hide well away: after ~30-60 s you should hear "Caramba!" / "Lost him".
- Tune: c47menu.ini `[Radio]` (`Commit`, `Reserve`, `SearchS`, `DelayMs`); louder/farther: `jungle_radio_range`
  (rebuild). Off: `jungle_radio = no`.

## C4_2 and C4_3 (added 2026-12-18)
Same Guard.sdl patch and sounds (both levels' soldiers extend Guard.sdl and have the Colombian sound bank); the plugin picks
`[Radio_<level>]` from the scene name. Per level: a zone file (tools/levelmap_zones/C4_2.json / C4_3.json, 11 zones each,
drawn on the tools/levelmap.py top-down maps) and a unit list in rr_jungle_radio.units_c42 / units_c43.
- **C4_2 (temple)**: only 9 hostile guards. Mobile: Patrol A, Patrol B (+ follower), Talking guards (pair), Square guard 2 / 3;
  posts: Square guard 1 (180 degrees), Pig guard. Zones: Landing, North bank, North ruins, Central ruins, Jaguar temple,
  South ruins, Ledge, Pig pens, River bend, West jungle, Old bridge. The patrols (A, B, talking pair) stand still until 47
  has been in and left `Box_HMLeavesBridge` (CheckInsideLeave, the landing at x 519 m z 145 m) - the test does that first.
- **C4_3 (compound)**: 12 patrol teams (officer + 2 soldiers) = mobile units "Outer patrol 1-6" (PatrolPath_Outer) and
  "Perimeter patrol 1-6"; posts: Mansion (2), Mansion yard, Lab (2), South gate, West gate, Plane, and each tower guard
  "Tower N" (17). The teams are parked at one point in the level file; their start = path point number StartPathPos of their
  WayPoints list (PatrolGuard.sdl constructor), which is what the ini carries. Men whose engine name is not unique and who
  have no trusted start position are left out (83 of 89 listed men resolve in game). Zones: Mansion, Lab, Plane field,
  South gate, West gate, Airstrip, South fence, Compound yard, Start ridge, River bridge, West jungle.
- plugin: `MAXU` 32 -> 48 units, man names 24 -> 40 chars ("ColumbianSoldier_02#druglordoffice").
- Test: `python tools/tests/test_jungle_radio.py C4_2 C4_3` (C4_1 by default). C4_2 / C4_3 are built from the clean install by
  this checkout's build_mod.patch_level into tools/test-results/jungle_radio/build/ (needs the mind-palace tools dir that
  c47_pics imports). After the loss 47 stays where he is, invisible, instead of going to a far spot; S is a pathfinder cell
  35-55 m from the speaker, farthest from the other patrols (next cell if nobody loses him within 12 s).

## Limits / next
- C4_2's square guards override AttackTarget / states: they answer on the radio but did not move in the test (the talking pair
  did); their own contact is not reported (the RR_RadioSpot line is in Guard.sdl's AttackTarget only).
- Posts (paired guards) report but never move (mobile=0); only patrols are sent. The hunt AI's own call still pulls
  nearby posts in.
- The bark's own subtitle is not shown (sound bank sound, not a speech line); the RADIO line is the text.
- A patrol already hunting by the hunt call ignores the radio order (busy), so with two patrols close together the
  reserve rule can leave nobody to send.
- "Lost him" comes from the first hunter who gives up; committed patrols keep sweeping until their own search ends.
