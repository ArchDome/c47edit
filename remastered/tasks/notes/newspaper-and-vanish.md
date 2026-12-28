# The newspaper and the "nobody ever knew" rating (owner, 2026-12-27 01:10)
Owner: "What if we basically turn this game into viscera cleanup simulator. If you dispose of all the bodies, off into the sea or in a sewer, clean up all the blood and don't leave a trace you get a special rating called something like mysterious disappearer, we can workshop the name." "Before the rating screen a newspaper shows up, inspired by blood money. A local newspaper describing the events of the level along with local ads. If you did a massacre it'll say madman found, along with a sketch of 47. This many bullets found at the crime scene."
Builds on clean-scene.md. Mock: tools/scratch/newspaper/both.jpg (paper.py).

## Order at a mission's end
last scene -> NEWSPAPER -> rating screen -> laptop (pay, costs, shop). Story first, numbers second, money last: the paper hints at what the numbers then prove. Any key goes on; it can be read again on the laptop (a folder of all front pages). Failed / dead: no paper (later perhaps "BALD MAN FOUND DEAD").

## The special rating
- Needs: every body of 47's gone for good (water, sewer; a closed container counts less, open point), no blood, no casings, no gun left, never seen, no alarm, no bullet holes or broken things.
- Above Silent Assassin: SA = nobody saw you. This = nobody knows it happened. An accident is not needed.
- Names: Vanishing Act (first choice) / Nobody Was Here / Never Happened / Without a Trace / Mysterious Disappearer (owner's).
- Not every mission may allow it (no water or sewer): a list per level first; where none exists, one place is added, or the rating is not offered there and the report says so.
- KNOWN: C1_3 has the stock goal: body into the sewer (RedDragonMemberHidden; the box in the shaft). Same idea for every body and level: a "gone" box (water, shaft). A body in it is counted, then taken away.
- Fair: 47 can only drag, slowly. It must stay a hard extra, not something each mission demands.

## The paper
- One paper per place, invented names: Hong Kong, Rotterdam, Budapest, Colombia, Romania. Own look and own words; NOTHING taken from another game's papers (text, layout, art).
- Built from the mission's real numbers. Headline picked by the worst / best thing: massacre, civilians, gun fight, a body found, a clean kill, an accident, vanished.
- Text = sentences with gaps {bodies} {casings} {gun} {windows}, 4-6 versions each, never the same twice in a row. Numbers in the paper = numbers in the report (one source, tested).
- Picture: police sketch of 47 in the outfit he was SEEN in, better the more witnesses (0 = photo of the place; 1 = a bad drawing; 5 = the good one). Else a photo of the scene.
- Notoriety: what the paper knows raises it. No sketch = nobody knows him. A gun left behind or used again = "the gun matches".
- Three ads: one plain joke, one that hints at a shop item or the next mission, one that answers what 47 did (cleaners wanted, sewer covers).
- Tone: dry, straight face. The victims' deaths are not the joke; 47's mess is.
- Skippable in one press, 4:3 and 16:9, readable from a sofa (HUD size).

## Order of building
1 count sources (clean-scene D) -> 2 text picker, pure rules with tests -> 3 page drawn in the game from a fixed example -> 4 end-of-mission order -> 5 sketch by witnesses -> 6 "gone" places per level + the rating. All behind newspaper = no, vanish_rating = no.

(Look per place, local language switch, Ghost Town rating: notes/ghost-town.md)

## The paper turns from its own language into English (owner, 2026-12-28)
"how about when you look at a paper, it shows the native language first and then fades into the translated to english text. With a small prompt at the bottom of the screen to toggle the language"
- Every paper opens in its own language (after a mission, on the desk, on the wall), rests a moment, then its words fade into English.
- A small prompt at the bottom of the screen switches the language at any time.
Our choices, to be judged by eye: 1.5 s in its own language, 0.8 s fade; only the words fade, the paper, name, photo and lines stand still; the switch fades
too, faster (0.3 s), and once the player has used it nothing changes by itself any more; closing works at any moment; no font for a language = English at once, no
message. The cards on the wall and the paper on the desk stay in their own language: he reads it when he picks it up.
