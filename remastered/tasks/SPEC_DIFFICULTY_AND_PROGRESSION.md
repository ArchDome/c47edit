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

## 8. Saves and respawns per difficulty (owner, 2026-11-30; one save system 2026-12-01)
Terms:
- **Save** = the discrete save system: a save file holding the full game state plus a thumbnail screenshot,
  listed in the save/load screen (F6); any save can be loaded at any time (not only the latest).
- **Quicksave** = F5 / F9: one slot of the SAME system and file format ("Quicksave" in the list). F5 writes it and
  counts against Normal's 5 saves; F9 loads it through the full restore. Professional has no saves, so F5 does
  nothing there. (The older checkpoint-by-replay is retired.)
- **Respawn** = after death, "Enter: respawn" loads the latest save - manual, quick or autosave, whichever is newest;
  the mission start if there is none. A respawn does not use up a save. Respawns are counted per mission.

Difficulty can be changed at any time during a campaign, but relevant trophies tied to campaign progress will be lost. ie swtiching from normal to easy will only award an easy trophy at the end.

| difficulty | saves per mission (quicksaves included) | respawns (load the latest save) per mission |
|---|---|---|
| Easy | unlimited (plus regular autosaves) | unlimited |
| Normal | 5 | 5 |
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

#### Difficulty selection screen text (640×480 menu copy)
Designed for a side info panel ~34–36 characters wide (6–7 short lines per choice) so nothing clips or wraps badly
in the 640×480 main menu layout.

**EASY**
```text
EASY
Forgiving stealth and full backup.

Saves:     Unlimited + autosaves
Respawns:  10 per mission
Suspicion: Meter + whistle
Guards:    Slow trespass escorts;
           warn before shooting
```

**NORMAL**
```text
NORMAL
Balanced classic Hitman tension.

Saves:     5 per mission
Respawns:  3 per mission
Suspicion: Meter + whistle
Guards:    Firm warnings; fast
           escalation if ignored
```

**PROFESSIONAL**
```text
PROFESSIONAL
No safety net. Pure stealth.

Saves:     None
Respawns:  None (death ends mission)
Suspicion: Meter hidden (whistle on)
Guards:    Fast escalation; hostile
           zones shoot on sight
```

**PERMADEATH TOGGLE** *(shown under the difficulty buttons; combinable with any difficulty)*
- Checkbox label: `Permadeath (1 life)`
- Short rule line when highlighted / ticked:
  ```text
  PERMADEATH: ON
  One life for the whole campaign.
  Death ends the run and its save.
  Overrides mission respawns (0).
  Awards a campaign trophy on clear.
  ```
- Confirmation line when starting with Permadeath ON:
  `Start Permadeath campaign? One death erases this run's save.`

*(Note: when Permadeath is ticked alongside Easy or Normal, the right-hand panel's `Respawns:` line should display
`0 (Permadeath)` so the rules stay honest on screen.)*

### Free play and campaign history (owner, 2026-11-30; CHANGED 2026-12-29: see notes/free-play.md)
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

#### Free-play weapon-type unlock list (Permanent Mercers)
Each Free Play run gives 47 a small fixed starting budget of **Mission Mercers** (e.g. `2,500 M`, tunable) for ammo
and mission gear, plus access to every weapon type permanently unlocked with **Permanent Mercers** below.
- **Starter kit (free once Free Play unlocks):** Fibre Wire, Pentagon Knife, Beretta 92, Silverballer (loud),
  Binoculars, Compass.
