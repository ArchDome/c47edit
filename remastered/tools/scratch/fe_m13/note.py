f="J:/GameDev/C47-wt/fire-escape/tasks/notes/fire-escape.md"
t=open(f,"rb").read().decode("utf-8").replace("\r\n","\n")
def cut(a,b,new):
    global t
    i=t.index(a); j=t.index(b,i) if b else len(t); t=t[:i]+new+t[j:]
NEW='''## The reds of the queue run, 2026-12-27 01:51 (read 12-28 from the logs, the code and the level data; no game run since)
That run was branch j10-queue (aabeea89): this branch at 522da0dc plus two commits that change tests only (briefing_power for Esc).
Nothing of the feature differs. ambush passed. The four reds, all of them the same in the re-run where the log is kept:

| part | cause | whose fault | cure |
|---|---|---|---|
| test_fire_escape `stairs` | The first limousine's scene held him from 29.3 to 45.1 s on the landing at 1600, 27 cm before the mark. go() counted that into its 12 s and gave up. **Proven:** 395 frames at 25 a second = 15.8 s, in the log to the tenth. | test | Drive.clock() leaves held time out. A wall still fails. |
| saves `stairs`, `walk` | The mission never started: the point a save takes was 0, 0, 0 in 4 of 4 games, which it is only under the briefing laptop. **Proven.** The menu bit the test asked said "no menu". Likely, not seen: the arrival playing behind the laptop hid the pointer and ate the one Space. | test | start_mission(): presses until the engine keeps his place, else an error. r2_ledge.log (12-26, C1_1, same route) needed exactly one more press. |
| saves `guards`, the crash | An item sent to 47 with the laptop still up. See "The crash at hitmandlc+0xe5261". | test | the same: it cannot get to the item |
| test_fire_escape `mission` | The helicopter's arrival scene (CutSequence03HeliArrive, 186 frames = 7.4 s) held him from 447.0 to 454.4, 3 m from the sniper's place. Released, he ran 9 m and was shot 2.4 s later. **Proven:** the length, the script, the log. | **the feature** | On the roof, the top landing and the first flight the scene is left out; the helicopter waits those 8.9 s without it. |

- Why the last one is a cure in the level and not in the test: the screen says "get off this roof" and the game then takes the
  controls away (tasks/DESIGN.md: never take control away, let consequences punish). The helicopter's clock stays as it was.
- **Not proven:** that he now gets down alive. On paper 9 m to the parapet, the hop and the top flight take 5-6 s of the 9. Whether
  the helicopter itself (it gets "Attack" before the scene) shoots during the wait: not in the scene's 7.4 s, unknown without it.
  y_mission.log (12-25) shows a death on the top landing with no hold before it: he only walked there (155 cm/s).
- The scene plays only when the helicopter is within 55 m of him as it first sees him: so not in every run.
- Static check: `python tests/test_fire_escape_static.py`, no game. Fails with each of the three old files, and with the clock alone undone.
- `walk` now waits for both limousine scenes first and must save at the first F5: a later one took him standing, and tested nothing.

'''
i=t.index("## Not proven\n"); t=t[:i]+NEW+t[i:]
cut("- Save / load on the stairs and with guards waiting: never passed.","- \"The whole way\"","- Save / load on the stairs and with guards waiting: never passed, because no run of it ever got into the mission.\n- The arrival scene left out (12-28): never played, not even compiled by the game.\n")
cut("- **Most likely reason for both","- **stairs:** F5 pressed","- The reason for all of them: the mission never started (the table above).\n")
cut("- **guards:** never got to the save.","How a load places him:","- **guards:** never got to the save: the crash below.\n\n")
cut("## The crash at hitmandlc+0xe5261 (seen once","## Left",'''## The crash at hitmandlc+0xe5261 (12-25 21:37, twice on 12-27): the test's item under the laptop
`exception c0000005 at hitmandlc.dlc+0xe5261 (0fda5261); stack refs [+0x22074c, ntdll+0x7a8c0]; last engine line (ZIKLnkObj.cpp:4125) INT3`
- The instruction asks the message's data for "rItem" (slot 0x9c of what it takes for an event table). **The object it got is the
  rifle's handle**, what test_scope_zoom.give() sends with MSG_ADDITEMTOINVENTORY: a number, no pointer.
- How that message got there: the function (0xfda51c0) compares the message's number with 47's own (+0x2f8..+0x314; +0x304 =
  MSG_CANPICKUPITEM, the check of line 4125). A number is handed out by name, counting up, by the scene manager (EngineData
  0xff648e0, tables at +0x15c and +0x160). **A pushed scene puts both tables away and starts new ones (0xff70b10).** Under the laptop
  give() asks the laptop's table and sends the answer to a 47 who knows the mission's.
- Proven by reading: the tables, the switch, the compare, the instruction. In the right table the two names cannot share a number, so
  the crash itself says the wrong table was up; the four games beside it stood under the laptop too. Not read from a running game: the
  two numbers. One run shows them, and sends nothing: `C47_REMOTE=0 python scratch/fe_msgids.py`. Expected: under the laptop
  the manager's ADDITEMTOINVENTORY = 47's third or fourth own number (+0x300 / +0x304), other tables than in the mission.
- **The player:** no way to it found. The engine's own senders ask the manager in the scene they run in, and 47 does not run under the
  laptop. **For every test:** never give() before 47 has a place (fire_escape_drive.started).

''')
cut("## Left",None,'''## Left: the games, in this order
In tools/, no ship.lock, nobody playing; `export C47_LOW_PRIO=1 C47_ALONE=0 C47_REMOTE=0` and
`C47_FE_BASE="J:/GameDev/C47-wt/pt-1226-final/build/Hitman Codename 47 TEST/C1_HongKong/C1_1.zip"` (a C1_1 without the stairs: the driver
puts today's rr_fire_escape.py on it. A build that has the old stairs is taken as it is and shows none of this.)
1. `python tests/test_fire_escape.py --part mission`, 3 times. Look for: 'Member14_Heli': 'SearchForHitman' after the shot (its script
   compiled), no "the game held 47" after it, health on the street. Shot during the wait? Then note 2 below.
2. `python tests/test_fire_escape.py --part stairs`, then `--part ambush`.
3. `python tests/test_fire_escape_saves.py --part stairs`, `--part walk`, then `--part guards` 3 times (M13 asks 3 of 3). Nothing else beside
   it in this worktree: it swaps the installed C1_1.zip and puts it back.
4. Only if guards crashes again: `python scratch/fe_msgids.py`.
5. J10: 20 running descents a flight, the running jump from the roof (scratch/run29.sh; fe_desc.py, fe_arc2.py).
6. Build (ask first), `python re/compile_check.py C1_HongKong/C1_1.zip`, all parts on the build, related tests, clip, new pictures.

Notes: (1) shift-join-11 holds this branch up to 522da0dc, unchanged. (2) If he is still hit on the way: hold the helicopter back longer in
its man's script, in the same branch. (3) The join's helicopter_hunt (off) patches the same script after this: checked, both fit.
''')
open(f,"wb").write(t.encode("utf-8"))
