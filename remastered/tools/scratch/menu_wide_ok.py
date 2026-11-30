"""Scratch: wide Graphics screen - Shadows by arrows, then reach Ok by arrows (pointer after each)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_menu_keys as T
wide = "--stock" not in sys.argv
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=(T.wide_plugins() if wide else []) + [T.ASI], **({"res": "1280x720"} if wide else {}))
try:
    T.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4,arrowright,arrowright,arrowright,enter,w1.5")
    T.keys(g, "arrowdown,arrowdown,enter,w1,arrowright"); print("knob", T.pointer(g))
    T.keys(g, "arrowleft,w0.6,arrowleft,w0.6"); print("after drag", T.pointer(g))
    for k in "arrowdown,arrowdown,arrowdown,arrowdown,arrowdown,arrowright,arrowright".split(","):
        T.keys(g, k); print(k, T.pointer(g))
    g.shot().save(os.path.join(TOOLS, "test-results", "menu_wide_ok.png"))
finally:
    g.close()