- **Note for implementation (Claude):** cross-level availability of a weapon (e.g. bringing the Blowgun or WA2000 into
  a mission that didn't originally carry its template) depends on item-template transplanting; until global templates
  exist, unlocked weapons appear in every mission that supports them (marked clearly on the loadout screen).
- **Economy balance:** total cost of all unlockables is **79,000 Permanent Mercers**. One Normal campaign clear yields
  ~14,000–16,000 M (enough for 3–5 mid-tier unlocks immediately); Silent Assassin, SASO, kill methods, Professional,
  and Permadeath trophies fund the full armory.

| Class | Weapon / Pack | Permanent Mercers | Notes |
|---|---|---:|---|
| Melee & Tools | Knife Pack (Oyabun, Kitchen, Meat Cleaver) | 1,000 | Alternate close-combat blades |
| Melee & Tools | Blowgun | 2,000 | Restored Colombia exotic weapon |
| Melee & Tools | Chinese Sword | 2,500 | Signature Hong Kong blade |
| Melee & Tools | Specialist Kit (Stun Gun + Poison Injection) | 3,000 | Quiet takedowns & lethal syringe |
| Pistols | Beretta 92 SD | 1,500 | Classic silenced 9 mm sidearm |
| Pistols | Derringer | 1,500 | Compact 4-shot pocket pistol |
| Pistols | Luger P08 | 2,000 | Collector's sidearm (`C3_1`) |
| Pistols | Silverballer SD | 2,500 | 47's signature silenced .45 |
| Pistols | Desert Eagle | 3,000 | High-impact heavy sidearm |
| Shotguns | Sawn-Off Shotgun | 2,000 | Concealable double-barrel |
| Shotguns | Persuader | 2,500 | Wood-stock shotgun |
| Shotguns | Franchi PA3 Pumpgun | 3,500 | 8-round tactical pump shotgun |
| SMGs | Uzi | 2,500 | Compact 32-round SMG |
| SMGs | HK MP5 | 4,000 | Accurate tactical SMG |
| SMGs | HK MP5 SD | 5,500 | Integrated silenced SMG |
| Assault & Heavy | AK-47 | 3,500 | Classic 30-round rifle |
| Assault & Heavy | M16A2 | 4,000 | High-velocity 30-round rifle |
| Assault & Heavy | AK-103 | 4,500 | Accurate upgraded rifle |
| Assault & Heavy | M60 | 6,500 | 50-round heavy machine gun |
| Sniper Rifles | R93 Tactical (with suitcase) | 4,500 | One-shot bolt-action sniper |
| Sniper Rifles | Walther WA2000 | 12,000 | Prestige semi-auto sniper |
| Assault & Heavy | Minigun | 15,000 | Ultimate loud-play unlock |

#### Screen mock-ups (provisional drafts for 640×480 menu space)
> *Note (2026-12-01): These ASCII mock-ups are provisional layout drafts showing what information and actions each
> screen needs (all driven by `Action` inputs: Up/Down/Left/Right, Accept, Back, PageNext/PagePrev). Final layouts
> may be adjusted once the Glacier 1 decompilations show the cleanest in-engine UI widgets to build on.*

##### 1. Challenges Screen
```text
+----------------------------------------------------------------------+
| CHALLENGES                  [LB/RB: Mission]   PERMANENT: 14,750 M   |
+----------------------------------------------------------------------+
| <  C1_4: THE LEE HONG ASSASSINATION   (5 / 11 done)  Best: PRO  >    |
+------------------------------------+---------------------------------+
| [x] Complete (Easy)          250 M | SELECTED CHALLENGE              |
| [x] Complete (Normal)        500 M |                                 |
| [x] Complete (Pro)         1,000 M | Silent Assassin, Suit Only      |
| [x] Silent Assassin        1,000 M | Category: Mastery               |
| [ ] Suit Only              1,000 M | Reward:   1,500 Perm. Mercers   |
| [ ] Silent Assassin, SO    1,500 M |                                 |
| [ ] Badass Assassin          600 M | Complete C1_4 with Silent       |
| [x] Poisoned Feast *         500 M | Assassin without changing out   |
| [ ] Skylight Shot            500 M | of 47's suit.                   |
| [ ] Balcony Sniper           300 M |                                 |
| [ ] Fibre Wire               300 M | Status: LOCKED                  |
|                                    | Best:   SA (Disguised) 2026-12  |
+------------------------------------+---------------------------------+
| [Up/Down] Select   [LB/RB] Mission   [T] Trophies   [Backspace] Back |
+----------------------------------------------------------------------+
```

##### 2. Trophies Screen
```text
+----------------------------------------------------------------------+
| TROPHIES       [All | Campaign | Mastery | Signature]   7 / 24       |
+------------------------------------+---------------------------------+
| [x] [B] Codename: 47       1,500 M | THE PERFECT CLONE               |
| [x] [S] Contract Killer    2,500 M | Tier:   Platinum                |
| [ ] [G] True Professional  5,000 M | Reward: 10,000 Perm. Mercers    |
| [ ] [G] No Second Chances  5,000 M |                                 |
| [ ] [P] The Perfect Clone 10,000 M | Complete the full campaign on   |
| [x] [B] First Bloodless    1,000 M | Professional difficulty with    |
| [x] [S] Compliments Chef   1,500 M | Permadeath enabled.             |
| [ ] [G] Ghost of the ICA   5,000 M |                                 |
| [ ] [P] Black Suit, Clean  8,000 M | Status: LOCKED                  |
|   ...                              | Earned: --                      |
+------------------------------------+---------------------------------+
| [Up/Down] Select   [Left/Right] Filter   [Backspace] Back            |
+----------------------------------------------------------------------+
```

##### 3. Free Play & Armory Unlocks Screen
```text
+----------------------------------------------------------------------+
| FREE PLAY        [MISSIONS]  [ARMORY UNLOCKS]  PERMANENT: 14,750 M   |
+------------------------------------+---------------------------------+
| -- MISSIONS --                     | C1_4: LEE HONG ASSASSINATION    |
|   C1_1 Kowloon Triads              | Difficulty: < Normal >          |
|   C1_2 Wang Fou Restaurant         | Mission Stipend: 2,500 Mercers  |
|   C1_3 Cheung Chau Fish Rest.      |                                 |
| > C1_4 Lee Hong Assassination      | RECENT FREE-PLAY RUNS:          |
|   C4_1 Find the U'wa Tribe         | 2026-12-01  SA     08:42  PRO   |
|   C4_2 The Jungle God              | 2026-11-30  Badass 11:15  NORM  |
|   C4_3 Say Hello to My Little Fr.  | 2026-11-29  Pro    14:03  NORM  |
|   C3_1 Traditions of the Trade     |                                 |
|   C2_1 Gunrunner's Paradise        | [Enter] LAUNCH CONTRACT         |
|   C2_2 Plutonium Runs Loose        | [R]     FULL RUN HISTORY        |
|   C5_1 The Setup                   |                                 |
|   C5_2 Meet Your Brother           |                                 |
+------------------------------------+---------------------------------+
| [Up/Down] Mission  [Left/Right] Difficulty  [Tab/RB] Armory Unlocks  |
+----------------------------------------------------------------------+
```

```text
+----------------------------------------------------------------------+
| FREE PLAY        [MISSIONS]  [ARMORY UNLOCKS]  PERMANENT: 14,750 M   |
+------------------------------------+---------------------------------+
| Filter: < All | Pistols | SMGs | Shotguns | Rifles | Snipers | ... > |
+------------------------------------+---------------------------------+
|   Silverballer (Loud)       OWNED  | SILVERBALLER SD                 |
| > Silverballer SD         2,500 M  | Class:   Pistol (Silenced)      |
|   Beretta 92 SD           1,500 M  | Mag:     7 rounds (.45)         |
|   Desert Eagle            3,000 M  | Price:   2,500 Perm. Mercers    |
|   HK MP5 SD               5,500 M  |                                 |
|   R93 Tactical (Case)     4,500 M  | Permanently unlocks the         |
|   Walther WA2000         12,000 M  | Silverballer SD for Free Play   |
|   Minigun                15,000 M  | loadouts.                       |
|                                    |                                 |
|                                    | [Enter] UNLOCK FOR 2,500 M      |
+------------------------------------+---------------------------------+
| [Up/Down] Weapon   [Left/Right] Class   [Enter] Unlock  [Esc] Back   |
+----------------------------------------------------------------------+
```

##### 4. Campaign History Screen
```text
+----------------------------------------------------------------------+
| CAMPAIGN HISTORY                         (3 saved campaigns)         |
+------------------------------------+---------------------------------+
| > #3  2026-12-01  PRO [PERMADEATH] | CAMPAIGN #3 — MISSIONS          |
|       Status: COMPLETE (12/12)     | --------------------------------|
|       Rating: Silent Assassin      | > C1_1  SA   03:18  12,400 M    |
|                                    |   C1_2  SA   05:44  18,900 M    |
|   #2  2026-11-30  NORMAL           |   C1_3  Pro  06:12  24,100 M    |
|       Status: COMPLETE (12/12)     |   C1_4  SA   14:20  38,500 M    |
|       Rating: Professional         |   ...                           |
|                                    |                                 |
|   #1  2026-11-28  EASY             | START STATE (C1_1):             |
|       Status: COMPLETE (12/12)     | Money: 2,500 M | Notoriety: 0   |
|       Rating: Shadow               | Gear:  Suit, Wire, Silverballer |
|                                    | END STATS: 0 kills non-target,  |
|                                    |   0 respawns, 03:18             |
+------------------------------------+---------------------------------+
| [Left/Right] Switch Pane  [Enter] Replay From Start State [Esc] Back |
+----------------------------------------------------------------------+
```

### Challenges per mission (owner, 2026-11-30; like Hitman 2016's challenge lists)
Per mission, tracked permanently and shown on the challenges screen:
- highest difficulty completed (Easy, Normal, Professional);
- Silent Assassin; Suit Only; Silent Assassin, Suit Only (never changed clothes);
- Badass Assassin (loud mastery rating);
- every way to kill each target: one challenge per method, e.g. Lee Hong (`C1_4`) shot through the roof, sniped
  from the balcony, poisoned (see below), fibre wire, ... The exact list per target comes from what the level data
  allows (Claude / the levels session will enumerate it);
- each challenge awards Permanent Mercers; the hard ones are trophies.

#### Permanent Mercers reward scale (draft proposal)
Calibrated against the in-game weapon price spread in `tasks/weapon_stats.md` (knives 30–65, pistols 475–1,200,
SMGs/rifles 600–2,700, WA2000 9,525, Minigun 10,750):
- Completing a single Normal campaign (all 12 missions + a handful of kill methods + campaign trophy) yields roughly
  **14,000–16,000 Permanent Mercers**—enough to unlock several favorite weapon types right after the first clear,
  while leaving strong incentive to hunt Silent Assassin, Suit Only, kill methods, Professional, and Permadeath.
- **Difficulty stacking:** clearing a mission on a higher difficulty automatically grants the Mercers for any uncollected
  lower difficulty tiers on that mission (e.g. first clear on Normal awards 250 + 500 = 750 M; Professional awards
  250 + 500 + 1,000 = 1,750 M).
- **SASO stacking:** earning Silent Assassin, Suit Only on a mission also checks off Silent Assassin and Suit Only if
  not already earned.
- **Cheats:** using cheats disables challenge and trophy progress for that run (confirmed by owner, 2026-12-01).

| Challenge type | Permanent Mercers | Notes |
|---|---:|---|
| Complete mission — Easy | 250 | One-time per mission |
| Complete mission — Normal | 500 | Stacks with Easy if not yet earned |
| Complete mission — Professional | 1,000 | Stacks with Easy + Normal if not yet earned |
| Badass Assassin | 600 | Loud mastery: 0 civilians killed, < 25% damage taken, <= 10% shots missed |
| Silent Assassin | 1,000 | Clean stealth rating (rules aligned with stats/ratings design) |
| Suit Only | 1,000 | Complete mission without changing out of starting suit |
| Silent Assassin, Suit Only (SASO) | 1,500 | Both SA and Suit Only in the same run (counts toward SA/SASO trophies) |
| Target kill method — standard | 300 | Per enumerated method (e.g. fibre wire, pistol, sniper, melee) |
| Target kill method — signature / scripted | 500 | Per enumerated environmental, disguise-trap, poison, or bomb method |
| Training (`C0_1`) starter challenges | 100–250 | Small intro rewards so players see the system early |
| Trophies (campaign / mastery / signature) | 1,500–10,000 | See Trophy List below |

#### Mission challenge tables (campaign order, internal codes `C0_1` and `C1_1`..`C5_2`)

> Note on chapter numbering: in C47's level files, Hong Kong is `C1`, Rotterdam is `C2`, Budapest is `C3`,
> Colombia is `C4`, and Romania (Sanitarium) is `C5`. Story campaign order is `C0_1` -> `C1` -> `C4` -> `C3` ->
> `C2` -> `C5`.

##### `C0_1` — Training (Asylum Training Facility)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Graduation | Difficulty | Complete Training on any difficulty | 100 | — |
| Clean Range | Mastery | Complete every training station without failing a drill | 250 | — |
| Target / weapon methods | Methods | Kill methods: to enumerate from level data (Claude) *(N/A unless bonus targets added)* | — | — |

##### `C1_1` — Kowloon Triads in Gang War (Hong Kong)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C1_1` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C1_1` | 1,000 | — |
| Suit Only | Mastery | Complete `C1_1` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C1_1` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C1_1` | 600 | — |
| Red Dragon Negotiator — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. sniper from rooftop, close-range)* | 300–500 ea. | — |

