# Spec: suspicion meter, difficulty, saves, challenges and progression

Status: design draft 2026-11-30 (owner's playtest-004 wishlist). Not started. Inspired by the Absolution / World of
Assassination meter and Blood Money's AI, as a design reference only (feel and rules, no code or data from them).
Code reference: Blood Money's Glacier 1 decompile (`J:\Tools\ghidra_projects\decomp\HitmanBloodMoney.exe.c`, local).

## 1. What the player gets
- A **pointed semicircle** above the centre of the screen that fills **white -> yellow** while someone is noticing
  47. Its point turns to aim at the **nearest person who is noticing him** (on screen or off), like a compass
  needle.
- **Full = spotted.** The meter flashes and goes solid yellow for about 1 s, then the person reacts (sections 3 and 4).
- A **whistle** (a rising tone) plays while the meter fills: its pitch follows the fill, its volume follows how
  fast it rises. It stops when the meter falls.
- **Easy:** meter visible, whistle on. **Professional** (replaces Hard): meter hidden, whistle on (sound is the
  only warning). The whistle stays a separate option, default on everywhere.

## 2. One meter per watcher, the HUD shows the worst
- Each NPC that can see 47 keeps its own suspicion value `s` in 0..1. The HUD shows the highest `s`, and the
  needle points at that NPC.
- `s` rises while that NPC sees 47 doing something suspicious; it decays when he stops.

Rise per second = `base x distance x view x stance x action x zone x disguise x difficulty`

| factor | value (tuning start) | notes |
|---|---|---|
| base | 0.5 /s | fills in about 2 s at close range in a hostile zone |
| distance | 1.0 at <= 5 m, linear to 0 at 30 m | beyond 30 m nobody notices |
| view | 1.0 inside a 60-degree cone, 0.3 out to 120 degrees, 0 behind | needs a line of sight (the engine's own visibility test) |
| stance | standing 1.0, sneak 0.7, crouch 0.5 | crouch/sneak are from c47menu crouch.rs |
| action | walking 1.0, running 1.5, gun out 2.5, climbing/dragging a body 3.0, standing still 0.6 | |
| zone | public 0 (actions only), trespass 1.0, hostile 2.0 | see 3 |
| disguise | 47's suit 1.0, matching disguise 0.25 (peers of the same outfit 1.0, as in WoA's "enforcers") | the C47 enforcer work already marks who sees through outfits |
| difficulty | Easy 0.6, Normal 1.0, Professional 1.4 | |

Decay: -0.15 /s after 1.5 s without a rise. After a full meter, `s` decays only once the NPC's alert ends.

## 3. Zones
- **Public:** only actions raise `s` (gun out, body dragging, running into people, climbing).
- **Trespass** (what we already built): a full meter -> the current forgiving behaviour: warning line ("leave
  immediately"), the guard walks up slowly, then escorts or escalates.
- **Hostile** (new): a full meter -> shoot on sight, alert to nearby guards. Marked per level (start: compounds,
  boss rooms, armed areas). The level data needs a way to mark areas: reuse the trespass area mechanism with a
  "hostile" flag.

## 4. Reactions when the meter fills
| situation | Easy | Professional |
|---|---|---|
| trespass zone | warn, walk over slowly, escort out | warn once, then escalate fast |
| hostile zone | warn and draw weapon, 2 s to leave | open fire |
| 47 seen with a body / gun drawn | investigate, then combat | combat |
| 47 seen next to a found body (playtest 004: the guard walked away) | blame 47: investigate him | combat |

The alert around a found body cools down over time. After it cools, a guard bags the body and carries it off
(Blood Money; separate spec).

## 5. Engine work (what has to be found first)
1. **Who sees 47, and how much.** Find the C47 AI's sight check and alert states in the Ghidra export
   (HitmanDlc.dlc: actor perception, "alert" / "suspicious" message handling). Blood Money's version of the same
   code is the map: its perception function names and structures should line up closely.
2. **Per-NPC value.** Store `s` in a plugin table keyed by actor (c47turn or a new c47ai module), updated once
   per frame from the sight check. Don't change the engine's own alert state until `s` is full, then send the
   engine's existing alert message, so the stock reactions run.
3. **HUD.** c47hud draws the semicircle (it already draws icons in screen space at any resolution). The needle
   angle = the bearing to the NPC relative to the camera heading.
4. **Sound.** A short sine/whistle sample pitch-shifted by `s` through the game's sound system (check the
   channel limit first: the audio cut-out item in FIXES.md).
5. **Options.** Meter on/off, whistle on/off, difficulty, in the new in-game options page (session ui).

## 6. Tests (headless)
- A guard at 5 m in a hostile zone, 47 walks into view: the meter starts filling within 0.2 s, is full in about
  2 s, and the guard opens fire (Professional) or draws and warns (Easy).
- Crouched at 20 m: the meter fills much more slowly and never fills before 47 leaves the cone.
- Matching disguise among non-enforcers: the meter stays low while walking; it fills when 47 runs with a gun drawn.
- Needle: an NPC behind 47 on the left -> needle angle between 90 and 180 degrees left.
- HUD hidden on Professional; whistle pitch rises with `s`.
- Stock run (`--stock`): no meter, unchanged AI.

## 7. Decisions (owner, 2026-11-30)
- **Reason icon: yes.** A small icon inside the semicircle shows why the top watcher is filling: trespass (zone),
  weapon (gun out), body (dragging / near a body), action (running, climbing), disguise (seen through). The icon
  follows the top watcher's biggest factor at that moment.
- **Yellow only.** No red or combat state on the meter; once full it stays solid yellow while that NPC is alerted.
- **Three difficulties: Easy, Normal, Professional** (Professional replaces Hard). Normal uses the middle values in
  the tables above (meter visible, like Easy; to confirm when tuning).

## 8. Saves and respawns per difficulty (owner, 2026-11-30)
Terms:
- **Respawn** = the base game's "press Space to continue" after death: 47 comes back at the last checkpoint. Our
  checkpoint system (checkpoints with items) feeds it. Respawns do not count as saves.
- **Save** = a NEW discrete save system: a save file holding the full game state plus a thumbnail screenshot,
  listed in a save/load screen; any save can be loaded at any time (not only the latest). Separate from respawns.

| difficulty | saves per mission | respawns (checkpoints) per mission |
|---|---|---|
| Easy | unlimited (plus regular autosaves) | 10 |
| Normal | 5 | 3 |
| Professional | none | none (death = mission over) |

### Difficulty screen, permadeath, challenges (owner, 2026-11-30)
- **Difficulty selection (main menu)** shows each difficulty's rules on screen: saves, respawns, meter
  visible/hidden, how guards react (trespass vs hostile), as a short panel next to the choice.
- **Permadeath run:** a separate toggle on that screen. Assumed: one life for the WHOLE campaign (death ends the run
  and its campaign save); combinable with any difficulty (confirmed by the owner 2026-11-30).
- **Challenges / achievements:** a screen in the main menu lists every challenge with its status (locked / done,
  date, best result). Finishing the hard runs awards a **trophy**: e.g. campaign on Professional, campaign with
  permadeath, Professional + permadeath, and per-mission ones from the stats/ratings design (Silent Assassin, no
  respawns...). Trophies are shown on that screen. Stored in a small file next to the save (not inside it, so it
  survives new campaigns).

### Free play and campaign history (owner, 2026-11-30)
- **Free play** unlocks once a campaign is complete: replay any mission. Each entry starts 47 with a small fixed
  amount of money.
- "Mercers" is the name of ALL money: the game's own mission money (the laptop's "Credit" is renamed to Mercers)
  AND the permanent free-play currency (owner, 2026-11-30). The UI must keep the two balances apart (e.g. "Mercers"
  in the mission vs "Permanent Mercers" on the unlock screen).
