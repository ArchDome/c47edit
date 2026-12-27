# Play statistics: pie chart on the main screen, totals, attempts, hardest mission (owner, 2026-12-27 03:05)
Owner: "Imagine a pie chart in the main screen for all of your campaigns breaking down your playstyle statistics from every mission from
every campaign. We should track global statistics too like total detections, deaths and kills. Per campaign we should track how many attempts
were made for each mission and note the hardest one for the player."

## What the player sees (proposal)
- Main screen, beside the mode list: the PIE = every finished mission of every campaign, one equal share each, by how it was played.
  Slices are the ratings the player already knows, so a slice needs no explaining: Silent Assassin / Professional / Hitman / Butcher / Mass Murderer
  (Badass Assassin counts as its own). Name and percent beside each slice, never by colour alone.
- Under it the totals: kills (targets / guards / civilians), times detected, deaths, missions finished, time played.
- Campaign page: per mission the attempts, best rating and time; the hardest mission is marked: "Hardest: Lee Hong, 14 attempts".
- No finished mission yet = no pie, one line instead.

## Counting rules (one place decides, everything else reads)
- An ATTEMPT = the mission begins, is restarted, or 47 dies and tries again. Loading a save while alive is not an attempt; it is counted on its own ("loads").
- HARDEST = most attempts before the first success; a tie: more deaths, then the longer time. Only from missions played at least twice, else "none yet".
- DETECTED = a guard reached stage 5 (attacks) because of 47, once per trouble, not once per guard (SUSPICION.md). Until the stages are built: the rating's alarms.
- Kills and detections count when they HAPPEN and never go back with a load: they are the player's story, not the mission's result. The rating stays
  as it is (from the finished run). So the totals can be larger than the sum of the ratings; say so in the help text.
- Free play, one-life runs and campaigns count in the global totals; the pie has campaigns only, as the owner says. Tests, cheats and debug keys: not counted.
- Written when it happens (F9, a crash and a quit must not lose or double it), in a file of its own per campaign plus one for all; a deleted campaign
  keeps its part of the global totals.
- Old campaigns: finished missions and best ratings are known (progress.ini, times.ini), attempts and totals are not. They start at 0, with "since <date>".