##### `C1_2` — Ambush at the Wang Fou Restaurant (Hong Kong)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C1_2` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C1_2` | 1,000 | — |
| Suit Only | Mastery | Complete `C1_2` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C1_2` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C1_2` | 600 | — |
| Blue Lotus Emissary & Escort — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. car bomb, sniper, fibre wire)* | 300–500 ea. | — |

##### `C1_3` — The Massacre at Cheung Chau Fish Restaurant (Hong Kong)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C1_3` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C1_3` | 1,000 | — |
| Suit Only | Mastery | Complete `C1_3` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C1_3` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C1_3` | 600 | — |
| Red Dragon Negotiator & Police Chief — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. ambush before meeting, disguise swap, restaurant hit)* | 300–500 ea. | — |

##### `C1_4` — The Lee Hong Assassination (Hong Kong)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C1_4` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C1_4` | 1,000 | — |
| Suit Only | Mastery | Complete `C1_4` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C1_4` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C1_4` | 600 | — |
| Lee Hong — Poisoned Feast (new path) | Signature | Eliminate Tzun, serve dinner, and let Lee Hong eat the poisoned soup | 500 | Yes (see Trophies) |
| Lee Hong (and Tzun) — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. shot through skylight roof, sniped from balcony, fibre wire, sword duel)* | 300–500 ea. | — |

