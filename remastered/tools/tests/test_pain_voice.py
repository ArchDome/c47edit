"""Live test: 47's pain grunt STARTS when he is hit, in every mission level (Q36; owner playtest 041: "I'm not hearing
any pain grunts, by the way, from 47" - played C1_4, C2_2, C4_1, hit 33 times per the session log).

test_hero_voice only checks the level DATA (the "Hitman" sound set with Hitman_Pain). This one checks the engine
really starts a sound on a hit.

Engine path (HitmanDlc, static RE 2026-12-22, notes tasks/notes/sw-audio.md):
  - 47's hit handler = hero class vtable (0x0fec9eb4) slot 0x7f8 = 0x0fddf6f0, thiscall(hero, block), ret 4.
    block = [hit info*, 0, shooter ref, weapon ref] (the same block c47menu disarm.rs sends an NPC); hit info +0xc =
    direction, +0x2c = position. Skipped when hero +0x3034 has 0x10000000; the shooter's vfunc 0x324(0x200014) must be 0.
    It takes the damage (weapon vfunc 0x4e0(distance)), sets health, then: health < 1 -> vfunc 0x920 (death), else
    vfunc 0x908("*Pain*").
  - slot 0x908 = 0x0fdf1800, the character PlaySound(pattern), thiscall ret 4: returns 0 when hero +0x301c (47's sound
    set ref, the "Hitman" set) is 0, the sound system is missing (sysi +0x38f5), or no sound of the set matches;
    otherwise the new sound's handle from the geometry's vfunc 0x3b8 (the sound instance the engine starts).
How the test sees it: it replaces slot 0x908 in the (one, class-wide) hero vtable with a logging stub that calls the
original and records (pattern pointer, returned handle, the first 8 pattern bytes) in a 64-entry ring. Every "*Pain*"
call and its handle are printed. Also printed: c47menu_noise_types[13] (Sound.dll's pain records from 47 that reached
an NPC, c47menu [Noise] Enabled=1): information, not judged (it needs a listener with a brain in range).

Per mission level of the test install (one game each, sound=True: the sound system must exist; the harness mutes the
process unless C47_TEST_AUDIBLE=1):
  1. the hit: 47's health topped up to 5000, then his hit handler with the nearest NPC as shooter and a gun group of
     the level as the weapon (a direct call of the slot the engine's ProjectileHit path calls);
  2. pass for the level = a "*Pain*" PlaySound call was logged (the handler only makes it after taking a hit he
     survives) and its handle is non-zero. The health change is printed, not judged: a shooter beyond the gun's
     FarRange does 0.1 damage, which rounds to 0.
Plus one REAL fight (C1_2, test_disarm's copy: 47 6 m from the door guard, seen, armed with the Uzi, no god mode,
health topped up every 0.25 s for up to 20 s): at least one health drop from a guard's bullet, and every hit's
"*Pain*" call returns a handle (at most one in four may come back 0, e.g. a second grunt while one plays).
Pass = every level passes and the real fight passes.
--level C1_4 [--level C2_2 ...]: only those levels (and no real fight unless C1_2 is one of them).  --no-fight: skip it.
--stock (= MUTATE const STOCK): only the clean install's C1_4 (no "Hitman" set: 47 mute when hit) -> expected FAIL.
exit 0 = pass
"""
import glob, math, os, shutil, struct, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import numpy as np

STOCK = "--stock" in sys.argv     # the clean install's C1_4 only (no Hitman set): expected FAIL
MUTATE = [("const", "STOCK", True)]
RUN_ALONE = False
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
PLUG = os.path.join(TOOLS, "test-results", "pain_voice_plugin")
HERO_VT = 0x0fec9eb4; SLOT_HIT = 0x7f8; SLOT_PLAY = 0x908
HIT_FN = 0x0fddf6f0; PLAY_FN = 0x0fdf1800
WEAPON_GROUP_VT = 0x0fec827c      # ZITEMGROUPWEAPON (disarm.rs c47menu_disarm_gunref), gun type at +0xd9 (1..4)
PREF = 0x0fcc0000
SKIP = ("_Laptop", "_Pre", "LapTop", "Elevators", "The_End")
RING = 64

def levels():
    want = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--level" and i + 1 < len(sys.argv)]
    out = []
    for z in sorted(glob.glob(os.path.join(headless.GAME, "C*", "C*_*.zip"))):
        b = os.path.basename(z)[:-4]
        if any(k in b for k in SKIP) or (want and b not in want): continue
        out.append((b, os.path.relpath(z, headless.GAME).replace("\\", "/")))
    return out

def stock_level():
    src = glob.glob(os.path.join(FRESH, "C*", "C1_4.zip"))[0]
    path, rel = headless.cached_level("C1_HongKong", lambda p: shutil.copy2(src, p), key=("pain_voice_stock",), depends=[src])
    return [("C1_4 (clean)", rel.replace("\\", "/"))]

def plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi"), os.path.join(PLUG, "c47menu.asi"))
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f:
        f.write(headless.ini_set(base, "Noise", {"Enabled": "1"}))
    return os.path.join(PLUG, "c47menu.asi")

class PainHook:
    """Slot 0x908 of the hero vtable -> a stub logging (pattern*, handle, pattern[0:8]) per call."""
    def __init__(self, g):
        self.g = g; dlc = g.p.modules()["hitmandlc.dlc"]; rb = lambda a: a - PREF + dlc
        self.slot = rb(HERO_VT) + SLOT_PLAY
        cur = g.p.u32(self.slot)
        if cur != rb(PLAY_FN): raise RuntimeError("hero slot 0x908 = %#x, not PlaySound %#x" % (cur, rb(PLAY_FN)))
        self.hit_fn = g.p.u32(rb(HERO_VT) + SLOT_HIT)
        if self.hit_fn != rb(HIT_FN): raise RuntimeError("hero slot 0x7f8 = %#x, not the hit handler" % self.hit_fn)
        self.orig = g.remote.alloc(struct.pack("<I", cur))
        self.cnt = g.remote.alloc(bytes(4)); self.buf = g.remote.alloc(bytes(16 * RING))
        P = lambda v: struct.pack("<I", v)
        code = (b"\x8b\x54\x24\x04" b"\x52" b"\x52"                 # mov edx,[esp+4]; push edx (keep); push edx (arg)
                b"\xff\x15" + P(self.orig) +                         # call [orig]   (ret 4 pops the arg; eax = handle)
                b"\x5a" b"\x51" b"\x53"                              # pop edx; push ecx; push ebx
                b"\x8b\x0d" + P(self.cnt) +                          # mov ecx,[cnt]
                b"\xff\x05" + P(self.cnt) +                          # inc dword [cnt]
                b"\x83\xe1" + bytes([RING - 1]) +                    # and ecx,63
                b"\xc1\xe1\x04" b"\x81\xc1" + P(self.buf) +          # shl ecx,4; add ecx,buf
                b"\x89\x11" b"\x89\x41\x04"                          # mov [ecx],edx; mov [ecx+4],eax
                b"\x85\xd2" b"\x74\x0b"                              # test edx,edx; jz +11
                b"\x8b\x1a" b"\x89\x59\x08" b"\x8b\x5a\x04" b"\x89\x59\x0c"   # pattern bytes 0..7
                b"\x5b" b"\x59" b"\xc2\x04\x00")                     # pop ebx; pop ecx; ret 4
        self.stub = g.remote.alloc(code)
        g.p.write(self.slot, P(self.stub))
        if g.p.u32(self.slot) != self.stub: raise RuntimeError("could not write the hero vtable")
        self.seen = 0
    def take(self):
        """New calls since the last take: [(pattern text, handle)]."""
        n = self.g.p.u32(self.cnt); out = []
        for k in range(max(self.seen, n - RING), n):
            p, h, a, b = struct.unpack("<4I", self.g.p.read(self.buf + 16 * (k % RING), 16))
            out.append((struct.pack("<2I", a, b).split(b"\0")[0].decode("latin-1", "replace"), h))
        self.seen = n; return out

def ref_of(g, obj):
    r = g.p.u32(obj - 4)
    return r if r and g.obj(r) == obj else 0

def gun_group(g):
    """A gun weapon group's ref in the level (the 'weapon' of the hit)."""
    vt = g.p.modules()["hitmandlc.dlc"] + WEAPON_GROUP_VT - PREF
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and 1 <= g.p.read(p + 0xd9, 1)[0] <= 4:
                r = ref_of(g, p)
                if r: return r, p
        except OSError: pass
    return 0, 0

def health(g): return struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]

def noise_pain(g, asi):
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    b = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_noise_types\x00")))
    return g.p.u32(b + 13 * 4) if b else -1

