# SPEC: mission statistics, Silent Assassin and the post-mission rating screen

Owner request 2026-12-02: ratings like Hitman 2 / Contracts. Status: stages 1-2 built (see `tasks/notes/rating.md`),
stage 3 (this screen) built after this spec.

## 1. Statistics (kept during the mission, saved with every save)
Scene ints `RR_St*` (saved by saves.rs): bodies found, witnesses, times spotted, alarms, kills (civilians / guards /
targets), shots fired, outfit changes; Badass stats (section 6: hits, headshots, headshot kills, hits taken, play time). Time = play time (section 6). Details and engine hooks: `tasks/notes/rating.md`.
Targets come from the per-level table `tools/rating_targets.py` (-> c47menu.ini `[RatingTargets]`).

## 2. Silent Assassin (the exact rule)
Held while ALL are true: no non-target killed (guards and civilians alike; an optional kill is a non-target), no body
found by a guard, no guard ever recognised 47 (no witness, never spotted), no alarm raised. Shots, outfit changes and
time never matter. Shown as a green circle (bottom left, `RatingCircle=1`), red once lost. No rating / no circle in
the training mission (`[Rating] NoRating`).

## 3. Rating ladder (shown at the end of a mission)
Penalty points = civilians x 20 + guards x 4 + bodies found x 3 + witnesses x 2 + times spotted x 6 + alarms x 8.

| Rating | Rule |
|---|---|
| **Silent Assassin** | the SA rule above holds |
| **Professional** | penalty <= 20 and no civilian killed |
| **Hitman** | penalty <= 50 and at most 1 civilian |
| **Butcher** | penalty <= 100 and at most 4 civilians |
| **Mass Murderer** | everything else (kill everyone, get spotted) |

Hitman 2 names the ends of the ladder "Silent Assassin" and "Mass Murderer"; the middle names are this mod's own.
Thresholds are first numbers. **All weights and limits are in c47menu.ini `[Rating]`** (written by build_mod.py from
`tools/rating_targets.py` WEIGHTS_INI; read when the level starts, restart the mission after editing):

| key | default | meaning |
|---|---|---|
| WeightCivilian / WeightGuard | 20 / 4 | penalty per civilian / guard killed |
| WeightBody / WeightWitness / WeightSpotted / WeightAlarm | 3 / 2 / 6 / 8 | per body found / witness / time spotted / alarm |
| ProfessionalMax, HitmanMax, ButcherMax | 20 / 50 / 100 | highest penalty of each rung |
| ProfessionalCivilians, HitmanCivilians, ButcherCivilians | 0 / 1 / 4 | most civilians killed for each rung |

Order: Silent Assassin (the SA rule) -> Professional -> Hitman -> Butcher -> Mass Murderer; a rung is taken when its
penalty AND civilian limits both hold. Sedated characters (syringe, `sedative.rs`) are NOT kills: they add no penalty and
do not break Silent Assassin, but a body found still counts. The screen shows them on a "Sedated" row. A target is
detected by an engine objective flipping to accomplished within ~1 s of a death (the `[RatingTargets]` table is the
fallback); `[Rating] IgnoreKills=` levels (C5_2) count every death as a target.

Settings: Options -> More settings has "Rating stats screen" (`[Menu] RatingScreen`) and "Silent Assassin circle"
(`RatingCircle`), live, saved to c47menu.ini.

## 4. The screen
Shown when a mission ENDS SUCCESSFULLY (the same hold as "Mission failed - press Enter", `death.rs`: TerminateLevel
is held, the stats are frozen, the panel is drawn over the frozen game, Enter / Space / E / click continues to the
stock debriefing laptop). Not shown in the training mission or with `RatingScreen=0`. Drawn by the plugin in OpenGL
(dark panel + the overlay font), because the stock mission-status laptop page is fixed ZIK UI data; a later change can
feed the same numbers into it (its text has "kills" rows by character type already).

```
              MISSION COMPLETE
                 Silent Assassin            (green; amber; red for Mass Murderer)
   Time taken ............ 06:12
   Targets eliminated .... 1
   Guards killed ......... 0
   Civilians killed ...... 0
   Bodies found .......... 0
   Witnesses ............. 0
   Times spotted ......... 0
   Alarms raised ......... 0
   Shots fired ........... 3
   Outfits changed ....... 1
            Press Enter to continue
```
Money / cleaner fees (FIXES "economy") are not part of this stage.

## 5. Switches
features.ini `rating`; c47menu.ini `[Menu] Rating=1` (stats + circle + screen), `RatingCircle=1`, `RatingScreen=1`.

## 6. Badass Assassin (owner design 2026-12-09; badass.rs)
The other end from Silent Assassin: flawless gunplay. **Held while slips <= 1 and at least 1 headshot kill**, where
slips = misses + kills that were not headshots + hits taken (one slip of ANY kind in total; a second loses it). Shown
as the title when Silent Assassin does not hold (SA first, then Badass, then the ladder of section 3). Derived from the
counters on every read, so loading an older save gives it back. `[Rating] BadassSlips=1`, `BadassMinKills=1`.

What counts (decided 2026-12-09; first numbers, open for the owner's playtest):
| term | rule |
|---|---|
| shot | one frame in which 47's gun fired (the shot code runs once per projectile: a shotgun's pellets = ONE shot; an SMG burst = one shot per frame it fires, i.e. per bullet at normal frame rates) |
| hit | a shot of which at least one bullet hit a LIVING person (guard, civilian, target). At most one hit per shot (pellets on two guards = one hit) |
| miss | shots - hits: a shot at nothing, at a wall, a light, glass, or a dead / sedated body |
| headshot | a hit whose zone (the engine's own zone for that bullet) is the head |
| headshot kill | the person 47 hit with a headshot is dead within 3 s of that hit (his LAST hit from 47 was to the head) |
| non-head kill | every other kill in the stats (body shots, fibre wire, knife, thrown knife, explosion, push, any death 47 did not shoot): kills - headshot kills. Sedated people are not kills |
| hit taken | 47's health or armour went down in a frame (bullets, falls, explosions alike). Damage = health + armour lost |
| not shots | knives (stabbed or thrown), thrown items, the syringe, fibre wire: they never count as shots or misses |
| mission time | game time of frames in which the mission ran: not the laptop, the Esc menu, a load or a restart |

Shown in the Esc pause menu (second column, right of the stealth stats): Badass Assassin / Badass lost, Slips N of 1,
Shots fired, Hits, Misses, Accuracy (hits / shots), Headshots, Non-head kills, Hits taken, Time. The same rows on the
laptop list and in debug mode; the end screen gets a second column (shots, hits, misses, accuracy, headshots,
headshot kills, non-head kills, hits taken, slips).

Fairness calls for the owner (not built unless he says so): (a) civilians: a headshot on a civilian keeps Badass;
(b) a mission with no kill is never Badass (BadassMinKills=1); (c) deaths 47 did not cause (a guard shoots a
civilian) are non-head kills too, because the stats cannot tell who killed whom; (d) fall damage is a hit taken;
(e) a thrown knife to the head is not a headshot (thrown knives carry no hit zone); (f) the profile's best rating
(profiles.rs) has no Badass rung yet, it keeps the ladder rating.
