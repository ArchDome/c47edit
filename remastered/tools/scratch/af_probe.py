"""Scratch: is RenderOpenGL's anisotropy setter (vtable method around 0xfb724bb) ever called during a level load /
play, and did c47menu hook the import (state bit 4096)?"""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[ASI], extra_ini=["Anisotropy 2"], drop_ini=["Anisotropy"])
try:
    g.advance(2)
    base = g.p.modules()["renderopengl.dll"]
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, base + (0x0fb724bb - 0x0fb70000), size=1, kind="x", secs=3.0)))
    t.start(); time.sleep(0.3)
    g.cmd("giveall"); g.advance(2)
    t.join()
    print("setter calls during play:", sum(res.values()) if res else 0)
    print("plugin state %#x, af %#x" % (g.plugin_call(ASI, "c47menu_state") & 0xffffffff, g.plugin_call(ASI, "c47menu_af")))
    print("ini Anisotropy lines:", [l for l in open(g.ini, encoding="latin-1").read().splitlines() if "nisotrop" in l])
finally:
    g.close()
