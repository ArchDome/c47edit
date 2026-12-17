# Proposal: meta progression (profiles, playthroughs, rating markers, unlocks)

Status: APPROVED by the owner 2026-12-14 with the answers in section 5. Build order: section 4, after the suspicion lane.
Builds on: SPEC_DIFFICULTY_AND_PROGRESSION.md (sections 8 onward: saves, free play, campaign history, Permanent
Mercers, challenges, trophies), SPEC_RATING.md (Silent Assassin; Badass Assassin section 6), notes/profiles.md and
the Armory (armory.rs). Priority order from the owner: suspicion first (in progress), then this.

## 1. What the player gets

1. **A profile** (the game's own profile list, already wired by profiles.rs but never switched on in a playtest).
   Everything below belongs to the profile, never to a save, so loading or replaying can't lose it.
2. **Two markers per mission in the mission list** (the laptop screen where you scroll through missions):
   - Marker 1 = **Silent Assassin**: a small Hitman-insignia icon.
   - Marker 2 = **Badass Assassin**: a small Silverballer icon.
   - Grey until earned, full colour once earned on that mission on ANY difficulty. Hovering an icon shows its
     best difficulty, e.g. "Silent Assassin - Professional" (the highest difficulty it was earned on).
3. **Two capstone unlocks** (owner 2026-12-14):
   - **Badass Assassin on every mission -> the RPG.**
   - **Silent Assassin on every mission -> a silenced minigun that 47 can sprint with.**
   - Shown on the unlock screen with progress ("SA: 9 / 13 missions"), and as a message on the rating screen the
     moment the last mission is earned.
4. **Playthroughs**: every campaign run is its own record (difficulty, permadeath on/off, start date, per-mission
   start state and end stats). This is the "campaign history" of the spec: replay any mission of an old campaign
   from its stored start state.
5. Later layers already specced, reusing the same data: Permanent Mercers, the weapon-type unlock shop for free
   play, challenges per mission, trophies.

## 2. Data: one place, per profile

All in `C47Saves\<profile>\` (the folder profiles.rs already creates). Plain ini files the plugin reads and writes,
readable by the owner, never inside Hitman.sav.

| file | holds | written when |
|---|---|---|
| `progress.ini` | per mission + difficulty: best rating, SA earned, BA earned, best time, runs | the rating screen (mission won) |
| `unlocks.ini` | capstone unlocks (RPG, silenced minigun), Armory unlocks (today's armory.ini moves here), Permanent Mercers balance | a mission win that completes a set; a purchase |
| `campaigns\<n>\campaign.ini` | one playthrough: difficulty, permadeath, started, finished, current mission | campaign start / each mission end |
| `campaigns\<n>\<mission>.ini` | that mission's start state (money, notoriety, items) and end stats | mission start / end |
| `trophies.ini`, `flags.ini` | as specced (challenges / trophies layer) | later phases |

Rules:
- **Write-once facts are never taken back**: an earned SA / BA / unlock stays even if a later run is worse or a save
  is reloaded.
- **Atomic writes** (write a temp file, then rename) so a crash never leaves a half-written file.
- The existing `times.ini` / `trophies.ini` / `armory.ini` are read once and folded into the new files
  (migration), then left in place untouched as a backup.

## 3. How each piece works (engine side)

- **Earning SA / BA**: rating.rs already decides both on the rating screen (rt_screen_begin). We add one call
  there: `progress_record(mission, difficulty, rating, sa, ba, time)`. The tests already drive missions to the
  rating screen, so this is testable headless.
- **Mission list markers**: the level list is the laptop's StateSelectLevel. We draw the two icons next to each
  row (same overlay method as the SA circle and the suspicion bar), in the game's own 640x480 menu style. Icons:
  two small bitmaps made for the mod (a Hitman-insignia-style mark and a Silverballer silhouette, drawn by us, not
  copied from another game). Grey = earned on no difficulty.
- **Unlock check**: after each `progress_record`, count missions with SA (and BA) on the 13 campaign missions
  plus Training (C0_1), which counts and has its own rating: 14 missions). Reaching 14 writes the unlock and shows "UNLOCKED: ..." on the rating screen.
- **Delivering the unlocked weapons**: through the Armory (it already adds unlocked weapons to the pre-mission shop,
  per profile). Constraint: a weapon can only be handed over in a mission whose files contain that weapon's item
  group. Today the Armory only offers a weapon where the level has it.
  - **Silenced minigun**: C47 has a Minigun (RifleMinigun) in a few missions. "Silenced" = a new item copied from it
    with a quiet shot sound and a short hearing range (noise.rs), plus a rule in the movement code that lets 47
    sprint while holding it (stock: heavy weapons slow him). It needs the in-game sound path (the same work as the
    owner's "pew" sounds and the death jingle) for its own shot sound.
  - **RPG**: C47 has NO rocket launcher (its 30 weapons: pistols, SMGs, rifles, shotguns, M60, Minigun, melee).
    An RPG needs a new weapon: a model + texture (owner-made or free-licensed; never from another Hitman game), a
    projectile with an explosion (C47 has explosions: the C4 / bomb items and exploding objects), and its sounds.
    This is the biggest single job here, so I propose it as its own lane after everything else (see phase 5).
  - Getting either weapon into missions that don't have it = "item-template transplanting" (spec note): copying a
    weapon's item group into other levels at build time. Needed for free play anyway.

## 4. Phases (one lane at a time, each ends in a playtest item)

| phase | what | done when (gate) | size |
|---|---|---|---|
| 0 | **Profiles on**: switch `profiles` on in the playtest preset; fix what a real run shows | owner creates / picks / deletes a profile in a playtest; folders appear; nothing lost | S |
| 1 | **progress.ini + recording** at the rating screen; migration of the old files | headless: win C1_1 with SA -> progress.ini shows SA; a worse rerun doesn't remove it; save reload doesn't either | S |
| 2 | **Mission list markers** (two icons, grey / colour) | screenshot test: markers match progress.ini; owner checks the look in a playtest | M |
| 3 | **Playthrough records** (campaigns folder: start states + end stats) + a simple "Campaign history" list | headless: two missions in a row -> both records; replay of mission 2 starts from its stored state | M |
| 4 | **Capstone unlocks + silenced minigun** (unlock check, message, Armory delivery, sprint rule, quiet shot via the in-game sound path) | headless: a profile with 14 SA marks gets the unlock; the minigun is offered, fires quietly, 47 sprints with it | M-L |
| 5 | **RPG** (new weapon: model, projectile, explosion, sounds, transplant into levels) | owner fires it in a playtest | L |
| 6 | Permanent Mercers, unlock shop, challenges, trophies (as specced) | per spec | L |

Status 2026-12-15: **phase 1 done** behind `profiles` (still off): progress.ini [<tag>] SA_<diff> / BA_<diff> = 1,
write-once, from rating.rs (test_profiles PASS). Best time / best rating / runs stay in times.ini (already there);
no migration needed (profiles never ran in a real game). Phase 0 (profiles on) waits for the owner: the first
pick MOVES the flat old saves into that profile, and the menu-route test (test_profiles_menu) is not written yet.
**Phase 2 prototype done** (markers.rs, test_markers PASS, screenshot tools/test-results/markers_list.png): a red
ring with a cross (SA) and a pistol silhouette (BA) in the white margin left of each name, grey until earned on any
difficulty; the pointer over one shows "Silent Assassin - Professional (highest rating)" (hover not tested
headless). Look to review with the owner.
Note for phase 4: profiles.rs MISSIONS has 12 entries; the owner's capstone counts 14 (Training + C5_1 too).

Testing: every phase gets headless tests (the rating screen and laptop are already reachable in tests), plus an
item in PLAYTEST NEXT for the owner's eyes. Nothing ships switched on until its gate passes.

## 5. Owner's answers (2026-12-14)

- **Q1** Any difficulty lights the marker; hovering the icon says e.g. "Silent Assassin - Professional" (the
  highest difficulty it was earned on).
- **Q2** Training counts and gets its own rating: all 14 missions (Training + 13) for each capstone unlock.
- **Q3** Any mix of runs on the profile (the best per mission), not one campaign.
- **Q4** RPG: find a fitting low-poly model (free-licensed, licence recorded with it), modify it as needed to match
  the game's look, and review it together with the owner before it goes in.
- **Q5** Minigun moves like a pistol (no slow-down) and can run: OK.
- **Q6** No other spec: this proposal plus SPEC_DIFFICULTY_AND_PROGRESSION.md and notes/profiles.md are it.
