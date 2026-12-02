# SPEC: mission statistics, Silent Assassin and the post-mission rating screen

Owner request 2026-12-02: ratings like Hitman 2 / Contracts. Status: stages 1-2 built (see `tasks/notes/rating.md`),
stage 3 (this screen) built after this spec.

## 1. Statistics (kept during the mission, saved with every save)
Scene ints `RR_St*` (saved by saves.rs): bodies found, witnesses, times spotted, alarms, kills (civilians / guards /
targets), shots fired, outfit changes; time = script time. Details and engine hooks: `tasks/notes/rating.md`.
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
