# The hideout between missions, with the old newspapers in it (owner, 2026-12-27 01:20)
Owner: "Make it so 47 goes to his hideout in between missions and his past newspapers from each mission are actual objects, using the flyer model as a base, that can be picked up and read again."
NEW: the hideout is now for the CAMPAIGN too, not only the one-life mode (contract-prototype.md P5, plan B with the two courses).

## Flow
last scene -> newspaper on screen -> rating -> HIDEOUT (today's paper lies on the desk) -> laptop on the desk: pay, shop, briefing, go.
- One press on the rating screen = straight to the next briefing, no hideout ("Next mission" beside "Go home"). Nobody is forced to walk.
- No hideout between C4_1, C4_2 and C4_3 (one big mission) nor between C5_1 and C5_2 (same night, same place).
- Buying stays on the laptop, the rack shows what he owns. A save in the hideout works like any other.

## The papers
- Thing: the brothel flyer of C1_4 (BrothelInvitation): already an item that 47 picks up, holds and drops (test_drop_flyer PASS). A copy with a bigger, folded sheet and the front page as its picture.
- Today's lies on the desk. The others have a fixed place each, in mission order (a wall or a shelf): 12, plus bonus missions. An empty place = not done yet.
- Pick up = 47 holds it; use = the full page on screen, any key puts it down. He cannot lose it: left anywhere, it is back at its place next time.
- Replays: the place shows the latest; the laptop's folder keeps the best and the latest.
- Saved as the mission's numbers + the picked sentences (about 200 bytes), not as a picture: the page is drawn again from them. In the profile, not in the save.
- A vanished mission's paper is the quiet one (nobody knows). Nice detail: 47 alone knows what it means.

## Unknown
- Whether the flyer's class can be copied into C0_1's private copy with a new picture; picture set at run time (12 pages) or drawn over it by the plugin.
- How the campaign's order is changed so that a mission leads into another level and back (LevelControl / the laptop), with F11, saves and the level list still right. This is the big one.

# The hideout as the hub (owner, 2026-12-27 01:30)
Owner: "The game loads into the main menu, you hit start, select your profile and then load into the safehouse as a hub world. When you go to the laptop screen you go back to the main menu and it says pick your gamemode - campaign, free play or freelancer. And ofc when you start a profile for the first time you just load right into the first mission."

## Flow
title -> start -> profile -> HIDEOUT -> laptop -> CAMPAIGN / FREE PLAY / one-life mode (working name; it needs a name of our own)
- New profile: straight into the first mission. He comes home for the first time after it: the hideout is a reward, nearly empty, one newspaper.
- Campaign: next mission: briefing, shop, go. Free play: any mission done, any difficulty, own loadout. One-life mode: opens when the campaign is won, or earlier (open).
- CONTINUE on the title: the newest save of the last profile in one press, no hideout. A player who quit in the middle of a mission must not walk through his home first.
- The laptop is one place for everything: modes, shop, records, old papers, settings.
- One hideout, one state per profile: rack, trophies, papers, course records. The one-life mode has its own purse and carried weapons; the room shows which mode is on.
- Esc in the hideout: the pause menu as in a mission, with "Quit to title".
- Fallback: if the hideout cannot be loaded (missing file, a fault), the old menu way works on its own. Switch hideout_hub = no.
## Danger
Every start and every mission end then goes through one more level load: it must be quick and must never fail. So: built last, after the hideout is good as a room of its own.
## Order: 1 room alone -> 2 between missions (job 119) -> 3 hub at the start, modes on the laptop.

# Campaigns (owner, 2026-12-27 01:40)
Owner: "Mid mission you can say quit to menu but it'll bring you to the overarching game mode selection screen, campaign, freelancer and free play. When you click campaign you see create new and the current campaign you are on, the name you gave it, the date of its last save, progress etc."
Mock: tools/scratch/hub/mode_and_campaigns.png (names and numbers made up). 12 missions + training.

- Quit to menu in a mission -> MODE SCREEN (saves first, or asks when it cannot save). The same screen as the hideout's laptop shows, but it opens without loading the hideout.
- Campaign page: a row per campaign: name, difficulty, mission now, missions done, last save (date, time), money. Create new, rename, delete (asks, says what is lost).
- Choosing one: last save in the middle of a mission -> straight into it; between missions -> the hideout.
- New: name (a ready suggestion, so a controller needs no typing), difficulty, permadeath (newgame.rs has it already), training yes / no.

| belongs to a CAMPAIGN | belongs to the PROFILE |
|---|---|
| money, debts, weapons, rack | settings, keys |
| difficulty, permadeath, notoriety | records, best ratings, trophies |
| missions done, saves, playthroughs | course high scores |
| newspapers on the wall | missions open in Free Play, best newspapers |

- The hideout shows the campaign one is in. Free Play costs and earns nothing in a campaign.
- Today: profile > mission > playthrough > save, one c47campaign.ini. New: profile > CAMPAIGN > mission > playthrough > save. Old saves and the owner's own profile become one campaign, named "First campaign"; nothing is deleted.
- Limit: 6 a profile to start with.