def direct_hit(name, rel, asi):
    """One game: 47's hit handler called once with an NPC's gun. Returns (ok, text)."""
    g = headless.Game(rel, lock=True, timeout=200, cmds=[], plugins=[asi], sound=True)
    try:
        g.advance(2); g.press("esc"); g.advance(2)
        hook = PainHook(g); h = g.hero(); hp = np.array(g.hero_pos())
        npcs = sorted(((np.linalg.norm(np.array(g.char_pos(t)) - hp), t) for t in g.characters()), key=lambda x: x[0])
        shooter = 0; sdist = 0
        for d, t in npcs:
            geom = g.p.u32(t + 0x44); r = ref_of(g, geom) if geom else 0
            if r: shooter, sdist, spos = r, d, np.array(g.char_pos(t)); break
        wref, wobj = gun_group(g)
        if not shooter or not wref: return False, "no shooter (%#x) or gun group (%#x)" % (shooter, wref)
        g.p.write(h + 0x3024, struct.pack("<2i", 5000, 0))          # health 5000, no armour: the hit must not kill
        flags = g.p.u32(h + 0x3034)
        d = hp - spos; d[1] = 0; d = d / max(1.0, np.linalg.norm(d))
        hi = bytearray(128)
        struct.pack_into("<3f", hi, 0xc, *d); struct.pack_into("<3f", hi, 0x2c, hp[0], hp[1] + 130.0, hp[2])
        hia = g.remote.alloc(bytes(hi))
        blk = g.remote.alloc(struct.pack("<8I", hia, 0, shooter, wref, 0, 0, 0, 0))
        hook.take(); n0 = noise_pain(g, asi)
        g.remote.call(hook.hit_fn, (blk,), this=h)
        after = health(g)
        g.advance(0.5); calls = hook.take(); n1 = noise_pain(g, asi)
        pains = [(s, hd) for s, hd in calls if "Pain" in s]
        ok = bool(pains) and all(hd != 0 for s, hd in pains)     # the call itself = the handler took the hit (health: info;
                                                                  # a shooter beyond the gun's FarRange does 0.1 damage -> 0)
        txt = ("shooter %.0f cm, gun group %#x, flags %#x; health 5000 -> %d; PlaySound calls %s; pain records from 47 %d -> %d"
               % (sdist, wobj, flags, after, ["%s=%#x" % c for c in calls], n0, n1))
        return ok, txt
    finally:
        g.close()

def real_fight(asi):
    """C1_2 (test_disarm's copy, 47 6 m from the door guard): guards shoot a seen, armed 47. Returns (ok, text)."""
    import test_disarm as D
    path, rel = D.build_level(False)
    g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=200, cmds=["giveall"], plugins=[asi], sound=True)
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        headless.Game.KEYS.setdefault("three", (0x33, 0x04))
        g.press("three")
        for _ in range(60): g.step(1)
        g.advance(1.0)
        headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
        headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(1.0)
        hook = PainHook(g); h = g.hero(); hp = np.array(g.hero_pos())
        held = g.p.u32(h + 0x4c)
        # C1_2's gangs don't open fire on a seen, armed 47 by themselves (first run: 0 hits in 20 s); as test_disarm:
        # the nearest guard is shot once with a gun (the engine's ProjectileHit to his TLO, c47menu_disarm_test_hit;
        # his body-part damage factors 0.01 so he lives), then he and his group fight back
        guard = min((t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - hp) > 100),
                    key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - hp))
        for k in range(6): g.p.write(guard + 0x1fa + 4 * k, struct.pack("<f", 0.01))
        call = lambda e, a=(): g.plugin_call(asi, e, a)
        provoke = lambda: call("c47menu_disarm_test_hit", (guard, call("c47menu_disarm_gunref", (guard,)), 0))
        print("  real fight: 47 holds %#x; guard %.0f cm away; provoke -> %#x"
              % (held, np.linalg.norm(np.array(g.char_pos(guard)) - hp), provoke()), flush=True)
        g.p.write(h + 0x3024, struct.pack("<2i", 5000, 0)); hook.take(); n0 = noise_pain(g, asi)
        hits = 0; pains = []; t = 0.0
        while t < 30.0 and (hits < 4 or len(pains) < hits):
            g.advance(0.25); t += 0.25
            if hits == 0 and abs(t % 6.0) < 0.01: provoke()          # again every 6 s while nobody has hit 47
            v = health(g)
            if v < 5000: hits += 1; g.p.write(h + 0x3024, struct.pack("<2i", 5000, 0))
            pains += [(s, hd) for s, hd in hook.take() if "Pain" in s]
            if not g.alive(): break
        n1 = noise_pain(g, asi)
        zero = sum(1 for s, hd in pains if hd == 0)
        ok = hits >= 1 and len(pains) >= 1 and zero * 4 <= len(pains)
        return ok, ("%.1f s: %d health drops (0.25 s ticks), %d '*Pain*' calls, %d with handle 0 (%s); pain records from 47 %d -> %d"
                    % (t, hits, len(pains), zero, ["%#x" % hd for s, hd in pains][:12], n0, n1))
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass

def main():
    asi = plugin()
    todo = stock_level() if STOCK else levels()
    res = {}
    for name, rel in todo:
        try: ok, txt = direct_hit(name, rel, asi)
        except Exception as e: ok, txt = False, "ERROR %r" % e
        res[name] = ok
        print("  %-14s %s %s" % (name, "ok  " if ok else "FAIL", txt), flush=True)
    fight = not STOCK and "--no-fight" not in sys.argv and any(n == "C1_2" for n, r in todo)
    if fight:
        try: ok, txt = real_fight(asi)
        except Exception as e: ok, txt = False, "ERROR %r" % e
        res["real fight C1_2"] = ok
        print("  %-14s %s %s" % ("real fight", "ok  " if ok else "FAIL", txt), flush=True)
    n_ok = sum(res.values())
    ok = bool(res) and all(res.values()) and (STOCK or len(todo) >= (1 if "--level" in sys.argv else 11))
    print("%d/%d passed" % (n_ok, len(res)))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
