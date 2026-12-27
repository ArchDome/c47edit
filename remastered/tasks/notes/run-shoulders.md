# 47's run: "his shoulders are popping out too much" (owner, 2026-12-27 00:10)
- Clip data of C1_4 in playtests 040-045 compared: Run is identical in 040-044 (the game's own clip); 045 has Contracts' Run, the old one kept as C47_Run.
- Switch contracts_walk (yes in presets/playtest/playtest023.ini): it failed silently on all 13 levels until the cure of 2026-12-25 (anm_crouch_port.py:385), so 045 is the first build that really has it. It swaps Walk_Forward, Run and the standing poses together (anm_walk_port.CLIPS).
- Upper arm joints against the neck joint, cm, mean over the 19 frames: left -6.5 -> -5.0, right -5.5 -> -4.4; highest -4.4 -> -2.4 and -3.3 -> -1.7. Width 36.1 -> 36.4, elbows the same. So raised, not wider.
- NOT yet seen in the game (owner playing): tools/scratch/runcmp/film_run.py films both, cmp.png = stick figures.
- Ways: (a) the game's own Run back, walk and standing stay; (b) Contracts' legs with the old shoulders (clavicle tracks of C47_Run).
- 00:25 owner: original run back. Branch run-stock (off next-046): Run taken out of anm_walk_port.CLIPS; walk and standing poses stay.
