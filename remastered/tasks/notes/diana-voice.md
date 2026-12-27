# A voice for Diana (owner, 2026-12-27 02:00)
Owner: "Lets try setting up ElevenLabs for voiceovers and we attempt a British lady voiceover. Look at Diana from the Hitman 2 and Contracts and Blood Money briefings."
- FOUND: Codename 47 has her already: a DianaLetter in the briefings (Setup/Locale, resources.xml, <level>/Pre_laptop), signed "Diana Burnwood, Controller, The Agency". Never recorded. Old wish in FIXES 2448: "Diana explaining rules (C1_1)".
- How she is written later (texts read in the owner's copies; sound not heard): short lines, 10 to 30 words each. Hitman 2: over the radio DURING the job too, live and a little worried. Contracts: hello, client, reason, money, take care. Blood Money: letters found so far are menu texts only, briefings not found in M01.
- Ours: greeting, situation, target, one dry remark, money. 40 to 60 words, about 20 to 25 s. Plus short radio lines (spotted, clean, messy). Our own words.
- VOICE: an original one (Voice Design, or a library voice cleared for this). No cloning of the actress from any game, no game recording uploaded.
- Money: free plan = no commercial licence, credit needed; Starter = 6 dollars a month (1 the first month), with a commercial licence (elevenlabs.io/pricing, 2026-12-27). Try on Free, release with Starter.
- Key: only the owner makes it; Windows user variable C47_VOICE_KEY; never ELEVENLABS_API_KEY (the Premiere tool uploads when that is set). Limit: text to speech only, small credit limit.
- Tool: tools/scratch/voice/make_voice.py (counts only, unless --go), test_lines.txt.
- In the game: sound beside the laptop text, skip key, subtitles, own volume, switch diana_voice = no. Players without it lose nothing. State in the credits that the voice is made by a computer.
