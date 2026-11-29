"""Scratch: what objects are in the loader's 'existing objects' list (EngineData 0xff6c5dd, esi = item)?"""
import os, sys, struct, collections
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
from mem import Proc
ADDR = 0xff6c5dd
def cb(pid, ctx):
    p = Proc(pid); esi = ctx.Esi
    vt = p.u32(esi); f14 = p.u32(vt + 0x14)
    fields = struct.unpack("<12I", p.read(esi, 48))
    name = None
    for k in range(1, 12):
        try:
            s = p.cstr(fields[k], 48)
            if s and s.isprintable() and len(s) > 2: name = (k * 4, s); break
        except Exception: pass
    return (hex(esi), hex(vt), hex(f14), name)
out = []
try:
    g = headless.Game("C1_4", cmds=["god 1"], lock=True, crash=out, crash_bp=(ADDR, cb), timeout=90)
    g.advance(1); g.close()
except Exception as e:
    print("game:", type(e).__name__, e)
bps = [e["bp"] for e in out if "bp" in e]
print(len(bps), "list items hashed")
c = collections.Counter((b[1], b[2]) if isinstance(b, tuple) else b for b in bps)
print(c.most_common(6))
for b in bps[:12]: print(b)
