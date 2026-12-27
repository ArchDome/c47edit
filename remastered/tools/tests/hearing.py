"""Hearing for tests: a game with Sound.dll (muted by the harness), and the proof that the guards in it really hear.

headless.Game starts without Sound.dll by default. Then the AI hears nothing at all: no footstep, shot or impact ever
reaches a guard, and "nobody noticed" passes for the wrong reason (tasks/notes/hear-tests.md). In a test:

    import hearing as EAR
    g = headless.Game(..., plugins=[asi], **EAR.on([asi]))      # nothing without --sound; on([asi], True) = sound by default
    EAR.listen(g)                                               # counts what the game hands to its characters
    ...
    g.close()                                                   # (listen() judges the hearing just before the game ends)
    ok = ... and EAR.ok()                                       # False if a game was deaf; True when sound was not asked for

--sound needs ea205333 (branch sound-names: headless.py gives each game its own stream events). Without it two games with
sound, the owner's included, take each other's streams or crash at sound.dll+0x764a: on() refuses (tasks/notes/sound-names.md).

--sound turns it on; --nosound gives the old deaf run of a test that has it on by default. Without sound nothing here
touches the game: the old run stays the same run.

The ASI loader comes with Sound.dll (dsound.dll) and would load every plugin of the install. on() leaves out all of
them, so the sound run has the same plugins as the deaf one (headless.SKIP_SCRIPTS).

What is counted: HitmanDlc's sound dispatcher (0xfdfd8e0) goes through the sounds near one character and sends him
Msg_Sound for each that passes its rules. The counter sits right before that send (0xfdfda44), after the stock rules
and after noise.rs' own ([Noise] Enabled=1, a few bytes further up), so it is what a character is really told, whatever
the plugin's ini says. seen["all"][t] / seen["47"][t]: sounds of type t from anyone / from 47.
A game passes when Sound.dll is loaded and at least one sound was sent. If none came by itself, 47 runs a few steps
beside somebody at the very end, after everything the test judges.
"""
import glob, math, os, struct, sys

NAMES = {1: "shot", 2: "gun empty", 3: "pain", 4: "footstep", 5: "door", 6: "impact", 7: "die", 8: "strangled", 9: "silent shot"}
BASE = 0x0fcc0000
SITE = 0x0fdfda44 - BASE       # mov ecx,[g_pSysInterface]; mov edx,[ecx]; mov ecx,[edx+0x38fd]  (esi = record, edi = who made it)
TAIL = bytes.fromhex("8b118b8afd380000")
N = 16
RESULTS = []                   # (what, good) per game with sound
_want = False

def on(plugins=(), default=False):
    """Keyword arguments for headless.Game."""
    global _want
    _want = ("--sound" in sys.argv or default) and "--nosound" not in sys.argv
    if not _want: return {}
    import headless
    if not hasattr(headless, "stream_name_patches"): sys.exit("--sound needs ea205333 (sound-names): games with sound crash each other without it")
    own = {os.path.normcase(os.path.abspath(p)) for p in plugins}
    for p in glob.glob(os.path.join(headless.GAME, "scripts", "*.asi")):
        if os.path.normcase(os.path.abspath(p)) not in own: headless.SKIP_SCRIPTS.add(os.path.basename(p).lower())
    return {"sound": True}

def stub(at, orig, counts, hero_vt):
    """The code at `at`: count the record in esi, run the six bytes it replaced. Only ecx, edx and flags are used (the game
    loads ecx and edx right after)."""
    tail = orig                                                            # mov ecx,[abs32]: position independent
    mine = b"\x81\x3f" + struct.pack("<I", hero_vt)                        # cmp dword [edi], 47's class
    mine += b"\x75\x07" + b"\xff\x04\x8d" + struct.pack("<I", counts + 4 * N)   # jne +7; inc dword [ecx*4 + counts of 47]
    head = b"\x8b\x4e\x0c" + b"\x83\xf9" + bytes([N - 1])                  # mov ecx,[esi+0xc]; cmp ecx,15
    count = b"\xff\x04\x8d" + struct.pack("<I", counts) + b"\x85\xff" + b"\x74" + bytes([len(mine)])   # inc; test edi,edi; jz
    return head + b"\x77" + bytes([len(count) + len(mine)]) + count + mine + tail

