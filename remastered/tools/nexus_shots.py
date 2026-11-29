"""Screenshots for the Nexus page, taken headless from the TEST install (build first).

python nexus_shots.py [NAME ...] [--res 1920x1080]     -> build/nexus/screenshots/<name>.png
Shots (all with the HUD scaling plugin, like a player's install):
  hud            C1_4 street at 1080p, HUD scaled, Silverballer selected
  laptop         C1_1 laptop shop, scaled to the screen
  warning        C1_4 lobby: a guard's in-world "leave" warning (no dialog cutscene)
  smalltalk      C1_2: a door guard's restored small talk
  garrote        C1_4 HQ stairs: fibre-wire kill straight into dragging
Game files stay local: the screenshots are for the user to pick from, nothing is uploaded.
"""
import os, re, shutil, subprocess, sys, time, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import headless

OUT = os.path.join(C47, "build", "nexus", "screenshots")
RES = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "1920x1080"
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47hud.asi")

def plugin_dir():
    d = os.path.join(headless.RUNS, "shots_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    shutil.copy2(ASI, d); open(os.path.join(d, "c47hud.ini"), "w").write("[HUD]\nScale=auto\n")
    return d

def game(level, cmds=("god 1", "invisible 1"), **kw):
    d = plugin_dir()
    g = headless.Game(level, cmds=list(cmds), res=RES, lock=True, plugins=[os.path.join(d, "c47hud.asi")], timeout=120, **kw)
    g._plugdir = d
    return g

def shot(g, name):
    """Screenshot without the engine's stats line: capture_log() switches the debug options on (float at
    sysinterface+0xa75), which also draws 'PROCESS ... FPS ...' in the corner - off for the frame we keep."""
    import struct
    a = g.sysinterface() + 0xa75; old = g.p.read(a, 4)
    g.p.write(a, bytes(4)); g.step(2)
    try: return g.shot(os.path.join(OUT, name + ".png"))
    finally: g.p.write(a, old)

def done(g):
    try: g.close()
    finally: shutil.rmtree(getattr(g, "_plugdir", ""), ignore_errors=True)

def click(g):
    u32 = headless.u32
    r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    c = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(3)

def select_item(g, presses):
    for _ in range(presses): g.press("pagedown"); g.step(2)
    click(g)

def shot_hud():
    g = game("C1_4", cmds=("god 1", "invisible 1", "giveall"))
    try:
        g.advance(1.0)
        select_item(g, 3)                 # giveall menu: Holster, Loud Silverballer, Silverballer, ...
        g.advance(1.5)
        shot(g, "hud_1080p")
    finally: done(g)

def shot_laptop():
    g = game("C1_HongKong/C1_1_Laptop.zip", cmds=())
    try:
        for _ in range(5): g.press("enter"); g.advance(0.7)     # (skip text) Welcome -> Mission -> Target -> Location -> Equipment
        g.advance(0.5)
        shot(g, "laptop_equipment")
    finally: done(g)

def wait_for(g, pattern, secs, shoot_name, delay=0.4):
    """Advance until a script log line matches, then (after `delay` s) take the shot. Returns the line."""
    for _ in range(int(secs / 0.25)):
        g.advance(0.25)
        for line in g.take_log():
            if re.search(pattern, line):
                g.advance(delay); shot(g, shoot_name); return line
    shot(g, shoot_name + "_MISSED"); return None

def private(chapter, build):
    path, rel = headless.private_level(chapter); build(path); return path, rel.replace("\\", "/")

def shot_warning():
    def build(path):
        subprocess.run([sys.executable, os.path.join(HERE, "re", "place_near_post.py"), "C1_HongKong/C1_4.zip",
                        "AsianBodyguard_YoungLobby4", "--dist", "130", "--dx", "1", "--dz", "0", "--out", path],
                       check=True, capture_output=True)
    path, rel = private("C1_HongKong", build)
    try:
        g = game(rel, cmds=("god 1",))
        try:
            g.capture_log()
            for _ in range(5):
                g.hold("back", 1.0); g.hold("forward", 1.0)
                if wait_for(g, r"RRSAY \S*NoEntrance", 6, "warning_inworld", 0.6): break
        finally: done(g)
    finally:
        if os.path.exists(path): os.remove(path)

def shot_smalltalk():
    def build(path):
        subprocess.run([sys.executable, os.path.join(HERE, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip",
                        "RedDragonMember#door0", "--dist", "350", "--dx", "0", "--dz", "-1", "--out", path],
                       check=True, capture_output=True)
    path, rel = private("C1_HongKong", build)
    try:
        g = game(rel, cmds=("god 1",))
        try:
            g.capture_log(); g.hold("forward", 1.2)
            wait_for(g, r"RRSAY \S*(Provocation|Repel|GoAway)", 20, "smalltalk", 0.6)
        finally: done(g)
    finally:
        if os.path.exists(path): os.remove(path)

def shot_garrote():
    import test_garrote_real as T
    def build(path):
        shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path); T.place_behind(path, 60.0, True)
    path, rel = private("C1_HongKong", build)
    try:
        g = game(rel, cmds=("god 1", "invisible 1", "giveall"))
        u32 = headless.u32
        try:
            g.capture_log(); g.advance(1.0)
            select_item(g, T.WIRE_INDEX)
            r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
            c = ((r.bottom // 2) << 16) | (r.right // 2)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.advance(2.0)
            shot(g, "garrote_strangle")
            g.advance(2.0); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            wait_for(g, r"RRDRAG \d+", 10, "garrote_drag", 1.5)
        finally: done(g)
    finally:
        if os.path.exists(path): os.remove(path)

SHOTS = {"hud": shot_hud, "laptop": shot_laptop, "warning": shot_warning, "smalltalk": shot_smalltalk,
         "garrote": shot_garrote}

def main():
    os.makedirs(OUT, exist_ok=True)
    # garrote: works, but the only scripted spot is a cramped stairwell - ask for it by name
    names = [a for a in sys.argv[1:] if not a.startswith("--") and a != RES] or [n for n in SHOTS if n != "garrote"]
    for n in names:
        t = time.time(); SHOTS[n](); print("%-14s %.1f s" % (n, time.time() - t))
    for f in os.listdir(OUT):                       # a miss that a retry fixed
        if f.endswith("_MISSED.png") and os.path.exists(os.path.join(OUT, f.replace("_MISSED", ""))): os.remove(os.path.join(OUT, f))
    print("screenshots in", OUT)

if __name__ == "__main__":
    main()
