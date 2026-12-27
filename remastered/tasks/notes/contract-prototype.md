# Early prototype of the one-life mode (owner's go: 2026-12-26, about 22:00)

**2026-12-27: plan A parked, PLAN B chosen by the lead because the owner wants the maze as two shooting courses: hideout-courses.md.**
Base: branch contract-mode, tasks/notes/contract-mode.md (design; read it first). This note changes the order of its steps.

The owner: "Lets really explore how much randomization we can add to these missions? Random objectives, not just killing a target, but perhaps things like
leaving the red dragon amulet (from C1_3) in a tricky spot. And also stealing an item from a well guarded spot. Lets consider bringing in characters and
objects from one mission into another. Mixing up guard patrols and NPC locations. I think to keep the game fresh and interesting a player will have to
adapt on the fly to his environment rather than relying on brute memorization."

**The test for every idea: does the player have to look and adapt, or can he play it from memory?** Random but unfair is worse than fixed: always possible unseen in the suit.

## Prototype 1: one job in the hotel (C3_1), new every time
Started on its own (switch `one_life`, default off); not part of the campaign; no purse, no run yet; saves allowed so that it can be tried.
A code (e.g. K7M-2QX) draws all of this; the same code gives the same job. F11 = a new code, F9 = the same job.
| drawn | from |
|---|---|
| the job | **kill** one of the 19 guests / **leave** the amulet in a place / **steal** an item from a guarded place |
| start | RespawnPos 04 to 07 (checked safe) or the front door |
| guards | which policeman stands at which post, which rounds are walked and in which direction |
| guests | who lives in which room, where the day begins |
| guests from elsewhere | 0 to 2 people of other missions as understudies (precedent: rr_street_civilians.py) |
Then 47 has to get out. Told in words at the start and on the laptop.

## Parts, each its own branch off next-046, each own files, switches off
- **P1 contract-core** (A3): pure generator (code -> job, unit test: 10,000 codes, no impossible one, all variants occur), module one_life.rs, the three job kinds, the end of the
  mission, laptop text. The campaign's Hitman.sav must stay byte for byte the same.
- **P2 contract-shuffle** (A3): posts, rounds, guests' rooms and starts mixed at load by the code. Never two on one post, never an empty key post without a reason, all on the walk grid. Shown on a map: 6 codes side by side.
- **P3 contract-cast** (A3): things and people from other missions: the Red Dragon amulet from C1_3 to carry, put down, pick up in C3_1; one stealable thing in a guarded place; two understudies. Prepared at install from the player's own files.
- **P4 lists** (A2, paper): for C3_1, then C1_4: 12 places to leave a thing and 8 to steal from, each with height, who sees it, the unseen way in the suit, how hard (1 to 5); exchange groups of posts and rounds; which people of other missions fit where.
- Later: the hidden hunter (step 1 of the design), a second level (C1_4), three jobs in a row, purse.

## Done when
Five codes played by the harness with 47 in the suit: one kill, two leave, two steal: each can be finished, the exit counts, nothing else fails the mission; without the switch the hotel is byte for byte as before.
One clip per job kind and the map of six codes for the owner. Their question then: did you have to adapt?

# Second go (owner, 2026-12-26, about 21:55): no rating, a hideout, a dealer, a remote bomb
"Forget about trying to get SA or BA or suit only ... They dont score you. Instead you can pick bonus objectives and get rewarded for that too ... lets be very open minded and creative. The focus
should be on this rogue like tension. Lets create a hideout room for 47 that has badass weapons rack for all collected weapons and a gun range (pull these items from training). Whatever weapons he has
in his inventory in the hideout he'll bring with him in the mission. If he dies, then the weapons are gone. Ofc completing objectives gives you mercers and every mission should have a secret item
dealer NPC. Lets also look into creating a remote bomb item. We essentially already have this item in the game, but let 47 drop it anywhere and blow it up. In the center of the room 47 can go to his
laptop (we can take this from the cutscene in c1_1.) to pick his next mission."

