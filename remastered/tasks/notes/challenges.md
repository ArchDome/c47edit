# Challenges (owner, 2026-12-27 03:15) - list draft 1
Owner: "Let's also start fleshing out the challenges system, essentially just in game achievements. Make a challenge for completing every mission SA, BA, on
each difficulty, and mission specific challenges for completing objectives in unique ways. At the end of each mission we see what we've unlocked too and can
view all the challenges for each mission in a separate page in the pause menu too."
Builds on: SPEC_DIFFICULTY_AND_PROGRESSION.md ("Challenges per mission", screen drawing, reward scale), PROPOSAL_META_PROGRESSION.md (SA / BA per mission and
difficulty are already kept in progress.ini, tested; `profiles` is still off). The rewards there (own currency, unlock shop) come LATER; first the challenges.

## Rules
1. EARNED ONLY AT THE END OF A WON MISSION. During it the facts are collected as scene values, so F5 / F9 / respawn carry them and a load takes back what it undoes.
   Dying or quitting earns nothing. Once earned, never taken away; kept per profile, over all campaigns, free play too.
2. A higher difficulty also gives the lower ones (as the old spec says). Mom counts as Easy.
3. Cheats and debug keys: nothing is earned in that run (owner 2026-12-01).
4. A challenge asks for a way of playing, never for luck or for grinding. Every one must be possible on Professional; each gets a played proof.
5. The three states on the page: done (date, difficulty), open (says what to do), SECRET (only a hint, for things that would spoil the story or a hidden way).
6. No pop-ups during the mission (DESIGN 1). The pause page shows the ones that this run has already ruled out in grey ("not possible any more in this run").
7. Names and words are our own.

## The card (owner, 2026-12-27 05:15)
Owner: "All challenges should have a short name, a description and a thumbnail showing a relevant screenshot. While still locked the screenshot is black and white and blurred to not fully give away the challenge."
- Example: notes/challenges/cards.jpg (cards.py). Picture 16:9, name (at most 22 letters), description (at most 2 lines); unlocked also date and difficulty.
- LOCKED: grey, blurred, a little darker. Name and description are readable (they are the task). UNLOCKED: sharp and in colour; at the end of the mission the picture sharpens once, that is the reward moment (mine).
- SECRET (mine, builds on rule 5): locked shows "Secret" and a hint instead of name and description.
- Our own screenshots from the game, one per challenge, showing the MOMENT or the place, no HUD, no debug text, no cheats visible, 47 in the right clothes. Two files each: colour, and the locked one ALREADY blurred (small, so it costs nothing in play and cannot be peeked at).
- The 9 that every mission has: one picture per kind and mission would be 100+; so the mission's own level picture with the mark of the kind (SA, BA, suit, clean) and the difficulty.
- Same pictures in the pause page, the end of mission page and the hideout.
- Taking them: a scripted run per level on the hidden desktop, after the challenge itself is proven in the game (its proof run is the picture's source).

## For every mission (9 each)
Silent Assassin x Easy / Normal / Professional - Badass Assassin x Easy / Normal / Professional - Own Suit (never changed clothes) - Own Suit and Silent
Assassin - Clean Scene (no blood, casing or body left; needs clean-scene).
Missions without a target or without a rating (training, parts of the jungle): only what makes sense there; the jungle is ONE job (three levels, one set).

## Per mission (S = secret; [x] = needs a part that is not in the main version yet)
| Mission | Challenge | What to do |
|---|---|---|
| C1_1 Gang War | Loud and Clear | kill the negotiator with the R93 from a roof [sniper-swap] |
| | Needle in Kowloon | the helicopter searches and never sees you [helicopter hunt] |
| | The Long Way Down | leave the roof by the fire escape [fire-escape] |
| | From the Street | kill him with a pistol from outside the park, then reach the exit unseen |
| C1_2 Ambush | One Key, One Bang | everybody dies in the car, no other shot fired |
| | Company Driver | plant the bomb dressed as the chauffeur |
| | Finger off the Button | nobody ever sees the detonator, on Professional [detonator] |
| | Front Row Seat (S) | set it off from close enough to feel it, and live |
| C1_3 Massacre | Through the Window | in and out through the window, own suit |
| | Not My Amulet | leave the amulet without anybody finding the chief before you are gone |
| | Quiet Dinner | the chief dies by the wire |
| C1_4 Lee Hong | Bad Soup | he dies of poisoned soup |
| | Skylight | shoot him through the roof |
| | Behind the Door | wire him in his office and hide the body |
| | Free Bird | get the girl out unharmed and finish the mission |
| | Under the House | come in over the rocks below the mansion [garden route] |
| | Changing of the Guard | reach the agent between two guard changes, in your own suit [basement] |
| | Sea View (S) | leave by boat after coming by car |
| C3_1 Hotel | Room Service | kill Frantz in his own room with nobody hearing it |
| | Steam | the brother dies in the sauna |
| | Nothing to Declare at the Door | bring no weapon through the metal detector, use only what the hotel has |
| | Say It with Flowers | kill Frantz Fuchs with the shotgun from the flower box (owner 2026-12-29; reward: the flower box, ica-box.md) |
| C2_1 Gunrunner | Good Reception | transmitter on the car, nobody knows you were there |
| | Crane Operator | do it from up on the crane [crane climbing] |
| | Let Sleeping Dogs Lie | no dog barks, no dog dies |
| C2_2 Plutonium | Last Ride | Boris dies in the limo |
| | He Never Reached the Button | Boris dies before he can arm the bomb |
| | Silo Walker | cross the yard over the silos [silos] |
| | Dry Feet (S) | from buoy to buoy to the ship without touching the water [C2_2 suit route] |
| Jungle, one job | Bring Your Own Breakfast | feed the god a pig, not a bullet |
| | Stowaway | ride into the camp in the truck [C4_3 suit route] |
| | Say Goodbye Quietly | Pablo dies without a shot |
| | Lost in the Green | not one soldier alarmed in all three levels |
| C5_1 The Setup | Doctor's Orders | Kovacs dies by the syringe |
| | Discharged | reach the lift without killing a policeman |
| | Just Another Patient | pass the SWAT team in a patient's clothes |
| C5_2 Brothers | Family Matters | finish without the minigun |
| | Mirror, Mirror | every clone falls to a pistol |

## Whole game
Every mission Silent Assassin / every mission Badass Assassin (the two capstones, their rewards stay as in the proposal) - all Own Suit - a whole campaign on
Professional - a one-life campaign - Nothing to Declare (the frugal trophy: rename one of the two) - the Italy ending (S) - every target of one mission's list.

## Where it shows
- END OF THE MISSION, on the laptop after the rating and the pay: a page "New challenges" with only the ones just earned, one after the other with the small
  hitman insignia, then "C1_4: 9 of 16". Nothing new = no page. Order: newspaper, rating, pay, challenges.
- PAUSE MENU: a row "Challenges" -> the mission's list, left / right for the other missions; mouse, keys and pad; readable from the couch (HUD size).
- Main screen: total beside the statistics pie (notes/play-statistics.md).

## Order of building
1 store + rules (pure, unit tests), SA / BA / suit / clean from what rating.rs knows - 2 pause page - 3 end page - 4 mission ones, C1_2 and C1_4 first - 5 the rest as
their level parts are joined - 6 rewards.
