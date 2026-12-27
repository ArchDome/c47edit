# Script rules: only what is not in the table of branch c2-2-suit (tasks/notes/c2-2-suit/STATE.md)
Read separately, same result at the same address (gsc.dll 0x0fc19312). Nothing was compiled for this.
- Why nothing after `parentHandler(..);` runs: only instruction 0x36 `call` (0x0fc17aa0) saves a place to come back to; 0x7c overwrites the program
  counter. Seen in stock bytecode too: Personel02.sdl:62 (C0_1) is `switchHandler <address> 1`.
- Fields (`v.fx`) as arguments of a script's own function are fine: 108 in stock. So are names, plain numbers, strings; a call result is not used so.
- `return -x`: not in stock, unknown, avoid.
- One bool variable into another (`bA = bB;`) does NOT compile: "Cannot convert non-(float|int) in assignment" (first C1_4 build of c14-all, 47's
  own script). Write `if (bB) { bA = true; }`. `b = !b` is in stock.
- tools/gsc_check.py reports sums, calls and minus signs as arguments of a script's own function ("args"): none in the 13 stock levels.
