"""Scratch: catch the crash of a level with an object inserted into the clip tree."""
import os, sys, copy, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S

path, rel = headless.private_level("C1_HongKong")
crash = []
try:
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries and o.get("Routs") == "" and o.get("Create") == 0][0]
    tops = [o for o in lv.objects if o.path == ["<clip>"] and o.chunk.subchunks and o.classname == "ZGROUP"]
    lv.insert_object(tops[-1], "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16))
    lv.save(path)
    pidmods = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, crash=crash, timeout=60)
        g.advance(3); print("alive?", g.alive()); g.close()
    except Exception as e:
        print("game:", type(e).__name__, str(e)[:80])
    time.sleep(1.0)
finally:
    if os.path.exists(path): os.remove(path)
from pe_util import Bin
import glob
bins = {}
for f in glob.glob(os.path.join(headless.GAME, "*.dll")) + glob.glob(os.path.join(headless.GAME, "*.dlc")) + [os.path.join(headless.GAME, "hitman.exe")]:
    try: b = Bin(f); bins[os.path.basename(f)] = (b.base, b.base + len(b.data), b)
    except Exception: pass
def where(a):
    for n, (lo, hi, b) in bins.items():
        if lo <= a < hi: return "%s+%x" % (n, a - lo)
    return "%x" % a
mods = next((e["modules"] for e in crash if e.get("modules")), {})
for n, base in sorted(mods.items(), key=lambda kv: kv[1]):
    key = next((k for k in bins if k.lower() == n), None)
    if key:
        lo, hi, b = bins[key]; bins[key] = (base, base + (hi - lo), b)        # runtime base
        if base != lo: print("relocated:", n, hex(lo), "->", hex(base))
    elif 0x10000000 <= base < 0x13000000 or n.endswith((".dll", ".dlc")) and base > 0x11000000: print("module", n, hex(base))
for e in crash[-3:]:
    if "exit" in e: print("EXIT"); continue
    if "error" in e: print(e); continue
    print("exception %#x at %s info %s" % (e["code"], where(e["addr"]), [hex(i) for i in e["info"]]))
    print("   regs", {k: hex(v) for k, v in e["regs"].items() if not k.startswith("[")})
    for k, v in e["regs"].items():
        if k.startswith("["): print("   %s %s" % (k, " ".join("%08x" % x for x in v)))
    print("   stack", [where(v) for v in e["stack"] if any(lo <= v < hi for lo, hi, b in bins.values())][:10])
    n, (lo, hi, b) = next(((n, x) for n, x in bins.items() if x[0] <= e["addr"] < x[1]), (None, (0, 0, None)))
    if b:
        va = e["addr"] - lo + b.base
        for l in b.dis(va - 0x18, 12): print("     ", l)
