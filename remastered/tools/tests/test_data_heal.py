"""Automated headless test: the Jade Figurine crash's known spots are put back when overwritten (c47menu data_heal.rs;
[Menu] DataHeal=1, every build).

The crash (playtests 030, 042: HitmanDlc+0x1c1238 when an item changes state, e.g. a weapon is drawn) needs one of
three constants in HitmanDlc's data to be overwritten: the string "rItem" (rva 0x22074c), the type table's letter for
it (0x23c4a7) or that row's letter count (0x23c4a8). Who overwrites them is not known (tasks/notes/jade-fable.md).
Game 1, DataHeal=1, not a playtest build: each spot is damaged from outside in turn; within a second it holds the
   shipped bytes again and c47menu_heal counts the repair; after all three, weapons are drawn and the game lives.
Game 2, DataHeal=1 in a playtest build with the write trap on (both pages read-only): the same damage is written by
   the engine's own code, so that the trap sees it; it is repaired, the pages are read-only again, and the session
   log has the "heal" line with the damaged bytes. Then the engine's code writes 8 bytes elsewhere on the repaired page:
   the trap logs those 8 bytes and no KNOWN SPOT (its copy of the page knows about the repair; a3-review2.md finding 1).
Game 3, DataHeal=0: the damage stays (put back by the test before the game runs on).
--stock: no plugin, as game 3 (expected FAIL).
MUTATE DataHeal=0 -> red at game 1.   exit 0 = pass
"""
import ctypes, glob, json, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
from test_data_trap import spare

MUTATE = [("ini", "c47menu", "Menu", "DataHeal", "0")]
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
FEED = os.path.join(headless.GAME, "Feedback")
PAGES = (0x220000, 0x23c000)
WRITE8 = 0x0fe80320 - 0x0fcc0000                       # thiscall (dst, b): [dst] = ecx ; [dst+4] = b
# (name, rva of 8 bytes holding the spot, the shipped 8 bytes, the damaged 8 bytes)
SPOTS = [("the string rItem", 0x22074c, b"rItem\0\0\0", b"\0Item\0\0\0"),
         ("the row's letter", 0x23c4a4, b"\x20\x20\x20\x72\x01\0\0\0", b"\x20\x20\x20\x00\x01\0\0\0"),
         ("the row's letter count", 0x23c4a4, b"\x20\x20\x20\x72\x01\0\0\0", b"\x20\x20\x20\x72\x00\0\0\0")]

