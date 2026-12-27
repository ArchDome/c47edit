# Instinct (was: Focus), Mom difficulty, pistol whip (owner, 2026-12-27 00:20)
Owner's words: "when you're spotted on easy mode the game activates focus mode for you. Focus capacity on easy triple. 4th super easy: mom difficulty, max capacity two minutes, recharges quickly on its own. Rename focus mode and call it instinct. Instinct can be spent to keep 47 from getting detected as well. 47 can turn his head away from a guard that is detecting him, some kind of sly animation. Add the whistling detection sound." And from Contracts the pistol smack when a person is too close to shoot.
UNFINISHED sentence of the owner: "In slow motion as you're slowly taking out your weapons to shoot your first shot is ..." (asked).

## Numbers now (slowmo.rs): full bar 3 s real time, passive refill Easy 45 s / Normal 150 s / Professional none.
| | capacity | refill on its own | starts by itself when spotted |
|---|---|---|---|
| Mom | 120 s | empty to full in about 20 s (first guess) | yes |
| Easy | 9 s | 45 s | yes |
| Normal | 3 s | 150 s | no |
| Professional | 3 s | none | no |

## Rules (my proposal where the owner said nothing)
- Automatic start: once per spotting, at the moment the bar is full / the attack begins; pressing the key ends it; not again until he has lost everyone.
- Every text the player reads says Instinct (HUD, key row, tips, laptop, installer, guide). The engine action name RRBulletTime and the save value RR_SlowFill keep their names.
- Mom = a real 4th choice on the new-game slider and in the pause menu. The engine knows 0..2 only: engine value stays Easy, our own flag beside it, saved with the profile and each save. Everything else as Easy (saves, guards, prices) unless the owner says more. Every place that prints or reads the difficulty has to know it.
- Blend in: hold the key while a guard is noticing 47 in a DISGUISE: suspicion stops rising and slowly falls, Instinct drains fast (about 1 s of bar per second, faster the closer he is). Not in the own suit, not with a drawn gun, not while trespassing in the open, not once hostile. Empty bar = it goes on rising. Same key as slow motion or another one: open.
- The look: head and neck turned away from the most suspicious guard (bone turn, 0.3 s in, 0.4 s out), chin down. Later perhaps a hand to the face (Contracts set 1: UB_Scratch_Nose, UB_Scratch_Head).
- Sound: our own whistle (tools/scratch/music/whistle.py), louder and higher with the bar; direction from the guard; own volume; off on Professional? (open). Absolution: 43,222 finished recordings in FMOD banks, most without a name; no recipe in the files. Nothing of it into the mod.

## Pistol whip
Contracts set 0 (47's own) UB_PunchGun: frames 7-20 at 25 fps = 0.52 s, upper body, so also while walking. For rifles Punch_Rifle_Close (15 frames, whole body). Fire button with a pistol in hand and a person nearer than about 1 m in front = whip instead of a shot. Proposal: knocks out a civilian or a guard from behind, a guard from the front staggers first; no bullet, quiet, counts as an attack when seen. Check on the skeleton: ported as crouch clips (anm_crouch_port). See fists / unarmed code first.

## Pause menu
Fixed on detect-clear e44a179a (compiles; game test owed: bar up, Esc, Options page, back: nothing drawn, bar the same after). Why missed: every meter test looked at the mission, none at the menu over it. Rule from now on: a HUD test always takes a picture with the pause menu open. Also check bars of Instinct, item wheel, arrows, HIDDEN.

## 2026-12-27 afternoon: blend in = HOLD THE ACTION KEY (E), no slow motion. Rules: blend-in.md, top part (wins over "same key as slow motion" above).
