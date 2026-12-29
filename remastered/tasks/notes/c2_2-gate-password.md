# C2_2: teaching the gate, and 47's terrible password (owner 2026-11-30 and 2026-12-29) - PLAN, nothing built
Owner: 47 can't pass a gate alone, he needs a buddy. A lone man asks a guard to walk him through (teaches it). If 47 has overheard the password (sounds like
"gopaneky") he can try it; his accent gives him away: "who is this??", guns on him, they try to arrest him. Funny, so players remember to find a buddy.
## In the game (Enemy.sdl, read)
- Box A at a gate: a disguised 47 passes only within 5 m of one of the gate's own men (rPiggyBacks), else DenyAccess with a voiced line; box B after that = attack.
- Patrols within 3 m of the gate guards already say the password: sounds *Russian_Password*, SayPassword().
- C1_4 has a cut, voiced scene of exactly this kind that no script plays: guard asks (NoPassword/1RDM), 47 BLUFFS (2H), guard reacts (3RDM). 47's own voice.
  Its subtitle is mock Chinese: Chinese nonsense at a Russian gate would be the joke. TO LISTEN TO FIRST; the original recording, no new voice for 47 needed.
## Three beats
1 SHOW. First gate, near the start, once 47 can see it: a worker in orange overalls asks a guard in a gas mask something and they go together; the guard
  says the password at the gate, both walk through. The words stay small talk (he forgot the password again), nobody explains the rule. Russian speech with our subtitles if the game's clips fit. Never blocks the player; plays once per mission start.
2 TRY. After 47 was within 8 m of a spoken password: action "Say the password" at a gate guard, disguised, no buddy within 5 m. Not shown before, never needed.
3 FAIL, always. 47 says it. Two beats of silence, the guards look at each other. "Who is this?!" Guns up, he is told to stop.
  By SUSPICION.md: warning with the gun out first. Backing off through the way he came = they let him go, this gate stays closed to him while they see him;
  going on, drawing or aiming = they shoot. Not an instant alarm for the whole harbour.
  NO text ever says "walk in with somebody", on no difficulty (owner: "that cheats the puzzle. But I want to give lots of clues").
Clues, all inside the world, from faint to strong; each can be missed:
  a far pair at the next gate; b near pair at this gate; c a man who comes alone is turned away, waits, and goes in with the next one;
  d the guards' own words: turned away: "Alone? Not here."; after the bad password: "Who is this?! Who are you with?";
  e two men on a break complain that they always have to wait for somebody to go in with. Never pointed out by a marker, a tip or 47.
Small extra (ours): secret challenge "Lost in Translation": say it, and still finish the mission.
## Order
1 listen to the cut lines and the *Russian_Password* clips, write down length and meaning. 2 beats 2 and 3, switch gate_password. 3 the show scene, switch
gate_lesson. 4 played from the menu: no buddy, buddy, password, password + walk on, save and load in the middle, both gates.
## Owner, later the same night
- 47's gate line: the owner records it (own 47 impression). Password clip sent (Russian_PassWord, one sound, 1.0 s). The C1_4 lines go to the 80s mode
  (notes/eighties-mode.md). So step 1 above is done but for the meaning of the Russian word.
- "Is the next gate visible in the distance? Show a buddy and a guard walking through there." Computed from the level's faces (no game): from gate 1
  (WarningBoxA#1, -156 / 73 m) the next gate (WarningBoxA#0, -60 / 124 m) is in plain sight, 108 m off, from every spot tried in the gate and most of the
  quay before it (30 to 60 m further west and south too). To check in a game: fog, and whether men are still drawn at that distance. A man is only about 25 pixels tall there on a 1080p
  screen: orange overalls beside a dark uniform, and the gate opening, must carry it. So: the near pair teaches with words, the far pair repeats it as a
  picture; start the far pair when 47 stands within 10 m of gate 1 and looks that way, again every 60 s or so until he has passed.
- 2026-12-29: the Russian words are written nowhere (scripts, locale texts, two web searches: nothing). Guess only, from the owner's "gopaneky": гопники (gopniki, GOP-nee-kee) =
  street thugs. Unproven: needs a Russian speaker or a speech tool. No subtitle with a translation until then. Half-speed clip sent.
- 2026-12-29, Whisper (large-v3-turbo, local, J:/AI/whisper, owner's yes to the download): the clip x3 = "Буква газета" (BOOK-va ga-ZYE-ta, "letter newspaper") in Russian and Ukrainian
  mode and as "Bukwa Gazeta" in Polish mode; also once at 1.2x speed. The single clip gives different nonsense nearly every time (Воквая жизнь, Воквар, Вуквага, Буква Z).
  Never anything like гопники: that guess is dropped. LIKELY AT BEST, not proven; a Russian speaker decides. No translation on screen until then.
- 2026-12-29: the owner's own take of 47's bad password is in: tools/test-results/gatepw/own/gate_47_clean.wav (22050 mono, 1.3 s; also a version 7 % deeper; raw.wav = untouched).
  Recorded very quietly (peak -31 dB), raised here. Rhythm close to the Russian's. Build: rr_voice.py packs it as a new speech file, played by 47 in the TRY beat.
- Second take from the owner: own/gate_47_take2.wav (and _deeper): 0.94 s of voice like the Russian's, recorded 11 dB louder than the first. The owner picks.
- OWNER PICKED the second take, normal pitch ("The new take"): mod/assets/sounds/own/C2_2_GatePassword_47.wav (raw one beside it). FINAL for the TRY beat.
