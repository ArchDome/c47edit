"""Probe wrapper (not a test): run a test module's main() with the crash catcher keeping 4096 stack dwords; if its game
dies, every return address inside c47menu.asi is printed with the nearest COFF symbol of the built DLL.
  python probe_deepstack.py test_game_over [test args]"""
import importlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
os.environ["C47_CRASHLOG"] = "1"
import watch
d = list(watch.catch_crash.__defaults__); d[1] = 4096; watch.catch_crash.__defaults__ = tuple(d)
import bisect, headless
from probe_gameover_crash import coff_symbols, DLL

orig = headless.Game._crash_report
def report(self):
    orig(self)
    ev = getattr(self, "_crash", None) or []; mods = getattr(self, "_modmap", None) or {}
    if self.alive() or not ev: return
    bad = headless.crash_verdict(ev, mods)
    if not bad: return
    base = next((b for n, b in mods.items() if n.lower().startswith("c47menu")), None)
    syms = coff_symbols(DLL); keys = [s[0] for s in syms]
    print("DEEPSTACK crash at %08x, c47menu base %s" % (bad["addr"], hex(base) if base else None), flush=True)
    for k, v in enumerate(bad.get("stack", [])):
        if base and base <= v < base + 0x400000:
            rva = v - base; j = bisect.bisect_right(keys, rva) - 1
            print("  esp+%04x c47menu+%06x %s+0x%x" % (4 * k, rva, syms[j][1] if j >= 0 else "?", rva - keys[j] if j >= 0 else 0), flush=True)
    # every stack dword that lands in some module (nearest base below, < 8 MB on): engine callers, e.g. who printf'd a
    # freed string (system.dll+0x16ecf, test_game_over scenario 3). Values only: not every hit is a return address.
    bases = sorted((b, n) for n, b in mods.items() if b); bk = [b for b, _ in bases]; shown = 0
    print("DEEPSTACK module hits (first 120):", flush=True)
    for k, v in enumerate(bad.get("stack", [])):
        j = bisect.bisect_right(bk, v) - 1
        if j >= 0 and v - bk[j] < 0x800000 and shown < 120:
            print("  esp+%04x %s+%06x" % (4 * k, bases[j][1], v - bk[j]), flush=True); shown += 1
headless.Game._crash_report = report

if __name__ == "__main__":
    name = sys.argv[1]; sys.argv = [os.path.join(HERE, name + ".py")] + sys.argv[2:]
    importlib.import_module(name).main()