##### `C4_1` — Find the U'wa Tribe (Colombia)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C4_1` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C4_1` *(no contract target: ghost recovery & idol delivery)* | 1,000 | — |
| Suit Only | Mastery | Complete `C4_1` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C4_1` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C4_1` | 600 | — |
| Mission / objective methods | Methods | Kill methods: to enumerate from level data (Claude) *(no assassination target; check optional hostage/patrol/blowgun methods)* | 300–500 ea. | — |

##### `C4_2` — The Jungle God (Colombia)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C4_2` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C4_2` | 1,000 | — |
| Suit Only | Mastery | Complete `C4_2` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C4_2` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C4_2` | 600 | — |
| Jaguar & crossing methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. feed the jaguar vs kill the jaguar; check level scripts)* | 300–500 ea. | — |

##### `C4_3` — Say Hello to My Little Friend (Colombia)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C4_3` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C4_3` | 1,000 | — |
| Suit Only | Mastery | Complete `C4_3` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C4_3` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C4_3` | 600 | — |
| Pablo Ochoa — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. sniper outside, office stealth kill, firefight, lab demolition)* | 300–500 ea. | — |

##### `C3_1` — Traditions of the Trade (Budapest)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C3_1` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C3_1` | 1,000 | — |
| Suit Only | Mastery | Complete `C3_1` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C3_1` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C3_1` | 600 | — |
| Frantz Fuchs (& Fritz Fuchs) — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. sauna steam trap, shower assassination, silenced/wire, bomb extraction)* | 300–500 ea. | — |

