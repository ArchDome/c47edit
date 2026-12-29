# Score pages again + leaderboards (owner, 2026-12-29) - PLAN, nothing built
Owner: see the laptop's score page again for any campaign mission; a leaderboards page with all mission scores (time, stats, date), all profiles on
the PC, later real online ones; one total score a mission from rating + time.

## What is kept today
stats_pure.rs per mission: tries, deaths, best rating, best time. times.ini: best time / rating per difficulty. NOT the single runs: a page of an
old run cannot be shown. The newspaper's book (paper_record_pure.rs) has date, rating, time, difficulty and part of the numbers of the runs that
got a paper: older runs could be filled in from it, with gaps shown as "-".

## 1. The run book (first; without it nothing can be shown later)
One file per profile, one record per won end, written where rt_snapshot books the mission: mission, date + clock, difficulty, mode (campaign, free
play, one life), title, all numbers of the score page, time, saves loaded, tries before, pay, score rule's version, mod version, checks byte.
RAW numbers are kept, the score is worked out when shown: a changed rule re-scores every old run. Keep the newest 100 a mission + the best 10 a
mission and difficulty. Tests, cheats, debug speed-ups: not booked (stats' `counts`). C4_1, C4_2, C4_3 each their own.
## 2. The score page again
From the mission list, the hideout laptop and the leaderboard: the same page (rating_laptop.rs) fed from a record; older / newer run; that day's paper.
## 3. The leaderboard page
One mission at a time + "whole campaign" (sum of the best run of each mission). Filters: this profile / all on this PC; difficulty; best run each / all.
Reads every C47Saves\*\ run book, writes none of them. Mouse, keys, pad, readable from the couch.
## 4. The score (score.py: rule + examples + checks) - PROPOSAL
Rating: SA 7000, Badass 7000, Professional 5500, Hitman 4000, Butcher 2500, Mass Murderer 1000. Time: up to 3000, all at the gold time, none at bronze,
straight between. x difficulty: Mom 0.5, Easy 1, Normal 1.5, Professional 2. Most possible: 20,000. Speed can win one rating step, never two.
Equal points: better rating, then shorter time. Gold / bronze times (tools/profile_trophies.py) are first guesses, nobody timed them.
Open: loading a save puts the clock back, so a time with loads is not the same feat: "saves loaded" is shown, filter "no loads".
## 5. Online (later, the owner's own decision)
Needs a server, costs, privacy (a nickname only, off until the player turns it on) and a guard against made-up scores: a file on a PC can be edited.
Idea to look at: send the run's inputs and play them back to check it (the tests replay runs, but only at a fixed step). Nothing is sent before then.
Order: 1, 4, 2, 3, then 5.
