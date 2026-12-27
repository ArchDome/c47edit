# Sound mix and second wind on the beat (owner, 2026-12-27 01:00)
Owner: "The second wind music volume is so much louder than everything else ... monitor sound mixing across the board to keep it fair and gameplay alert. The score is epic, but it is essential a player can hear a guard's footsteps around him." "It lasts too long after you win the minigame, it should die down in 15 or 20 seconds." "Third shot hits the lead up beat to the beat drop, then you come back with full health." "The time to score a headshot in this mode differs between difficulties."

## Causes (read in the code)
- The song is fight_music (Sounds\FightMusic.wav), not a second wind track: it plays under 35 % health. Second wind revives at 40 health; one more hit and it goes on until he is healed.
- It plays through winmm PlaySoundA: always 100 %, the music slider (owner: 70) does nothing; it plays OVER the level's music. RMS -18.8 dBFS over the whole song, -16 after the drop.
- Footsteps: see sw-audio.md Q56 (stock: a guard's step at 5-7 m just above the ambience at -43 dBFS).

## The song (110 BPM, a beat = 0.545 s, a bar = 2.18 s)
0:00 swell; 0:17.45 drums join (small drop); 0:36 string theme, quietest just before; **0:52.36 THE DROP** (bar 25 begins: deep bass + pad + theme an octave up, +10 dB); lead-up beat 0:51.82. End 1:27.3. Picture and film: tools/scratch/music/d.png, second_wind_drop.mp4.

## Second wind, new
| | time for 3 headshots | on the beat (+-) |
|---|---|---|
| Mom | 17.5 s (8 bars) | 0.40 s |
| Easy | 13.1 s (6 bars) | 0.30 s |
| Normal | 10.9 s (5 bars) | 0.25 s |
| Professional | 8.7 s (4 bars) | 0.15 s |
- The song starts so many bars before the drop when he goes down. Everything here is wall time: slow motion does not slow the music.
- Third headshot on the lead-up beat = full health, the drop comes as he stands up. Third one earlier = revived as today (40), the song jumps to the drop on the next beat. Misses = dies as today; never punished for being early.
- Help on screen: a beat light, three dots, ring closing on the lead-up beat.
- After the drop: 8 bars at full, then out: silent 17.5 s after the drop, whatever his health.
- Not twice at once: while it plays the level's music is down.

## Mix rules for everything of ours
1. Every sound of ours obeys the player's sliders (music by MusicVol, effects by SfxVol, voice by SpeechVol). No PlaySoundA for anything longer than a click.
(Sound of dying: notes/dying-sound.md)
2. Low-health music outside second wind: CUT from the game (owner 2026-12-27). Second wind's song = mix D with sounds 6/60, 8/84, 8/85 up 9 dB (tools/second_wind_song.py on second-wind-cut -> music-preview/Romania/Second Wind.wav -> Sounds/SecondWind.wav).
3. Order of importance: guards' steps and voices, shots, alarms and detection sound, own steps, ambience, music.
4. A measured check: record the game's own output (tools/procloop.py): a guard's step at 6 m must be found (step_waves.py, z over the threshold) with every music of ours playing at the default sliders. Red = no build.
5. List of all sounds we added, with loudness and which slider rules them.