##### `C2_1` — Gunrunner's Paradise (Rotterdam)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C2_1` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C2_1` | 1,000 | — |
| Suit Only | Mastery | Complete `C2_1` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C2_1` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C2_1` | 600 | — |
| Ivan Zilvanovitch / Tracker delivery — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(note: Ivan must survive to lead to Boris; enumerate optional/non-target & stealth paths)* | 300–500 ea. | — |

##### `C2_2` — Plutonium Runs Loose (Rotterdam Harbor)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C2_2` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C2_2` | 1,000 | — |
| Suit Only | Mastery | Complete `C2_2` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C2_2` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C2_2` | 600 | — |
| Boris Ivanovich Deruzka — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. sniper before car escape, onboard ambush, fibre wire, disarm nuke)* | 300–500 ea. | — |

##### `C5_1` — The Setup (Romania — Asylum)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C5_1` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C5_1` | 1,000 | — |
| Suit Only | Mastery | Complete `C5_1` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C5_1` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C5_1` | 600 | — |
| Dr. Odon Kovacs — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. poison syringe, fibre wire, SWAT/orderly disguise escape)* | 300–500 ea. | — |

##### `C5_2` — Meet Your Brother (Romania — Asylum Underground)
| Challenge | Category | Requirement | Mercers | Trophy |
|---|---|---|---:|---|
| Contract Complete (Easy / Normal / Professional) | Difficulty | Complete `C5_2` on Easy (250) / Normal (500) / Professional (1,000) | 250 / 500 / 1,000 | — |
| Silent Assassin | Mastery | Earn Silent Assassin on `C5_2` *(owner 2026-12-01: Agent 48 clones are not mandatory targets, count as witnesses if they see you and are left alive, and killing a 48 does not penalize SA)* | 1,000 | — |
| Suit Only | Mastery | Complete `C5_2` without changing out of 47's suit | 1,000 | — |
| Silent Assassin, Suit Only | Mastery | Earn Silent Assassin in 47's suit on `C5_2` | 1,500 | — |
| Badass Assassin | Mastery | Earn Badass Assassin rating on `C5_2` | 600 | — |
| Dr. Otto Wolfgang Ort-Meyer (& Agent 48s) — kill methods | Methods | Kill methods: to enumerate from level data (Claude) *(e.g. neck snap ending vs shooting Ort-Meyer, minigun/stealth clone clears)* | 300–500 ea. | — |

