"""Q42 probe (tasks/notes/q42-sneak-nan.md): 47's Std_Pose (+0xae1) and sneak idle (+0x1001) slots dumped, then run 1 s
(W + run), let go and press Space in the same frame; 47's position for 10 frames.
python scratch/q42_sneak_slide.py [--menu] [Sec:Key=Val ...]
  --menu        reach C1_3 the play-through bot's way (re/walklib.start_game: menus + briefing laptop) - the leftover bytes in
                the sneak idle slot are then large and the old StayDown copy turns x / z into NaN on the 2nd frame; without
                it the level loads straight (DefaultScene) and the bytes are tiny (the slide only stops short)
  Sec:Key=Val   c47turn.ini lines for this run, e.g. Turn:StayDownSlot=0 (the old whole-slot copy)
Hidden desktop, muted, lockstep (headless.py); plugins: this checkout's mod/assets/plugins c47turn + c47menu."""
import math, os, shutil, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path[:0] = [os.path.join(TOOLS, "re"), os.path.join(os.path.dirname(C47), "mind palace", "tools"),
                r"J:\GameDev\mind palace\tools"]
os.environ.setdefault("C47_LOW_PRIO", "1")
MENU = "--menu" in sys.argv
OVR = [a for a in sys.argv[1:] if ":" in a and "=" in a]
d = tempfile.mkdtemp(prefix="q42_", dir=os.path.join(TOOLS, "test-results"))
for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(C47, "mod", "assets", "plugins", n), d)
if OVR:
    secs = {}
    for o in OVR:
        sk, v = o.split("=", 1); s, k = sk.split(":"); secs.setdefault(s, []).append("%s=%s" % (k, v))
    with open(os.path.join(d, "c47turn.ini"), "w") as f:
        for s, ls in secs.items(): f.write("[%s]\n%s\n" % (s, "\n".join(ls)))
os.environ["C47_WALK_ASI"] = os.path.join(d, "c47menu.asi")
import headless
try:
    if MENU:
        import walklib
        g, _ = walklib.start_game("C1_3")
    else:
        g = headless.Game("C1_HongKong/C1_3.zip", lock=True, cmds=["god 1", "invisible 1"],
                          plugins=[os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")])
        g.advance(2); g.press("esc"); g.advance(1)
    try:
        h = g.hero()
        for name, off in (("Std_Pose +0xae1", 0xae1), ("sneak idle +0x1001", 0x1001)):
            b = g.p.read(h + off, 0xa4)
            print("%-18s %-14s speed +1c %.4g, frames +24 %d, step lengths +34 / +3c %.4g / %.4g" % (
                name, g.p.cstr(g.p.u32(h + off), 20), struct.unpack("<d", b[0x1c:0x24])[0], struct.unpack("<I", b[0x24:0x28])[0],
                struct.unpack("<d", b[0x34:0x3c])[0], struct.unpack("<d", b[0x3c:0x44])[0]))
        g.key_down("run"); g.key_down("forward")
        for i in range(30):
            g.step(1)
            if i % 3 == 2:
                for k in ("forward", "run"):
                    vk, sc = g.KEYS[k]; headless.u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
        g.key_up("forward"); g.key_up("run"); g.key_down("sneak")
        bad = None
        for f in range(10):
            if f == 5: g.key_up("sneak")
            g.step(1)
            q = g.obj_pos(h); slot = g.p.u32(h + 0x945)
            if bad is None and not all(map(math.isfinite, q)): bad = f
            print("   frame %d: 47 (%.1f %.1f %.1f) state %x, slot +%x %s" % (f, q[0], q[1], q[2], g.p.u32(h + 0x3034),
                  slot - h if h <= slot < h + 0x4000 else 0, g.p.cstr(g.p.u32(slot), 20) if slot > 0x10000 else "-"))
        print("%s, %s: NaN %s" % ("menus" if MENU else "DefaultScene", " ".join(OVR) or "shipped defaults",
                                  "from frame %d" % bad if bad is not None else "none"))
    finally:
        g.close()
finally:
    shutil.rmtree(d, ignore_errors=True)
