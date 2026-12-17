# Jungle suit hostile on sight (feature `jungle_suit_hostile`, for playtest 034)

Owner: "when 47 is wearing his jungle suit, it's actually hostile on sight."

## What stock does
- The outfit is called `Jungle` (script `TrackLinkObj.GetSuit`). Only the three C4 levels have it (`Clothes_Jungle`).
- **C4_3** already treats it as hostile: `C4_3ValidateAttack.sdl` (base, patrol and mansion guards) attacks 47 on
  sight when he wears `Jungle`.
- **C4_2** too: every Colombian soldier script there has `if (suit contains "jungle" && it's 47) attack`.
- **C4_1 did not.** `C4_1_ColumbianGuard.sdl` (the base of every C4_1 soldier class: patrol, paired, tower, bridge,
  stationary, plane, wing, officers) only attacks an armed 47 or one carrying the idol. An unarmed 47 in the jungle
  suit could walk right past them. That is the gap the owner saw.

## The change
- `tools/rr_jungle_hostile.py` adds the C4_2 / C4_3 rule to C4_1's soldiers: in `ValidateAttack`, if nothing else
  made 47 a target, he is in the `Jungle` suit and the soldier isn't already fighting, the soldier attacks
  (log: `RRJUNGLE attack`).
- Wired in `tools/build_mod.py` (C4_1 only, needs `script_size_limit`).
- Switches in `mod/features.ini`:
  - `jungle_suit_hostile = yes`
  - `jungle_suit_range = 0`: metres; 0 means as far as the soldier can see (the engine's sight: about 25-35 m, less in
    fog). For example, 15 makes them attack only within 15 m.

## Left alone, and why
- **The U'wa** (`C4_1_IndianGuard` and its bodyguard / bridge / paired versions, the chief, the brother) are separate
  scripts. They stay friends unless 47 attacks them, kills one or they find a body. The story needs them friendly:
  47 shows them the idol to get the cut scene.
- **C4_2's natives** and the **C4_1 river helicopter soldier** are different scripts and are unchanged.
- The soldiers' "back off" after 47 crosses the river (sight cut to 1-2 m) still works: sight is the engine's.
- A soldier's uniform is still a working disguise: the rule only fires for the `Jungle` suit.

## Test
`python tools/tests/run_all.py jungle_suit_hostile` (static part: `--static`; `--stock` = expected FAIL).

## For the playtest
- C4_1: walk towards a Colombian soldier in the jungle suit with no gun out. He should open fire as soon as he sees you.
- The U'wa must still greet you, and the idol cut scene must still play.
- In a soldier's uniform, soldiers should still leave you alone as before.
