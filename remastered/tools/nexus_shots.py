"""Screenshots for the Nexus page, taken headless from the TEST install (build first).

python nexus_shots.py [NAME ...] [--res 1920x1080]     -> build/nexus/screenshots/<name>.png
Shots (all with the HUD scaling plugin, like a player's install):
  hud            C1_4 street at 1080p, HUD scaled, Silverballer selected
  laptop         C1_1 laptop shop, scaled to the screen
  warning        C1_4 lobby: a guard's in-world "leave" warning (no dialog cutscene)
  smalltalk      C1_2: a door guard's restored small talk
  garrote        C1_4 HQ stairs: fibre-wire kill straight into dragging
  views          C1_4 street: over-the-shoulder view, first person mid-shot (c47menu, V)
  clip_fps       animated first-person clip (walk, turn, look up and fire, look down and fire): webp + gif
  lure           C1_2 front door: a silenced shot into the street, the door guards come over to look
  clip_lure      animated clip of that (classic view, 2x speed): webp + gif
Game files stay local: the screenshots are for the user to pick from, nothing is uploaded.
"""
import os, re, shutil, subprocess, sys, time, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import headless

OUT = os.path.join(C47, "build", "nexus", "screenshots")
RES = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "1920x1080"
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47hud.asi")

MENU_ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")

def plugin_dir():
    d = os.path.join(headless.RUNS, "shots_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    shutil.copy2(ASI, d); open(os.path.join(d, "c47hud.ini"), "w").write("[HUD]\nScale=auto\n")
    shutil.copy2(MENU_ASI, d)                                           # camera views (V), menu keys
    return d

def game(level, cmds=("god 1", "invisible 1"), **kw):
    d = plugin_dir()
    # with sound, Sound.dll brings the ASI loader and the TEST install's own plugins load: don't inject them twice
    plugins = [] if kw.get("sound") else [os.path.join(d, "c47hud.asi"), os.path.join(d, "c47menu.asi")]
    g = headless.Game(level, cmds=list(cmds), res=RES, lock=True, timeout=120, plugins=plugins, **kw)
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

def clip_smalltalk():
    """Animated clip (WebP 640 wide 30 fps + GIF 480 wide 15 fps): 47 walks up to the C1_2 door guard, who makes a remark.
    Lockstep: one shot per game frame, so the pacing is exact whatever the capture speed. Frames are kept in
    build/nexus/clip_smalltalk/ for a real video encode later (no encoder installed here)."""
    from PIL import Image
    def build(path):
        subprocess.run([sys.executable, os.path.join(HERE, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip",
                        "RedDragonMember#door0", "--dist", "350", "--dx", "0", "--dz", "-1", "--out", path],
                       check=True, capture_output=True)
    path, rel = private("C1_HongKong", build)
    fdir = os.path.join(C47, "build", "nexus", "clip_smalltalk"); shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    frames = []
    try:
        g = game(rel, cmds=("god 1",))
        try:
            g.capture_log()
            vk, sc = g.KEYS["forward"]; said_at = None
            g.key_down("forward")
            for f in range(30 * 12):
                if f == 36: g.key_up("forward")                      # 1.2 s of walking
                elif f < 36 and f % 3 == 2: headless.u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
                g.step(1)
                if said_at is None and any("RRSAY" in l for l in g.take_log()): said_at = f
                im = g.shot().convert("RGB")                          # (the log capture's stats line: cropped off)
                im = im.crop((0, 0, im.width, im.height - 32)).resize((960, 524), Image.LANCZOS)
                im.save(os.path.join(fdir, "%04d.png" % f)); frames.append(im)
                if said_at is not None and f > said_at + 30 * 4: break   # 4 s after the remark starts
        finally: done(g)
    finally:
        if os.path.exists(path): os.remove(path)
    start = max(0, (said_at or 0) - 30 * 6) if said_at else 0      # keep the last 6 s before the remark + 4 s after
    sel = frames[start:]
    web = [im.resize((640, 349), Image.LANCZOS) for im in sel]
    web[0].save(os.path.join(OUT, "smalltalk_clip.webp"), save_all=True, append_images=web[1:], duration=33, loop=0, quality=60, method=4)
    small = [im.resize((480, 262), Image.LANCZOS) for im in sel[::2]]
    small[0].save(os.path.join(OUT, "smalltalk_clip.gif"), save_all=True, append_images=small[1:], duration=66, loop=0)
    print("clip: %d frames (remark at frame %s)" % (len(sel), said_at))

def clip_first_person():
    """Animated clip of first person (c47menu, V twice): C1_4 street, Silverballer drawn - walk, turn, look up, fire,
    look down. WebP 640 wide 30 fps + GIF 480 wide 15 fps; frames kept in build/nexus/clip_first_person/."""
    from PIL import Image
    u32 = headless.u32
    fdir = os.path.join(C47, "build", "nexus", "clip_first_person"); shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    frames = []
    g = game("C1_4", cmds=("god 1", "invisible 1", "giveall"))
    try:
        g.advance(1.0); select_item(g, 3); g.advance(1.5)
        g.press("v"); g.advance(1.0); g.press("v"); g.advance(2.0)
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2; centre = (cy << 16) | cx
        vk, sc = g.KEYS["forward"]
        def move(dx, dy): u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xFFFF) << 16) | ((cx + dx) & 0xFFFF))
        # script: (frames, action per frame)
        plan = ([("walk", None)] * 60 + [("turn", (6, 0))] * 30 + [("walk", None)] * 30 + [("look", (0, -5))] * 25
                + [("fire", None)] * 20 + [("idle", None)] * 15 + [("look", (0, 9))] * 25 + [("fire", None)] * 20
                + [("idle", None)] * 20)
        walking = False
        for f, (act, arg) in enumerate(plan):
            if act == "walk":
                if not walking: g.key_down("forward"); walking = True
                elif f % 3 == 2: u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
            elif walking: g.key_up("forward"); walking = False
            if act in ("turn", "look"): move(*arg)
            if act == "fire" and (f == 0 or plan[f - 1][0] != "fire"): u32.PostMessageW(g.hwnd, 0x0201, 1, centre)
            if act != "fire" and f and plan[f - 1][0] == "fire": u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            g.step(1)
            im = shot(g, "_clip_tmp").convert("RGB").resize((960, 540), Image.LANCZOS)
            im.save(os.path.join(fdir, "%04d.png" % f)); frames.append(im)
        os.remove(os.path.join(OUT, "_clip_tmp.png"))
    finally: done(g)
    web = [im.resize((640, 360), Image.LANCZOS) for im in frames]
    web[0].save(os.path.join(OUT, "first_person_clip.webp"), save_all=True, append_images=web[1:], duration=33, loop=0, quality=60, method=4)
    small = [im.resize((480, 270), Image.LANCZOS) for im in frames[::2]]
    small[0].save(os.path.join(OUT, "first_person_clip.gif"), save_all=True, append_images=small[1:], duration=66, loop=0)
    print("clip: %d frames" % len(frames))

