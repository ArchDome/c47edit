# Cut text in the game's language file, and a laptop for C5_2 (owner 2026-12-29) - PLAN, nothing built
File: Setup/locale.zip > resources.xml (1856 texts). Search: texts no script, level pack or program file names. Paths put together while the game runs do not show up in such a search, so lines
marked (?) must be checked in the game first. Voice lines: re-cutcontent.md (12-02) has the older list.
## Laptop for C5_2
Three texts are there, C5_2/Pre_laptop, and no laptop level uses them: short (ABORT, severe danger, do not go on, this is an order), long (ABORT, return to base, the Agency will disavow you)
and a letter from Diana (mission over, give yourself up to the police, wait for word). So a C5_2 laptop was written and dropped. Text only, no voice.
Also unused: C5_1/Letters, two old letters TO the professor (Lee, 1989; Pablo, 1989: wants 47 for himself, has heard of a grown number 48 in the cellar). Every laptop shows the letters
found so far, and C5_2 follows C5_1, so they were most likely meant for this laptop (my conclusion, not proven).
Build: copy C5_1_LapTop.zip with "C5_1/Pre_laptop" -> "C5_2/Pre_laptop" (same length, so a plain swap), played between C5_1 and C5_2. One page: the ABORT screen; Space or a click = Diana's letter; then the mission
starts whatever he does (47 goes against the order: that is the story). No shop, no map, no equipment: he keeps what he has. The two letters in the letter list. Skippable like the others.
Also fits: Agent 48 and the ending; the ICA box stays out of C5_2 (the Agency has dropped him). Test: start from C5_1's end and from the mission list, a save made before, all languages (others fall back to English).
## Other finds, not used in the original
| What | Where it could go |
|---|---|
| Debriefing texts, a clean and a messy version: C1_1, C1_2, C1_3, C1_4 (C3_1 only clean), with room for the number of dead | the payout screen: Diana's sentence above the sum |
| Laptop pages DURING C1_4: the herbalist, then the secret way through the cellar marked on the map | laptop during missions: Diana's news after a step |
| 47's thoughts at the start of C5_1 (deja vu, "not even supposed to have feelings"), and a long inner speech about being a killer | C5_1 start; trailer or ending |
| Dr. Kovacs / 47: two other versions of the talk (47 remembers the needle) | C5_1, by chance or on a second campaign; first lines need a new text (marked deprecated) |
| C4_1 guards: four short chats (ALREADY PLAYED by guard_chat, rr_guard_chat.py, on since 12-03; see item 6), two men who find the idol | patrols in the jungle; the idol lines for stash recovery |
| C3_1: bellboy asks for the master key, told where it lies | a CLUE that is a voice, exactly the owner's rule on puzzles |
| C1_4: joke password | already in the owner's plan |
Used by now in our build: waiters, Tzun, Ivan 2-5, barman, dentist 2-3, dogs, SWAT, professor 6 / 8.
Not cut although the search lists them (names put together while running): Pablo's taunts, limo driver, C1_2 guards, sailors, bath attendants.
Recorded voices in English.bin: the inner speech (AllLevels/Hitman/IntroSpeak/1, about 30 s; the text is longer, compare by ear), the C4_1 guard chats, both Kovacs versions, the bellboy's question. NO voice: the C5_1
deja vu line, the receptionist's answer (needs a recording), all laptop and debriefing texts.
## OWNER 2026-12-29: "Lets use all of these finds!!" - where each one goes
1. **"I'm a killer" speech = the escape film of the epilogue** (owner). The recording is 29.5 s and by its pauses ends with "easier and more difficult than you might imagine"; the rest of the text (science, religion) was
   never recorded, so subtitles show only the spoken part. The film (door, stairs, sunlight) must be at least 32 s long: first words when he is alone on the stairs, the last sentence as the light takes the picture, no other
   talk, music low under it. Skipping the film stops the voice. Not in the Italy ending or when 48 / the police win.