def listen(g):
    """Count the sounds sent to characters in this game, and judge them when it is closed. Never raises."""
    if not _want: return g
    st = g._ears = {"why": "", "at": 0, "jump": b"", "counts": 0, "done": False}
    try:
        mods = g.p.modules()
        if "sound.dll" not in mods: st["why"] = "Sound.dll is not loaded"
        else:
            dlc = mods["hitmandlc.dlc"]; at = dlc + SITE; orig = g.p.read(at, 6)
            if orig[:2] != b"\x8b\x0d" or g.p.read(at + 6, len(TAIL)) != TAIL: st["why"] = "unknown bytes at the sound dispatcher"
            else:
                counts = g.remote.alloc(bytes(8 * N))
                code = stub(0, orig, counts, dlc + g.HERO_VTABLE)
                mem = g.remote.alloc(code + b"\xe9" + bytes(4))
                g.p.write(mem + len(code) + 1, struct.pack("<i", at + 6 - (mem + len(code) + 5)))
                jump = b"\xe9" + struct.pack("<i", mem - (at + 5)) + b"\x90"
                g.patch_memory(at, jump); st.update(at=at, jump=jump, counts=counts)
    except Exception as e: st["why"] = "no counter: %r" % e
    close = g.close
    def judged_close(*a, **kw):
        if not st["done"]:
            st["done"] = True
            try: _judge(g, st, sys.exc_info()[0] is not None)
            except Exception as e: _result(False, "not judged: %r" % e)
        return close(*a, **kw)
    g.close = judged_close
    return g

def seen(g):
    """{"all": [16 counts by type], "47": [...]} since listen()."""
    st = getattr(g, "_ears", None)
    if not st or not st["counts"]: return {"all": [0] * N, "47": [0] * N}
    v = struct.unpack("<%dI" % (2 * N), g.p.read(st["counts"], 8 * N))
    return {"all": list(v[:N]), "47": list(v[N:])}

def wanted(): return _want

def told(g):
    """Was a character told any sound yet? If not, 47 makes one (make_noise). Always True without sound."""
    if not _want: return True
    if not sum(seen(g)["all"]): make_noise(g)
    return sum(seen(g)["all"]) > 0

def text(s):
    out = ["%s %d (47: %d)" % (NAMES.get(t, "type %d" % t), s["all"][t], s["47"][t]) for t in range(N) if s["all"][t]]
    return ", ".join(out) or "nothing"

def make_noise(g):
    """47 runs a few steps beside the nearest characters until one of them is told a sound of his. True = told."""
    if not getattr(g, "_ears", {}).get("counts"): return False
    n0 = sum(seen(g)["47"]); g._hero = 0; hero = g.hero(); h = g.hero_pos(); near = []
    for t in g.characters():
        try: c = g.char_pos(t)
        except OSError: continue
        d = math.dist(c, h)
        if d > 50: near.append((d, c))
    m = g.p.read(hero + 0x8c4, 36)
    near = [c for _, c in sorted(near)[:6]]
    for k in range(12 if near else 0):                       # few people (C0_1 has hardly any): the same ones again, from another side
        c = near[k % len(near)]; a = (k + k // len(near)) * math.pi / 2; pos = (c[0] + 200 * math.cos(a), c[1] + 5, c[2] + 200 * math.sin(a))
        g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=hero)
        g.advance(0.5)
        g.key_down("run")
        try: g.hold("forward", 1.0)
        finally: g.key_up("run")
        g.advance(0.3)
        if sum(seen(g)["47"]) > n0: return True
    return False

def _result(good, what):
    RESULTS.append((what, good)); print("hearing: %s   %s" % (what, "ok" if good else "<- FAIL"))

def _judge(g, st, failing):
    if st["why"]: _result(False, st["why"]); return
    if not g.alive(): _result(False, "the game is gone, the counts with it"); return
    s = seen(g); own = " in the test itself"
    if g.p.read(st["at"], 6) != st["jump"]: _result(False, "the counter was overwritten"); return
    if not sum(s["all"]) and not failing:                    # nobody made a sound near anybody: prove it with 47's own steps
        told(g); s = seen(g); own = " only when 47 ran beside someone at the end"
    _result(sum(s["all"]) > 0, "sounds the characters were told%s: %s" % (own if sum(s["all"]) else "", text(s)))

def ok():
    """The verdict's part: True without sound; with it every game must have been heard in, and there must be one."""
    return not _want or (bool(RESULTS) and all(good for _, good in RESULTS))