def plugin(tag, ini):
    d = os.path.join(TOOLS, "test-results", "data_heal_" + tag); os.makedirs(d, exist_ok=True)
    asi = shutil.copy2(SRC, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\n" + ini)
    return asi

class Log:
    """The "heal" lines in the session log since this object was made."""
    def __init__(self): self.at = {f: os.path.getsize(f) for f in glob.glob(os.path.join(FEED, "session_*.jsonl"))}
    def heal(self): return self.lines("heal")
    def lines(self, kind):
        out = []
        for f in sorted(glob.glob(os.path.join(FEED, "session_*.jsonl"))):
            with open(f, "rb") as h: h.seek(self.at.get(f, 0)); data = h.read().decode("latin-1")
            for l in data.splitlines():
                if '"e":"%s"' % kind in l: out.append(json.loads(l)["d"])
        return out

def heal(g, asi):
    """c47menu_heal: (state: 1 on / 2 off, repairs, last rva, failed)"""
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    a = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_heal\0")))
    return [g.p.u32(a + 4 * i) for i in range(4)]

def prot(g):
    dlc = g.p.modules()["hitmandlc.dlc"]; o = []
    for a in PAGES:
        m = mem.MEMORY_BASIC_INFORMATION(); mem.k32.VirtualQueryEx(g.p.h, ctypes.c_void_p(dlc + a), ctypes.byref(m), ctypes.sizeof(m)); o.append(m.Protect)
    return o

def until(f, secs=6.0):                                 # the plugin's worker runs in real time
    end = time.time() + secs
    while time.time() < end:
        if f(): return True
        time.sleep(0.05)
    return bool(f())

def draw(g, n=4):
    """Weapons drawn and put away: each is an item state change, the crash's place."""
    for _ in range(n):
        g.press("pagedown"); g.advance(0.3); g.click(); g.advance(1.2)
    return g.alive()

def engine_write(g, rva, v):
    dlc = g.p.modules()["hitmandlc.dlc"]; a, b = struct.unpack("<II", v)
    g.remote.call(dlc + WRITE8, (dlc + rva, b), this=a)

def repaired(res, tag, ini, write, trap_on):
    asi = plugin(tag, ini); log = Log()
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi])
    try:
        g.advance(1.0); dlc = g.p.modules()["hitmandlc.dlc"]
        res[tag + ": switched on"] = until(lambda: heal(g, asi)[0] == 1, 10)
        if trap_on: res[tag + ": the trap has both pages read-only"] = until(lambda: prot(g) == [2, 2], 10)
        if not all(res.values()): return
        for i, (name, rva, clean, bad) in enumerate(SPOTS):
            n0 = heal(g, asi)[1]; assert g.p.read(dlc + rva, 8) == clean, name
            write(g, rva, bad)
            ok = until(lambda: g.p.read(dlc + rva, 8) == clean and heal(g, asi)[1] == n0 + 1, 3)
            print(tag, name, "repaired", ok, "heal", heal(g, asi), "now", g.p.read(dlc + rva, 8).hex(" "))
            res["%s: %s put back" % (tag, name)] = ok and heal(g, asi)[3] == 0
            if not ok: g.patch_memory(dlc + rva, clean) if not trap_on else engine_write(g, rva, clean)
        if trap_on:
            res[tag + ": pages read-only again"] = until(lambda: prot(g) == [2, 2], 3)
            lines = log.heal(); print("  log:", lines)
            res[tag + ": logged with the damaged bytes"] = any(l.startswith("put back the string rItem, it was: 00 49 74 65 6d") for l in lines) \
                and sum("put back type table, row r" in l for l in lines) == 2
            rva, was = spare(g, PAGES[1]); n0 = len(log.lines("trapbytes"))
            engine_write(g, rva, b"\x11\x22\x33\x44\x55\x66\x77\x88"); until(lambda: len(log.lines("trapbytes")) > n0 and prot(g) == [2, 2], 3)
            by = log.lines("trapbytes")[n0:]; engine_write(g, rva, was[:8]); print("  a write elsewhere on the page, +%#x:" % rva, by)
            res[tag + ": the next write is logged without the repair"] = len(by) == 1 and by[0].startswith("8 bytes changed from +0x%08x" % rva) and "KNOWN" not in by[0]
        else:
            res[tag + ": weapons drawn, the game lives"] = draw(g) and g.alive()
    finally: g.close()

def stays(res, tag, plugins):
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    try:
        g.advance(1.0); time.sleep(1.5); dlc = g.p.modules()["hitmandlc.dlc"]
        name, rva, clean, bad = SPOTS[1]
        g.patch_memory(dlc + rva, bad); time.sleep(1.5); got = g.p.read(dlc + rva, 8); g.patch_memory(dlc + rva, clean); g.advance(0.5)
        print(tag, "after 1.5 s:", got.hex(" "), "heal", heal(g, plugins[0]) if plugins else "-")
        res[tag + ": the damage stays"] = got == bad and g.alive() and (not plugins or heal(g, plugins[0])[:2] == [2, 0])
        return got == bad
    finally: g.close()

def main():
    res = {}
    if "--stock" in sys.argv:
        left = stays(res, "stock", []); print("FAIL (stock: nothing puts the bytes back)" if left else "PASS"); sys.exit(1 if left else 0)
    repaired(res, "release build", "PlaytestDebug=0\nDataHeal=1\n", lambda g, rva, v: g.patch_memory(g.p.modules()["hitmandlc.dlc"] + rva, v), False)
    if all(res.values()):
        repaired(res, "playtest build", "PlaytestDebug=1\nDataTrap=1\nDataHeal=1\n", engine_write, True)
        stays(res, "off", [plugin("off", "PlaytestDebug=0\nDataHeal=0\n")])
    for k, v in res.items(): print("%-60s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 14
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