## Decided by that
- **No rating in this mode:** no SA, BA, suit-only badge, no circle, no rating page. The end page says: money earned, bonuses done, what you brought home.
- **Bonus jobs are chosen, not scored.** Before each job the laptop offers three, you take one or none. Never two of one family. A timed one is won when the job is done, not at the exit.
  Families, ours: quiet (nobody finds a body; never seen in a second outfit), bold (use the thing you bought; the remote bomb with nobody else hurt), greedy (bring home a guard's gun; empty the safe),
  fast (within N minutes of the first step inside), odd (leave a coin on the dead man's table; stand 30 s in a guarded room). The riskier, the more it pays. The bonus must not pay more than the job itself
  (a complaint players have about the official mode).
- **What you carry is what you risk.** The rack keeps everything collected; what 47 has on him as he leaves goes with him; dead = that is gone, the rack stays. (Same feeling as the official mode's gear wall.)
- **A secret dealer in every mission:** one person of the level, drawn by the code, sells 3 things from what the level has. Not marked; one sign gives him away, and he moves on if guards are alert.

## Parts, after P1 has written the interface
- **P5 hideout** (A3): a private copy of C0_1, made at install from the player's own file: the range, targets and weapons are there already (data: C0_Target_01, C5-2_SniperRange, Bullet_TargetPaper, C3_Locker_01).
  Cut to one part that holds together (range + one room), training script out, laptop and desk from Cutscenes/C1_HongKong/C1_1_HitmanArrive.zip in the middle. First version: rack = rows of real items on lockers / tables that
  47 picks up and puts back; laptop = key E opens a plain page with two jobs. Look first at what cutting costs: hiding and locking doors may be enough.
- **P6 remote-bomb** (A3), own switch, useful in the normal game too: drop anywhere 47 can put things down, detonator in hand, bang at that place. Present: C4_3 "BombRemote Bomb" / "BombRemote Remote" (plants only at
  BombPos, then a cut scene and LabDestroyed), C1_2 BombCarIgnition. Wanted: an explosion with its damage at any place (find what the engine offers: grenade-like damage, sound, light), guards hear it, one bomb at a time, saved and loaded, no
  mission event set off by mistake. Finding it: a guard picks it up or raises suspicion (later).
- **P7 dealer + bonus jobs** (A3, after P1): talk with E, 3 things, price from the run's purse; the list of bonus jobs in the pure generator with a checker each.
- **P8 ideas on paper** (A2): 40 bonus jobs, each with how the game can tell it was done; the hideout's plan from above with rack, range, laptop; dealer spots and signs in C3_1 and C1_4.
Order: P1 to P3 stay first (one playable job in the hotel), P6 at once (stands alone), then P5, then P7.

# Death and home (owner, 2026-12-26, about 22:05): settles the open question
"when 47 dies he loses all the weapons and half of his money. And only on the showdown missions will the run end on death. There will always be a knife in the safehouse that 47 can bring, so he at
least won't be empty handed. To get a sense of how legendary the safehouses in the series have been take a look at ... hitman 2 (finish a mission and it takes you there) hitman contracts (training) and
hitman blood money (safehouse). This should inspire the level layout."
- Ordinary job: death = everything he carried is gone, half the purse is gone, back to the hideout, the run goes on. The rack at home stays.
- Showdown (the last job): death = the run is over.
- This replaces "death = the run is over. Always" and rule table "one life" in contract-mode.md; hunters, no saves and the ledger stay. "He loses all the weapons" is read as: all he had with him.
- A knife always lies in the hideout; it comes back after every death, free.
- Consequence for hunters: a sudden death costs less now, so they may be sharper earlier; showdown keeps the fair last moment.

## What made the old hideouts good (web search 2026-12-26 and the owner's memory; layouts not seen by us yet)
- **Hitman 2:** the shed at the church, small and private: a laptop in a chest, the mission starts there; after every mission you are back home.
- **Contracts:** a dark central hall with the collection in racks; three ways lead off it: target course, long sniper tunnel, sneaking course. The collection IS the centre.
- **Blood Money:** an old cellar: racks on the pillars of the passage, a place to shoot, the canary: one living thing that is his.
- Common to all: one sees at one look what one has earned; empty places show what is missing; weapons can be tried at once; it is quiet, lonely and his.
**Ours (proposal):** come in from above by the stairs or lift -> one hall. In its middle the desk with the laptop under the only bright lamp. Racks along both sides, one place per weapon, empty places as dark outlines.
The range opens straight ahead, so that a gun from the rack is fired ten steps further. A long side tunnel for the rifles (C5-2_SniperRange). A small table by the way out: the knife, always; what lies on it or in his coat goes with him.
One personal thing (idea: things brought home from jobs collect on a shelf). After a death: the places of the lost guns are empty, the lamp flickers, the knife lies there.
Before P5 builds: read the layout (rooms, sizes, sight lines) of the three from the owner's own copies in "other ioi games" on this PC, WITHOUT starting those games (mutex Hitboy); only sizes and ideas in our own words, nothing copied.
**Measured 2026-12-26 (branch hideout 3bd68ca7, hideout-research.md):** plan A = C0_1's firearms course (19 x 10.5 m, lift B) as the hall, pistol lane 23 m ahead, 60 m rifle tunnel above, close-combat room (knives) as his quiet room. To check in the game: sight line down the lane, lift B stops on both floors.
**A2's lists for the hotel (2026-12-26, our repo):** a2-contract-1 5edde1fa (guests, looks, routines), a2-contract-swaps 20594866 (24 groups that may trade places, who must never move), a2-contract-cast 60b1bd61 (10 people and 12 things from other missions, all pass a dry-run
import into C3_1; only skeletons 07, 08, 10, 11 work there; Boris carries the envelopes = steal job; Clone#9 looks like 47 = hidden hunter). Nothing seen in a game.
**A2, later on 2026-12-26:** a2-hideout 3653a2e4 (plan A drawn, 48 rack places for the 37 things he can own, every object to remove by name), a2-contract-ideas e37fa9a7 (40 bonus jobs, 17 work with signals of today; dealers: 6 people each in C3_1 and C1_4; take the two bath attendants instead of the chef and the florist).