#### Trophy list (permanent account milestones)
Trophies are stored in the permanent progression file next to the saves (surviving new campaigns) and displayed on the
Trophies / Challenges screen. Each trophy awards a one-time Permanent Mercers bonus.

##### Campaign & Difficulty Trophies
| Trophy | Tier | Requirement | Mercers |
|---|---|---|---:|
| **Codename: 47** | Bronze | Complete the full campaign on any difficulty *(also unlocks Free Play)* | 1,500 |
| **Contract Killer** | Silver | Complete the full campaign on **Normal** | 2,500 |
| **True Professional** | Gold | Complete the full campaign on **Professional** (no saves, no respawns, meter hidden) | 5,000 |
| **No Second Chances** | Gold | Complete the full campaign with **Permadeath** enabled (any difficulty) | 5,000 |
| **The Perfect Clone** | Platinum | Complete the full campaign on **Professional + Permadeath** | 10,000 |
| **Untouchable** | Silver | Complete a full campaign without using a single respawn (Easy or Normal) | 3,000 |
| **Iron Will** | Silver | Complete a full campaign on Normal without using manual saves | 3,000 |

##### Mastery & Playstyle Trophies
| Trophy | Tier | Requirement | Mercers |
|---|---|---|---:|
| **First Bloodless Step** | Bronze | Earn your first **Silent Assassin** rating on any mission | 1,000 |
| **Tailor-Made** | Bronze | Earn your first **Silent Assassin, Suit Only (SASO)** on any mission | 1,500 |
| **Ghost of the ICA** | Gold | Earn **Silent Assassin** on all 12 contract missions | 5,000 |
| **Black Suit, Clean Hands** | Platinum | Earn **Silent Assassin, Suit Only (SASO)** on all 12 contract missions | 8,000 |
| **Loud & Surgical** | Bronze | Earn your first **Badass Assassin** rating on any mission | 1,000 |
| **Action Hero** | Gold | Earn **Badass Assassin** on all 12 contract missions | 5,000 |
| **Hong Kong Mastery** | Silver | Complete all challenges in Chapter 1 (`C1_1`–`C1_4`) | 2,500 |
| **Colombia Mastery** | Silver | Complete all challenges in Chapter 4 (`C4_1`–`C4_3`) | 2,500 |
| **Budapest Mastery** | Silver | Complete all challenges in Chapter 3 (`C3_1`) | 2,000 |
| **Rotterdam Mastery** | Silver | Complete all challenges in Chapter 2 (`C2_1`–`C2_2`) | 2,500 |
| **Sanitarium Mastery** | Silver | Complete all challenges in Chapter 5 (`C5_1`–`C5_2`) | 2,500 |
| **Completionist (Barcode 640509-040147)** | Platinum | Complete every challenge across all missions | 10,000 |