- **Permanent Mercers:** every challenge/trophy completed awards some. Spend them in free
  play to permanently unlock new weapon types for free play (an unlock screen with prices). Kept in the
  trophies/challenges file, never lost.
- **Every playthrough is kept:** each free-play run's result is saved permanently (stats, rating, date).
- **Campaign history (main menu):** go back to any old campaign and replay a mission from it. For every mission
  of every campaign we store the STARTING state (money, notoriety, items carried in) and the ENDING stats (time,
  kills, rating, respawns, money). Replaying a mission of an old campaign starts it from that stored state.
- Storage: one folder per campaign (start states + end stats per mission) next to the saves; the permanent file
  (trophies, mercers, unlocks, free-play history) is separate.

### Challenges per mission (owner, 2026-11-30; like Hitman 2016's challenge lists)
Per mission, tracked permanently and shown on the challenges screen:
- highest difficulty completed;
- Silent Assassin; Suit Only Silent Assassin (never changed clothes);
- every way to kill each target: one challenge per method, e.g. Lee Hong (C1_5) shot through the roof, sniped
  from the balcony, poisoned (see below), fibre wire, ... The list per target comes from what the level data
  allows (the levels session can enumerate it);
- each challenge awards mercers; the hard ones are trophies.

**New kill path: poison Lee Hong.** If 47 kills Tzun, then gets the dinner ready, Lee Hong eats the poison
without the scene stopping. Needs: the dinner/poison scripts of C1_4/C1_5 (test_dinner.py / test_dinner_paths
cover the existing ones).

**Ratings: "Badass Assassin"** rewards loud play. Instead of Mass Murderer, a loud mission rates Badass
Assassin when: no civilians killed, less than 25% damage taken, at most 10% of shots missed. (Joins the rating
ladder Silent Assassin ... Mass Murderer from the stats/economy design in FIXES.md.)

### Cheats (owner, 2026-11-30)
- Type a phrase on the keyboard at any time in game (no console needed), or enter it in the pause menu.
- The phrases are hidden in the levels as scrawled text (graffiti decals/textures) for players to find.
- Phrases are quotes or sayings from the game. Example: "prodigal son" = give all.
- First set: give all, god mode, invisibility (the console already has `giveall`, `god 1`, `invisible 1`: the
  cheat code just calls those).
- Cheats used = no trophies/challenges for that run (to confirm with the owner).

### Bonus mission idea (owner, 2026-11-30)
- "What if Kim Bo Kastekniv was a target?!" A bonus mission with him as the target. To research: where he
  appears in the game's data, and which level could host it.

Engine work: find the stock save/load and the Space-to-continue path (HitmanDlc, the Ghidra export; the levels
session's checkpoint fixes are the starting point), then build the save files: what state the stock save writes,
whether it can be written to named slots, the thumbnail (c47 GL back-buffer capture, as the harness does), and a
load menu. Tests: each difficulty allows exactly that many saves/respawns (the next is refused with a message);
load any of 3 slots restores that state (47's position, items, NPCs alive); the thumbnail matches the scene.