def clip_lure():
    """Animated clip of the distraction: C1_2 front door, one silenced shot into the street, then (classic view) the
    two door guards come down to look and go back to their posts. ~20 s of game time sped up 2x: WebP 640 wide +
    GIF 480 wide; frames kept in build/nexus/clip_lure/. Needs sound (the AI hears through Sound.dll)."""
    from PIL import Image
    import test_lure
    fdir = os.path.join(C47, "build", "nexus", "clip_lure"); shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    frames = []
    path, rel = test_lure.build_level()
    try:
        g = game(rel.replace("\\", "/"), cmds=("god 1", "invisible 1", "giveall"), sound=True)
        try:
            g.advance(2)
            guard, fire = test_lure.aim(g)
            g.press("v"); g.advance(1.0)                  # first person -> classic: 47 in view, gun out
            fire()
            for f in range(105):                          # each kept frame = 4 game frames; C1_2 limo cutscene after ~14 s
                g.step(2)
                im = shot(g, "_clip_tmp").convert("RGB").resize((960, 540), Image.LANCZOS)
                im.save(os.path.join(fdir, "%04d.png" % f)); frames.append(im)
            os.remove(os.path.join(OUT, "_clip_tmp.png"))
        finally: done(g)
    finally:
        if os.path.exists(path): os.remove(path)
    web = [im.resize((640, 360), Image.LANCZOS) for im in frames]
    web[0].save(os.path.join(OUT, "lure_clip.webp"), save_all=True, append_images=web[1:], duration=66, loop=0, quality=60, method=4)
    small = [im.resize((480, 270), Image.LANCZOS) for im in frames[::2]]
    small[0].save(os.path.join(OUT, "lure_clip.gif"), save_all=True, append_images=small[1:], duration=133, loop=0)
    print("clip: %d frames" % len(frames))

def shot_views():
    """C1_4 street, Silverballer drawn: over the shoulder (V once) and first person mid-shot (V twice, firing)."""
    g = game("C1_4", cmds=("god 1", "invisible 1", "giveall"))
    try:
        g.advance(1.0)
        select_item(g, 3); g.advance(1.5)
        g.press("v"); g.advance(2.0)
        shot(g, "view_shoulder")
        g.press("v"); g.advance(2.0)
        u32 = headless.u32
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        c = ((r.bottom // 2) << 16) | (r.right // 2)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(6)             # mid-shot: gun raised, muzzle flash
        shot(g, "view_first_person")
        u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(3)
    finally: done(g)

def shot_lure():
    """C1_2 front door (the lure test's copy): one silenced shot into the street ~4 m from the two door guards; they
    come over to look (first person, then the classic view). Needs sound (the AI hears through Sound.dll)."""
    import test_lure
    path, rel = test_lure.build_level()
    try:
        g = game(rel.replace("\\", "/"), cmds=("god 1", "invisible 1", "giveall"), sound=True)
        try:
            g.advance(2)
            guard, fire = test_lure.aim(g)
            fire(); g.advance(0.8)
            g.turn(0, -270); g.step(10)                                  # look up again: the guards on the steps
            g.advance(1.5); shot(g, "lure_first_person")
            g.press("v"); g.advance(1.5); shot(g, "lure_guards_come")    # V from first person = the classic view
        finally: done(g)
    finally:
        if os.path.exists(path): os.remove(path)

SHOTS = {"lure": shot_lure, "hud": shot_hud, "clip": clip_smalltalk, "laptop": shot_laptop, "warning": shot_warning, "smalltalk": shot_smalltalk,
         "garrote": shot_garrote, "views": shot_views, "clip_fps": clip_first_person, "clip_lure": clip_lure}

def main():
    os.makedirs(OUT, exist_ok=True)
    # garrote: works, but the only scripted spot is a cramped stairwell - ask for it by name
    names = [a for a in sys.argv[1:] if not a.startswith("--") and a != RES] or [n for n in SHOTS if n not in ("garrote", "clip", "clip_fps", "clip_lure")]
    for n in names:
        t = time.time(); SHOTS[n](); print("%-14s %.1f s" % (n, time.time() - t))
    for f in os.listdir(OUT):                       # a miss that a retry fixed
        if f.endswith("_MISSED.png") and os.path.exists(os.path.join(OUT, f.replace("_MISSED", ""))): os.remove(os.path.join(OUT, f))
    print("screenshots in", OUT)

if __name__ == "__main__":
    main()
