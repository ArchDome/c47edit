"""Unit test, no game (~12 s): which key briefing_power presses when the running c47menu cannot say (headless.py
briefing_power, _old_c47menu; 12-26).

The fault: with an OLDER c47menu of the test's own (no c47menu_laptop_space export, e.g. 044's plugin) the install's
ini decided, and an install with LaptopSpace=1 got Space - a key that plugin does not have: the briefing stayed up.

A fake Game (plugin_call / press / laptop_space_on replaced):
1. own plugin without the export, install ini LaptopSpace=1 -> Esc.
2. own plugin without the export, install ini 0 -> Esc.
3. no plugin of the test's own, install ini 1 -> Space ("sneak"), as before.
4. own plugin WITH the export but a remote call failing (TimeoutError) -> the install ini decides, as before (Space).
5. own plugin with the export, LaptopSpace on, no laptop up -> one Esc (unchanged path).
6. the briefing up, Space pressed; laptop_up then reads 0 but the laptop's frame count still moves (a wall-clock miss)
   -> not "gone": briefing_power(tries=1) returns False after its 6 s (before: True at once).
7. the same with every call after the press failing (TimeoutError) -> not "gone" either (False).
8. laptop_up 0 and the frame count standing -> gone (True), as before.
exit 0 = all hold."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

def fake(own, exports, ini_on, fail=False, state=(1 << 2, 0)):
    G = headless.Game
    g = G.__new__(G)
    g.laptop_space = True                                  # _laptop_space_default leaves the plugin alone
    g.plugin_handles = {"x/c47menu.asi": 1} if own else {}
    pressed = []
    def plugin_call(p, name, args=()):
        if name not in exports: raise KeyError(name)
        if fail: raise TimeoutError("remote call stalled")
        return state[0] if name == "c47menu_laptop_space" else state[1]
    g.plugin_call = plugin_call
    g._c47menu = lambda: "x/c47menu.asi" if own else None
    g.laptop_space_on = lambda: ini_on
    g.press = lambda k: pressed.append(k)
    return g, pressed

def main():
    both = ("c47menu_laptop_space", "c47menu_laptop_up")
    res = {}
    g, p = fake(True, ("c47menu_laptop_up",), True); g.briefing_power()
    res["1. older own plugin, ini LaptopSpace=1: Esc (%s)" % p] = p == ["esc"]
    g, p = fake(True, ("c47menu_laptop_up",), False); g.briefing_power()
    res["2. older own plugin, ini 0: Esc (%s)" % p] = p == ["esc"]
    g, p = fake(False, both, True); g.briefing_power()
    res["3. no own plugin, ini 1: Space (%s)" % p] = p == ["sneak"]
    g, p = fake(True, both, True, fail=True); g.briefing_power()
    res["4. own plugin with the export, call failing, ini 1: Space (%s)" % p] = p == ["sneak"]
    g, p = fake(True, both, True, state=(1 << 2, 0)); g.briefing_power()
    res["5. own plugin, LaptopSpace on, no laptop up: one Esc (%s)" % p] = p == ["esc"]
    def scripted(after):                                   # LaptopSpace on, the briefing up until the press; then after(n)
        g, p = fake(True, both, True)
        n = [0]
        def plugin_call(path, name, args=()):
            if not p: return (1 << 2) if name == "c47menu_laptop_space" else 1      # before the press: up
            n[0] += 1; return after(n[0], name)
        g.plugin_call = plugin_call; g.advance = lambda secs: None
        return g, p
    def moving(k, name):                                   # laptop_up reads 0, its frames keep counting
        return ((k & 0xff) << 8) | (1 << 2) if name == "c47menu_laptop_space" else 0
    def failing(k, name): raise TimeoutError("remote call stalled")
    def standing(k, name): return (7 << 8) | (1 << 2) if name == "c47menu_laptop_space" else 0
    g, p = scripted(moving); r = g.briefing_power(tries=1)
    res["6. laptop_up 0 but frames moving: not gone (%s, %s)" % (r, p)] = r is False and p == ["sneak"]
    g, p = scripted(failing); r = g.briefing_power(tries=1)
    res["7. calls failing after the press: not gone (%s)" % r] = r is False
    g, p = scripted(standing); r = g.briefing_power(tries=1)
    res["8. laptop_up 0, frames standing: gone (%s)" % r] = r is True
    for k, v in res.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()); print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
