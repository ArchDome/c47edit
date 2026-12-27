"""Automated headless test (startup-death-1224): c47turn's hero vtable hooks go in without a crash even when the page's
write access is taken away again right after c47turn's VirtualProtect.

The crash behind it: 1 menu start in 12 on a busy PC died 3.2 s after its start with an access violation at
c47turn.asi+0x5ee0: crouch_legs::install did "VirtualProtect ok; read the slot; write the slot" on HitmanDlc's hero
vtable (read-only data) and the WRITE faulted - somebody put the page's protection back in between (every plugin patches
HitmanDlc at that same moment; the widescreen fix h1w.asi and any WriteProcessMemory put the old protection back when
they are done). Players have the same plugins, so they can meet it: the game closes at start with no message.

The race itself is a few instructions wide, so this test makes it certain: an execution breakpoint on kernel32's
VirtualProtect (the crash catcher's debug registers) turns the first 3 requests for write access to the hero vtable's
page into "read-only" - the call still returns success, the page is read-only when c47turn writes. (Only the first 3:
WriteProcessMemory refuses a read-only DATA page - it only writes through execute protections - so the fixed writer
needs one honest VirtualProtect to get its hook in; with every request sabotaged it gives up after 50 tries, no crash,
no hooks: seen 12-24.)
  game 1 (control, no breakpoint): the hooks are in (c47turn_crouchlegs[2] == 3); gives kernel32's base.
  game 2 (sabotaged): pass = the breakpoint changed at least one request, the game reaches its first frame and runs 30
     more, the three slots (hero vtable +0x734 / +0x738 leg IK, +0x848 clip phase) point into c47turn.asi and
     c47turn_crouchlegs[2] == 3.
Without the fix (vprot.rs write_slot; `--asi <old c47turn.asi>` runs any build): game 2 dies at start, access
violation in c47turn.asi.
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from mem import Proc
from pe_util import Bin

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "slot_write_race")
HERO_VT = 0x0fec9eb4 - 0x0fcc0000                    # HitmanDlc RVA of the player class vtable
SLOTS = (0x734, 0x738, 0x848)

def state(g, asi):
    b = Bin(asi); base = g.p.modules()[os.path.basename(asi).lower()]
    dbg = struct.unpack("<5I", g.p.read(base + b.exports["c47turn_crouchlegs"] - b.base, 20))
    dlc = g.p.modules()["hitmandlc.dlc"]
    slots = [struct.unpack("<I", g.p.read(dlc + HERO_VT + s, 4))[0] for s in SLOTS]
    size = b.pe.OPTIONAL_HEADER.SizeOfImage if hasattr(b, "pe") else 0x40000
    return dbg, [base <= s < base + size for s in slots], slots

def main():
    os.makedirs(OUT, exist_ok=True)
    src = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else os.path.join(headless.SHARED_PLUGINS, "c47turn.asi")
    asi = os.path.join(OUT, "c47turn.asi"); shutil.copy2(src, asi)       # a copy: the build output stays unlocked
    ok = True
    def check(name, v):
        nonlocal ok
        print("  %-78s %s" % (name, "ok" if v else "FAIL")); ok = ok and bool(v)

    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[asi])
    try:
        g.step(10)
        dbg, ours, _ = state(g, asi)
        k32base = g.p.modules()["kernel32.dll"]
    finally: g.close()
    print("game 1 (control): c47turn_crouchlegs %s, slots in c47turn.asi %s" % (list(dbg), ours))
    check("control: the three hooks are in", dbg[2] == 3 and all(ours))

    kb = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "kernel32.dll"))
    vp = k32base + kb.exports["VirtualProtect"] - kb.base
    hits = []
    def sabotage(pid, ctx):
        p = Proc(pid)
        ret, addr, size, prot = struct.unpack("<4I", p.read(ctx.Esp, 16))
        dlc = p.modules().get("hitmandlc.dlc")
        if dlc and (dlc + HERO_VT) & ~0xfff <= addr < ((dlc + HERO_VT + 0x900) | 0xfff) + 1 and prot in (0x04, 0x08, 0x40, 0x80) and len(hits) < 3:
            p.write(ctx.Esp + 12, struct.pack("<I", 0x02))                # PAGE_READONLY: "ok", and the page is read-only
            hits.append((addr - dlc, prot)); return "VirtualProtect(%x, %d, %#x) -> read-only" % (addr, size, prot)
        return None

    ev = []; err = None; g = None; dbg = (0,) * 5; ours = []
    try:
        g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[asi], crash=ev, crash_bp=(vp, sabotage))
        g.step(30)
        dbg, ours, slots = state(g, asi)
    except Exception as e: err = e
    finally:
        if g is not None: g.close()
    print("game 2 (the first write-access requests for the hero vtable page answered with read-only: %d requests%s)"
          % (len(hits), ", e.g. HitmanDlc+%#x asked %#x" % hits[0] if hits else ""))
    if err is not None: print("  the game: %s: %s" % (type(err).__name__, str(err)[:900]))
    else: print("  c47turn_crouchlegs %s, slots in c47turn.asi %s" % (list(dbg), ours))
    for e in ev:
        if isinstance(e, dict) and "error" in e: print("  crash catcher:", e["error"])
    check("the breakpoint changed at least one request (the sabotage ran)", len(hits) >= 1)
    check("the game started and ran 30 frames (it did not crash)", err is None)
    check("the three hooks are in all the same", dbg[2] == 3 and len(ours) == 3 and all(ours))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