##### Signature Mission Trophies (initial set — expand once level kill methods are enumerated)
| Trophy | Tier | Mission | Requirement | Mercers |
|---|---|---|---|---:|
| **Compliments to the Chef** | Silver | `C1_4` | Eliminate Tzun and poison Lee Hong at dinner (new kill path) | 1,500 |
| **Do Not Disturb** | Bronze | `C3_1` | Eliminate Frantz Fuchs silently without alerting hotel security | 1,500 |
| **Cutting Corners** | Bronze | `C4_3` | Infiltrate Pablo's camp through the broken fence shortcut and complete the contract undetected | 1,500 |
| **Harbor Ghost** | Silver | `C2_2` | Disarm the nuclear device and eliminate Boris without triggering a harbor-wide shootout | 2,000 |
| **Asylum Escape** | Silver | `C5_1` | Escape the sanitarium on Professional without killing any SWAT officers | 2,000 |
| *Additional signature trophies* | TBD | `C1_1`–`C5_2` | *To add once Claude enumerates target kill methods from level data* | TBD |

**New kill path: poison Lee Hong.** If 47 kills Tzun, then gets the dinner ready, Lee Hong eats the poison
without the scene stopping. Needs: the dinner/poison scripts of C1_4/C1_5 (test_dinner.py / test_dinner_paths
cover the existing ones).

**Ratings: "Badass Assassin"** rewards loud play. Instead of Mass Murderer, a loud mission rates Badass
Assassin when: no civilians killed, less than 25% damage taken, at most 10% of shots missed. (Joins the rating
ladder Silent Assassin ... Mass Murderer from the stats/economy design in FIXES.md.)

### Cheats (owner, 2026-11-30)
- BUILT 2026-12-12 (core set; feature `cheats`, default off; c47menu cheats.rs; tests/test_cheats.py): typed in a
  mission with the laptop up (Esc) - typed during play the letters are game keys (B opened the laptop half way through
  "is it bulletproof", 'o' in the laptop opened Options), so the mission laptop is the cheat box and takes letter keys
  while the switch is on. Confirmation toast "Cheat on: ..." / "Cheat off: ...". Turbo = the time scale (2x), not
  ip_timemultiplier (no effect). CH_USED bits are kept for the trophies rule; nothing reads them yet. Stretch set and
  the banana cheat (FIXES 'Ideas inbox sorted 2026-12-12') build on this.
- Type a phrase on the keyboard at any time in game (no console needed; case-insensitive, spaces optional so e.g.
  `prodigal son` and `prodigalson` both match), or enter it in a dedicated pause-menu cheat box.
- When triggered, show a brief OpenGL on-screen confirmation message (e.g. `Cheat enabled: Give All`) and play a
  short UI sound.
- The phrases are hidden in the levels as scrawled text (graffiti decals/textures) for players to discover organically.
- Phrases are quotes, aliases, or references from *Hitman: Codename 47*.
- **Cheats used = no trophies or challenges for that run** (confirmed by owner, 2026-12-01; never awards Permanent Mercers).

#### Cheat list (first set + optional stretch set)
**Core set (backed directly by existing engine console commands from `tools/CONSOLE.md`):**

| Phrase | Quote / Reference | Effect | Engine command |
|---|---|---|---|
| `prodigal son` | Ort-Meyer's greeting to 47 *(owner's example)* | Give all weapons, items, and max ammo | `giveall` |
| `is it bulletproof` | Restored guard bark ("Nice suit stud... is it bulletproof?") | Toggle invincibility (god mode) | `god 1` / `god 0` |
| `tobias rieper` | 47's hotel alias in Budapest | Toggle invisibility (enemies cannot see 47; still hear him) | `invisible 1` / `invisible 0` |
| `say hello` | Pablo Ochoa / Colombia finale title | Infinite ammunition | `infammo` |
| `something to takeout` | 47's line outside Lee Hong's closed restaurant | Toggle 2× turbo game speed | `ip_timemultiplier 2` / `1` |
| `kim bo kastekniv` | Classic C47 all-levels Easter-egg profile name | Toggle developer debug mode (free cam, crosshair teleport, wireframe) | `ip_debug 1` / `ip_debug 0` |

**Optional stretch set (needs small plugin hooks beyond stock console commands):**

