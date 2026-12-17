"""Probe (saves): which object's skeleton setup crashes C1_1's start (hitmandlc+0xf76e0)? Names the objects the
crashing thread's registers and stack point at (name string at +0x34, parent at +0x44). args: --stock."""
import os, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from mem import Proc
import test_checkpoint as tc
plug = [] if "--stock" in sys.argv else [tc.ASI]
CR = []
def hook(pid, e):
    p = Proc(pid); out = []
    def rd(a, n):
        try: return p.read(a, n)
        except Exception: return None
    def name(o):
        b = rd(o + 0x34, 4)
        if not b: return None
        s = rd(struct.unpack("<I", b)[0], 48)
        if not s: return None
        s = s.split(b"\0")[0]
        return s.decode("latin-1") if s and all(32 <= c < 127 for c in s) and len(s) > 2 else None
    vals = [(r, v) for r, v in e.get("regs", {}).items() if isinstance(v, int)] + [("s%d" % i, v) for i, v in enumerate(e.get("stack", []))]
    for r, v in vals:
        n = name(v)
        if n:
            pb = rd(v + 0x44, 4); par = struct.unpack("<I", pb)[0] if pb else 0
            vt = struct.unpack("<I", rd(v, 4) or b"\0\0\0\0")[0]
            out.append("%s=%08x vt %08x '%s' parent %08x '%s'" % (r, v, vt, n, par, name(par)))
    eb = e.get("regs", {}).get("Ebp", 0)
    r50 = rd(eb + 0x50, 4)
    if r50:
        r = struct.unpack("<I", r50)[0]; out.append("[ebp+0x50]=%08x: %s" % (r, (rd(r, 32) or b"").hex(" ")))
        x8 = rd(r + 8, 4)
        if x8:
            x = struct.unpack("<I", x8)[0]; out.append("X=%08x: %s" % (x, (rd(x, 96) or b"").hex(" ")))
            F = os.environ.get("C47_PROBE_SPK")
            if F:
                import zipfile
                spk = zipfile.ZipFile(F).read("Pack.SPK"); pexc = spk.find(b"PEXC") + 8; base = x - pexc
                lo = spk.find(b"PVER"); mem = b""
                for a in range(lo, pexc + 0x4000, 0x1000):
                    mem += rd(base + a, 0x1000) or bytes(0x1000)
                fl = spk[lo:lo + len(mem)]
                d = [i for i in range(0, min(len(mem), len(fl)), 4) if mem[i:i+4] != fl[i:i+4]]
                out.append("base %08x: %d diff words; first at file %s; last %s" % (base, len(d), [lo + i for i in d[:5]], [lo + i for i in d[-3:]]))
                runs = []; 
                for i in d:
                    if runs and i - runs[-1][1] <= 64: runs[-1][1] = i
                    else: runs.append([i, i])
                out.append("diff runs (file offsets): %s" % [(lo + a, lo + b + 4) for a, b in runs[:30]])
    return out
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=plug, crash=CR, crash_hook=hook)
try:
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ["arrowdown"] * 2 + ["enter", "enter"]: g.press(k); g.advance(0.6)
    for i in range(60): g.advance(0.5)
    print("alive")
except Exception as e:
    print("EXC", e)
finally:
    time.sleep(1)
    for e in CR:
        if isinstance(e, dict) and "regs" in e:
            print("exc %08x at %08x regs %s" % (e["code"], e["addr"], {k: hex(v) for k, v in e["regs"].items() if isinstance(v, int)}))
            for l in e.get("extra") or []: print("  ", l)
    g.close()