2. **Professor's two letters: real items.** In the original Lee Hong, Boris, Frantz and Pablo's levels have their letters as items; C5_1 and C5_2 have none: these two are only text. Put them where Dr. Kovacs is (on his body, second one on his desk),
   same envelope item as the others, readable, then in the laptop's letter list. Not needed for anything.
3. **C5_2 laptop:** above.
4. **C1_4 laptop news.** Page 1 when 47 has the jade figure: who the herbalist is, bring it to him. Page 2 only AFTER he has delivered it: the secret way marked on the map (earned, so no hint on how), Lee Hong's page.
   A quiet beep + the small "new message" sign; he reads it when he likes. "Diana's letter" on page 2 is empty in the original: leave it out.
5. **Debriefings** C1_1-C1_4, C3_1: one sentence above the sum on the payout screen (payout-screen.md). Clean text = nobody but the needed dead; messy = else. Fill in the real number of dead; correct the original's spelling
   (costumer). C3_1's messy one and the missions from C2_1 on do not exist: our own short sentences, or none (ask when it is seen).
6. **Jungle guards' four chats:** pairs in C4_1, never while alarmed, each once per visit. CORRECTION (account 3, 12-30 13:53): the four chats are not unused: guard_chat (tools/rr_guard_chat.py, on by default since 12-03, test_guard_chat.py) plays C4_1/Dialog/Guard/1-4, the next unheard chat at any two calm soldiers within 5 m. The coordinator's decision 12-30: guard_chat stays; MP7 adds to it only (stop voice and text when one man is no longer calm, hurt or dead, then the chat counts as heard; the level's own post pairs where one is near; once a visit over F5/F9). Data: notes/mp7-jungle-chats.md. "I found the idol" lines: only if a patrol really finds it, else with the recovered stash (check the words fit).
7. **Kovacs' other two versions:** first campaign as today, then by chance; the first two lines need their real words (listen).
8. **Deja vu line (C5_1 start):** no recording: owner may record it. Text as is.
9. **Bellboy and receptionist (C3_1):** question is recorded, the answer (the key lies by the vacuum cleaner) is not: needs a voice. Heard only when 47 stands near; check in game that it is true.
Order: 3, 2, 6, 9 (level data, small) / 4, 5 with the laptop and payout work / 1 with the epilogue.
## CHANGED 02:26 after A3's check (replaces "Build" above): no laptop SCENE for C5_2
C5_1's end loads C5_2_Pre directly (fixed in the game's program). A real laptop scene would need a rename trick and would bring C5_1's map, target and Equipment pages, with the risk of handing out the kit twice. So: our own
page in the laptop's look on C5_2_Pre: ABORT, then Diana's letter, texts read from the language file. A3 checks if the page can wait there and where C5_1's payout is shown.
Professor's letters: need two new item rows + two item groups + ProfAss.sdl; readable when picked up, no laptop list. After the hideout week.
## FINAL 02:28: the message comes at C5_1's WON end (held already): paper, rating panel, (payout), ABORT, Diana's letter, then C5_2. Not from the mission list, Free Play, F11 or a save: C5_2_Pre cannot be held.
Found on the way: C5_1 has no pay row, and its stock end writes 13000 credits into the record: would overwrite the campaign's balance. A3 cures the balance; pay for C5_1 = the owner's decision, proposal from the model.
## OWNER 2026-12-29: C5_1 pays NOTHING. The $100.000 is the bait (the mission is called "The Setup"), 47 is on the run afterwards.
So: no pay row, balance after C5_1 = balance before (minus what he bought for it), the same for C5_2. Follows from it (my reading): the Agency has dropped him, so no cleaners and no cleaning bill for C5_1 / C5_2 either, no bankruptcy there.
Rating, Silent Assassin / Badass, paper and notoriety count as everywhere. The briefing keeps promising $100.000. No payout page; instead one line on the ABORT page: "Reward: $100.000 - PAYMENT CANCELLED".
