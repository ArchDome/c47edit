# Ghost Town: the ICA cleaner, the mop, the shredder van (owner, 2026-12-27 04:05)
Owner: "if everyone in a mission is killed then an ICA cleaner pulls up in a van with a mop and starts cleaning up the mission. [He] can basically wear a clean suit with ICA logo and ofc can be killed by 47 too lol. 47 can get the mop, which cleans up blood and starts disposing of bodies. Bodies can either be thrown into water or brought inside the van where they can be dropped into a shredder. If you fully clean up after a mission where you kill everyone you get the ghost town rating and a strange report in the newspaper."
Builds on clean-scene.md (counts), newspaper-and-vanish.md (paper), a2-vanish-places 76359571 (where a body can be gone), a2-mess-count, a2-clean-scene-rules.

## How it plays (OWNER = said, REST = my proposal)
1. OWNER everyone is dead -> some seconds of silence (mine: 10, was 40) -> THE ARRIVAL, a short film (owner, 05:40): "The cleaner van is introduced in a cutscene where you see it arrive on screen,
   drive on it. Then a message in that blue info text pops up and says 'there's no one to notice if there's no one to notice', a reference to an Absolution meme where a bunch of guards are dead in a hotel lobby."
   - Shots (mine): low over the ground, bodies in the front, silence, only wind. The van drives into the picture, slows, steers politely around one body, stops. Door. White boots,
     the mop bucket set down. Then back to 47 and the blue text. 8-10 s, skippable, once per mission. OWNER 05:47: "Mission timer should never stop": the clock runs on through the film and the cleaning.
   - Text exactly (owner corrected it on 2026-12-27): "Nobody will notice if there's nobody to notice." In the game's own info box (DisplayInfo, the blue text), not the plugin's green lines. Stays about 5 s, also after a skip.
   - The cleaner has only two texts: this one and the notice about the last few (2b). In the paper's local language switch it plays no part.
   - The place is chosen so that the van's way has no wall and the camera sees at least one body; if none lies near, the shot starts on the empty street.
   - Found in the game's files (names only): C1_2 has a filmed car arrival (CarArrival, CarArrival_cameraonly, CarPath), C2_2 an ApproachTruck, engine and door sounds are in all mission levels.
