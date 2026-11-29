"""Scratch: which byte reliably says "console open"? 3 open/close cycles (c47menu loaded, like a player's game);
keep bytes in ZSysInterface (0x4000), ZSysCom (0x2000) and system.dll's writable data whose value is the same in
every closed sample, the same in every open sample, and different between the two. Screenshot of an open console."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, pe_util
ASI = os.path.join(TOOLS, "..", "mod", "assets", "plugins", "c47menu.asi")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[ASI] if "--stock" not in sys.argv else [])
try:
    g.advance(2)
    si, sc = g.sysinterface(), g.syscom()
    areas = [("sysinterface", si, 0x4000), ("syscom", sc, 0x2000)]
    files = {f.lower(): f for f in os.listdir(headless.GAME)}
    for mod, base in g.p.modules().items():
        if mod not in ("system.dll", "hitmandlc.dlc", "enginedata.dll", "globals.dll", "gsc.dll", "renderopengl.dll", "locale.dll"): continue
        b = pe_util.Bin(os.path.join(headless.GAME, files[mod]))
        areas += [("%s+%x" % (mod, s.VirtualAddress), base + s.VirtualAddress, s.Misc_VirtualSize)
                  for s in b.pe.sections if s.Characteristics & 0x80000000]
    def rd(): return [g.p.read(a, n) for _, a, n in areas]
    closed, opened = [rd()], []
    for k in range(3):
        g.press("tilde"); g.advance(0.6); opened.append(rd())
        if k == 0: g.shot(os.path.join(TOOLS, "test-results", "console_open.png"))
        g.press("tilde"); g.advance(0.6); closed.append(rd())
    for ai, (name, a, n) in enumerate(areas):
        for i in range(n):
            cv = set(s[ai][i] for s in closed); ov = set(s[ai][i] for s in opened)
            if len(cv) == 1 and len(ov) == 1 and cv != ov:
                print("%s+0x%x: closed %02x open %02x" % (name, i, cv.pop(), ov.pop()))
finally:
    g.close()
