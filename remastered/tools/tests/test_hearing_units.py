"""Automated test (no game): hearing.py, the check that the guards in a --sound run really hear.

  - the spot in the clean HitmanDlc.dlc: right before the dispatcher's send, the bytes listen() looks for;
  - the counter's code, run by a small interpreter: a footstep of 47's counts for all and for 47, a guard's shot for all
    only, a sound of nobody's for all only, an unknown type for none; eax and the stack are never touched, and it ends
    with the game's own instruction and the jump back;
  - the verdict on a pretended game: heard = pass; no Sound.dll, nothing heard (47's own steps included), other bytes at
    the spot, a counter somebody overwrote, no game judged = fail; without --sound nothing is touched and it passes.
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import capstone
import headless, hearing as EAR
from pe_util import Bin

DLC = 0x0fcc0000; HERO_VT = headless.Game.HERO_VTABLE + DLC
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

class Mem:
    """The pretended game's memory: bytes by address."""
    def __init__(self, sound=True): self.b = {}; self.sound = sound
    def write(self, a, d): self.b.update({a + i: x for i, x in enumerate(d)})
    def read(self, a, n): return bytes(self.b[a + i] for i in range(n))
    def u32(self, a): return struct.unpack("<I", self.read(a, 4))[0]
    def modules(self): return {"hitmandlc.dlc": DLC, **({"sound.dll": 1} if self.sound else {})}

class Remote:
    def __init__(self, p): self.p = p; self.cur = 0x00500000
    def alloc(self, d): a = self.cur; self.p.write(a, d); self.cur += (len(d) + 15) & ~15; return a

class FakeGame:
    HERO_VTABLE = headless.Game.HERO_VTABLE
    def __init__(self, site, sound=True): self.p = Mem(sound); self.remote = Remote(self.p); self.p.write(DLC + EAR.SITE, site); self.closed = 0
    def patch_memory(self, a, d): self.p.write(a, d)
    def alive(self): return True
    def close(self): self.closed += 1

def run(g, esi, edi):
    """Runs the code from the patched spot until it is back in the game; {register: value} it changed."""
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); p = g.p
    r = {"esi": esi, "edi": edi, "ecx": 0}; at = DLC + EAR.SITE; flag = None; back = at + 6
    for _ in range(40):
        if at == back: return r
        i = next(md.disasm(bytes(p.b.get(at + k, 0x90) for k in range(12)), at)); at += i.size
        num = lambda s: int(s, 16) if s.startswith("0x") else int(s)
        m, o = i.mnemonic, i.op_str
        if m == "jmp": at = num(o)
        elif (m, o) == ("mov", "ecx, dword ptr [esi + 0xc]"): r["ecx"] = p.u32(r["esi"] + 0xc)
        elif (m, o) == ("cmp", "ecx, 0xf"): flag = (r["ecx"], 0xf)
        elif m == "ja": at = num(o) if flag[0] > flag[1] else at
        elif (m, o) == ("test", "edi, edi"): flag = (r["edi"], 0)
        elif m == "je": at = num(o) if flag[0] == flag[1] else at
        elif m == "jne": at = num(o) if flag[0] != flag[1] else at
        elif m == "cmp" and o.startswith("dword ptr [edi], "): flag = (p.u32(r["edi"]), num(o.split(", ")[1]))
        elif m == "inc" and o.startswith("dword ptr [ecx*4 + "):
            a = r["ecx"] * 4 + num(o.split("+ ")[1].rstrip("]")); p.write(a, struct.pack("<I", p.u32(a) + 1))
        elif m == "mov" and o.startswith("ecx, dword ptr [0x"): r["own"] = num(o.split("[")[1].rstrip("]"))
        else: raise AssertionError("unexpected instruction: %s %s" % (m, o))
    raise AssertionError("never came back")

def judged(site, sound=True, heard=True, spoil=False):
    """The verdict of a pretended --sound run."""
    EAR.RESULTS.clear(); sys.argv.append("--sound")
    try: EAR.on()
    finally: sys.argv.remove("--sound")
    g = FakeGame(site, sound); EAR.listen(g)
    if heard and g._ears["counts"]: g.p.write(REC, bytes(12) + struct.pack("<I", 1)); run(g, REC, 0)
    if spoil: g.p.write(DLC + EAR.SITE, bytes(6))
    g.close(); g.close()
    return EAR.ok(), g

REC, HERO, GUARD = 0x00700000, 0x00710000, 0x00720000

def main():
    b = Bin(os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "HitmanDlc.dlc")); d = b.data[EAR.SITE:EAR.SITE + 14]; site = bytes(d[:6])
    check("the spot in HitmanDlc.dlc", b.base == DLC and site == bytes.fromhex("8b0d0c00eb0f") and bytes(d[6:]) == EAR.TAIL, bytes(d).hex())
    site14 = bytes(d); make, EAR.make_noise = EAR.make_noise, lambda g: False      # (47's own steps need a game)
    good, g = judged(site14)
    check("a sound was told: pass", good and g.closed == 2, EAR.RESULTS)
    p = g.p; p.write(HERO, struct.pack("<I", HERO_VT)); p.write(GUARD, struct.pack("<I", HERO_VT + 4)); s0 = EAR.seen(g)
    for t, who in ((4, HERO), (1, GUARD), (6, 0), (16, HERO)):
        p.write(REC, bytes(12) + struct.pack("<I", t)); r = run(g, REC, who)
        check("type %d: the game's own instruction ran, back in the game" % t, r.get("own") == 0x0feb000c and r["esi"] == REC and r["edi"] == who)
    s = EAR.seen(g); diff = lambda k: {t: s[k][t] - s0[k][t] for t in range(EAR.N) if s[k][t] != s0[k][t]}
    check("counted for all: 47's step, a guard's shot, nobody's impact", diff("all") == {4: 1, 1: 1, 6: 1}, diff("all"))
    check("counted for 47: his step only", diff("47") == {4: 1}, diff("47"))
    check("no Sound.dll: fail", not judged(site14, sound=False)[0], EAR.RESULTS)
    check("nothing told to anybody: fail", not judged(site14, heard=False)[0], EAR.RESULTS)
    check("other bytes at the spot: fail, nothing patched", not judged(b"\x90" * 14)[0], EAR.RESULTS)
    check("the counter was overwritten: fail", not judged(site14, spoil=True)[0], EAR.RESULTS)
    EAR.RESULTS.clear(); check("no game judged: fail", not EAR.ok())
    check("without --sound: no keyword, the game untouched, pass", EAR.on() == {} and (lambda g: EAR.listen(g) is g and not hasattr(g, "_ears"))(FakeGame(site14)) and EAR.ok())
    check("on by default, --nosound off", EAR.on((), True) == {"sound": True} and EAR.wanted())
    sys.argv.append("--nosound"); check("--nosound: the deaf run", EAR.on((), True) == {} and EAR.ok()); sys.argv.remove("--nosound")
    EAR.make_noise = make

if __name__ == "__main__":
    main()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