2. OWNER a man in a white clean suit with the ICA emblem gets out with a mop. He is on 47's side: never suspicious, never alarmed, walks past 47 with a nod.
2b. THE CREW AND THE LAST THINGS (owner, 05:43): "The cleaner if given enough time can completely clean the mission on his own, at least almost completely. More cleaners should come for those
   bigger missions. As you start to get down to the last few things that need to be cleaned, they pop up in your map now after a notice from the game."
   - Without 47's help the crew does about 95 % (bodies, blood, casings, guns). It leaves what it cannot reach: roofs, ladders, water, behind locked doors. That is 47's part.
   - Crew size when the van comes, by the amount of work (bodies + stains): up to 10 bodies 1 man, up to 25 2, up to 45 3, more 4 (proposal). Goal: 6-8 minutes without help, in every mission.
     They share the level by area, one drives the bodies, never two at the same stain. All in one van. Each can be killed and is then one more body, and the others go on.
   - THE LAST FEW: at 5 left (or under 5 %, whichever is more, at most 10) one notice in the blue info text, proposal: "Almost spotless. The rest is on your map." From then on every thing left
     is a mark on the live map, own sign per kind (body, blood, casing, gun), height shown (above / below), gone when cleaned. Before that nothing is marked: looking is part of it.
   - Same on all difficulties (Professional's map hides people, not dirt). Pad: the map key as always.
   - A thing nobody can reach (under the floor, in a wall) must never count: checked every time the notice comes, taken off the list and logged. So 100 % is always possible.
2c. CLEAN MODE MUSIC (owner, 05:47): "In the calm style of the hotel exploration music, once you're in clean mode the music should switch to that stress free vibe."
   - From the blue text on until the exit: fight / alarm music ends for good, calm music takes over with a slow fade (3-4 s). Killing a cleaner: the music stops dead for some seconds, then goes on.
   - First step: the hotel's own calm music, played from the player's own game (as the second wind song is made). Later a piece of our own, maybe the owner's first.
   - Sent 05:48: clean-music/hotel-calm.mp4 = Hungary/Main without its beat (only the deep notes and the airy tones; notes channels 0, 1, 4/96, 6/36, 7/36), 45 s; hotel-layers.mp4 = the song built up in 6 parts.
     Maker: tools/scratch/music/hotel_film.py. ASKED: without the beat or the song as it is. Idea if the owner likes both: the beat comes back when the last thing is clean.
3. He works by himself but slowly: nearest blood first. A second mop leans on the van: 47 takes it (OWNER: 47 can get the mop). Both can work at once.
4. Mop = two-handed, no use limit (the napkin has 2). Hold Use on a stain, 1-3 s by size. Guards are dead, so time is the only cost.
5. Bodies (OWNER): into water, or into the van: drag to the ramp, Use, he is lifted in, the shredder runs, the van shakes, a dull grinding. Nothing shown inside: the sound is the joke.
6. OWNER he can be killed. Then: his body is one more to clean, his mop is free, and ICA sends nobody else. His fee is on the bill, with his funeral.
7. Fee: cleaner's visit costs a share of the pay (notoriety idea: cleaners cost money). Doing the most yourself = smaller bill.
8. The exit works at all times: leave early = normal rating and a normal massacre paper.

## Ghost Town rating
- Needs: everyone in the mission dead; every body gone (water / shredder / "gone" place); no blood; no casings or guns left. The cleaner counts only if he is dead.
- Bullet holes and broken glass stay (cannot be cleaned) and are allowed; the paper mentions them, puzzled.
- Seen or alarm does not matter: nobody is left who saw. That makes it the dark twin of Vanishing Act (nobody ever knew), not a step above it.
- Killing civilians still costs what it costs. The rating is a trophy, not a way to earn. Its own challenge (challenges.md), one per mission.
- "Everyone" = all living characters the level has at that moment, waves that can still come included. Who can never be reached is on a list per level, tested.

## The strange report
Not a crime: a riddle. Lamps on, tea still warm, forty people gone, the floor "cleaner than it has ever been". Police have no body, no blood, no witness, therefore no case. An ad from a cleaning firm with no telephone number. If the cleaner was killed: "a van has been parked there since Tuesday".

## Per place (first proposal; roads and models to check)
C1 Hong Kong: van on the street. C2 Rotterdam: van on the quay (+ harbour water). C3 Budapest: van at the hotel's delivery side; bodies are far from it, so a laundry cart would be the later answer. C4 Colombia: no van: a jungle truck. C5 Romania: van in the yard; C5_2 has no road in: not offered at first.
First level to build: C2_1 or C2_2 (road, water, few civilians).

## Technical, to check first
- Is there any van / truck that drives in by script (47's own car, the C1_1 limo, the jungle trucks) and can it stop with an open back?
- Mop: which stock clip can carry it (two-handed gun hold)? Sweeping needs an animation of ours. NPC rule: his AnimFile must be in the level's Pack.ANM or the load crashes (A3, contract-cast).
- ICA emblem: only from the player's own game files, never drawn after another game's.
- Can a body be taken over a quay edge (a2-vanish-places: 47 stops at ledges)? The van's ramp has the same problem: one "put him in" action solves both.
- Can all be dead without the mission breaking (scripts that wait for a person)?

## Order
1 count "everyone dead" + tests -> 2 "put him in" action (water edge, van) -> 3 mop for 47 -> 4 van and cleaner drive in, he mops -> 5 rating + paper texts -> 6 other levels. Behind ghost_town = no.

# Newspapers: the look of the late 90s, per place
Seen 2026-12-27 as pictures of old copies (style only; no layout, name, text or picture is taken over):
| Place | Feel of the time | Our page |
|---|---|---|
| Hong Kong | loud colour: two or three big photos or drawings fill most of the page, heavy headlines, also upright ones, coloured boxes, red and yellow, little text | The Kowloon Lantern: full colour, headline over the picture, a drawn scene of the crime with arrows |
| Rotterdam | sober big sheet, black and white: name across the top, three small teasers under it, serif headlines, narrow columns, one large photo, small ads at the foot | Het Kraanblad: the driest one: a massacre next to the tide table |
| Budapest | evening tabloid: slanted name in a red block that need not stand at the top, black headlines in boxes, red, short teasers | Esti Goz: name in a slanted red box, three boxed stories |
| Colombia | red crime pages: huge red serif headline with a thin blue line above it, row of faces, strip of teasers on top | El Tucan Matutino: red headline, blue line, the police sketch as one of the faces |
| Romania | poor paper, black and red, round red stamp as the name, odd miracle stories on page one | Felinarul Vaii: round red stamp, our story next to a miracle |
Background: Hong Kong's papers turned to one or two main stories with big pictures after 1995 (SCMP); Rotterdam had one merged city paper from 1991 (Wikipedia); Budapest's tabloids began 1989 and 1994 (Wikipedia); Bogota's evening tabloid lived on crime stories (El Espectador); Romania's first tabloid was known for bombastic headlines (puterea.ro).
Landscape page from a2-paper-draw stays (readable from a sofa); each place gets its own layout file: colours, headline font, where the name stands, number of pictures.

## Local language switch (owner, 04:14: "Let's also have a local language toggle for the newspaper text")
- One key on the paper turns it over between English and the place's own language, at once; the choice is remembered (also in Options). Default English.
- Languages: Chinese as written in Hong Kong (traditional characters), Dutch, Hungarian, Spanish, Romanian. The newspaper's name, date and price are always local.
- Same facts in both: picked by the same block and version number, numbers from the same source. A test: every English line has its local twin with the same gaps.
- Numbers need rules per language: Hungarian and Chinese have no plural after a number, Romanian has three forms ("20 de ..."). Each language file says its own.
- Letters: the page is drawn with the fonts of the player's own Windows (nothing shipped): that also ends the open serif question. A missing Chinese font = English, no empty boxes.
- The jokes are rewritten, not translated word by word. A native speaker should read each before a release.

## From account 2's check (2026-12-27, refs/a2in/a2-ghost-town, PLAN.md + CHECK.md)
First level C2_1: 23 bodies (fewest with a road and deep water), cars already drive there by script. Van = Car_02_DutchGang with a new body. At 47's own pace 4 men need 12-34 minutes, so the crew
works faster than him (factor per level, about 7 minutes). Crew steps by bodies only: 12 / 25 / 45. Ivan never counts in C2_1. All of this is ours, the owner may change it.

- 2026-12-27: the cleaner = the bath attendant (C3_1), all white; van = our own mesh, 848 triangles (refs from A2: a2-van-mesh, a2-cleaner-person). Pictures in laptop-comms/out/van and /cleaner.