| Phrase | Quote / Reference | Effect | Implementation note |
|---|---|---|---|
| `use the bathroom` | 47's classic excuse ("I need to use the bathroom.") | Cool down all alerted guards / clear suspicion | Plugin / script alert reset |
| `names are for friends` | 47's line at the hotel reception | Disable disguise enforcers for the current mission | Plugin flag on suspicion/enforcers |
| `welcome back 47` | Asylum / ICA welcome | Restore 47's health (150) and armor (50) | Write hero health/armor fields |
| `five fathers` | The five DNA donors (Ort-Meyer, Lee Hong, Pablo, Fuchs, Boris) | Bonus Mission Mercers (+10,000 M in mission / Free Play only; never Permanent Mercers) | Mission money field |
| `nice haircut kojak` | Restored guard small talk | Novelty toggle (e.g. boosted ragdoll impulse / low-gravity bodies) | Optional fun hook |

#### Suggested graffiti locations per mission (by place name only)
Each phrase is hidden once in a mission that matches its theme, placed off the main sightline so observant players
who explore alleys, back rooms, and sniper perches find them naturally.

| Mission | Cheat Phrase | Suggested Graffiti Spot (place name only) | Why it fits |
|---|---|---|---|
| `C0_1` Training | `welcome back 47` | Back wall behind the firing-range target booths | Subtle first-level discovery right where players test weapons |
| `C1_1` Kowloon Triads in Gang War | `is it bulletproof` | Rooftop stairwell wall near the north sniper perch | Reward for climbing and checking the side sniper rooftops |
| `C1_2` Ambush at the Wang Fou Restaurant | `something to takeout` | Back alley wall behind the restaurant kitchen / dumpster area | Matches 47's restaurant takeout quip |
| `C1_3` Massacre at Cheung Chau Fish Restaurant | `nice haircut kojak` | Inside the men's restroom stall wall near the vent / window | Classic bathroom hiding spot players already check for the key |
| `C1_4` The Lee Hong Assassination | `use the bathroom` | Basement dungeon hallway wall near Agent Smith's cell | Tucked in the lower complex along the breakout route |
| `C4_1` Find the U'wa Tribe | `names are for friends` | Inside the crashed airplane fuselage / wing wreckage | Atmospheric spot every explorer inspects around the crash site |
| `C4_2` The Jungle God | `five fathers` | Stone wall beside the jungle shrine / ruin archway near the jaguar clearing | Feels like weathered expedition markings in the ruins |
| `C4_3` Say Hello to My Little Friend | `say hello` | Inside the drug lab concrete wall near the broken-fence side of Pablo's camp | Directly references Pablo Ochoa and rewards using the fence shortcut |
| `C3_1` Traditions of the Trade | `tobias rieper` | Maintenance corridor / sauna boiler room wall behind the thermal baths | Fits 47's Budapest alias in a quiet staff-only area |
| `C2_1` Gunrunner's Paradise | `kim bo kastekniv` | Side of a shipping container in the back harbor warehouse yard | Classic crate/container graffiti vibe in Rotterdam |
| `C2_2` Plutonium Runs Loose | `prodigal son` | Lower cargo hold bulkhead aboard Boris's freighter | Late-campaign armory cheat hidden right before the endgame |
| `C5_1` The Setup | *(repeat or hint)* | Padded isolation cell wall on the upper asylum ward | Scrawled by an earlier patient/clone hinting at `prodigal son` or `five fathers` |
| `C5_2` Meet Your Brother | *(all-cheats nod / Easter egg)* | Underground cloning lab locker room wall near the starting corridor | Final-level nod to the five fathers / clone lineage |

### Bonus mission idea (owner, 2026-11-30)
- "What if Kim Bo Kastekniv was a target?!" A bonus mission with him as the target. To research: where he
  appears in the game's data, and which level could host it.

Engine work: find the stock save/load and the Space-to-continue path (HitmanDlc, the Ghidra export; the levels
session's checkpoint fixes are the starting point), then build the save files: what state the stock save writes,
whether it can be written to named slots, the thumbnail (c47 GL back-buffer capture, as the harness does), and a
load menu. Tests: each difficulty allows exactly that many saves/respawns (the next is refused with a message);
load any of 3 slots restores that state (47's position, items, NPCs alive); the thumbnail matches the scene.
