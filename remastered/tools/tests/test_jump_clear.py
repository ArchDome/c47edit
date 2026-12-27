"""Automated headless test: a Jump key cleared on the game's key list can be bound again (c47menu jump.rs jp_init;
review of the jump-key merge 27d7e6f0: clearing Jump wrote JumpKey=0 and Hitman.cfg RRJump SCode 511, the next start
saw JumpKey 0 as "feature off", left the stub out, and the Jump row was gone for good).

A private c47menu.ini ([Menu] NativeKeys=1, JumpKey default = Left Alt) next to a copy of c47menu.asi; the test install's
Hitman.cfg gets RRJump = Left Alt for the run (the exact file is put back after).
1. Start 1 (front end): Options > Mouse & Keyboard, the mod's arrows walk the game's key list to Jump (RRJump), Enter,
   Backspace, Ok. If the stock capture does not take Backspace as "none", the cleared state is written directly
   (ini JumpKey=0, Hitman.cfg RRJump SCode 511 = what clearing writes) and the test says so.
2. Start 2 (front end, that ini + Hitman.cfg): the jump stub is installed (c47menu_jump[0] = 1), the plugin lists
   RRJump with no key, the game's key list has a Jump row. Walk to it, Enter, K, Ok: the plugin's Jump key is K,
   c47menu.ini JumpKey=75, Hitman.cfg RRJump SCode 37.
3. Start 3 (C1_2, god mode, that ini + Hitman.cfg): K makes 47 jump (rise >= 100 cm, lands, c47menu_jump[2] + 1).
MUTATE: const MENU_ASI 'nofix' = tools/test-results/jump_clear/nofix/c47menu.asi, a build of jp_init without the fix
(the old `if k != 0`): red at 2 (no stub, no row).   exit 0 = pass
"""
import contextlib, os, re, sys, shutil, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem
import gfx_common as G
from pe_util import Bin

RUN_ALONE = True
MUTATE = [("const", "MENU_ASI", "nofix")]
MENU_ASI = ""                                            # "" = the built c47menu.asi; "nofix" = the pre-fix build (above)
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "jump_clear_plugin")
KEYS_SCREEN = (207, 250)
PREF = 0x0fcc0000
VT_PAGE = 0x0feb5aac                                     # HitmanDlc StateConfigControls (native_keys.rs)
JUMP_MIN_CM = 100
headless.Game.KEYS.setdefault("k", (0x4b, 37))

def ini_sections(path):
    secs, cur = {}, None
    for l in open(path, encoding="latin-1"):
        l = l.strip()
        if l.startswith("[") and l.endswith("]"): cur = secs.setdefault(l[1:-1], {})
        elif "=" in l and cur is not None: k, v = l.split("=", 1); cur[k] = v
    return secs

def cfg_codes(path, action):
    t = open(path, encoding="latin-1").read()
    return [int(x) for x in re.findall(r'<Mapping Action="%s">\s*<Key SCode="(\d+)"' % action, t)]

def write_cleared(ini, cfg):
    """The state clearing leaves: [Menu] JumpKey=0, Hitman.cfg RRJump = 511 (none)."""
    t = open(ini, encoding="latin-1").read()
    t = re.sub(r"(?m)^JumpKey=.*$", "JumpKey=0", t) if re.search(r"(?m)^JumpKey=", t) else t.replace("[Menu]\n", "[Menu]\nJumpKey=0\n", 1)
    open(ini, "w", encoding="latin-1").write(t)
    c = open(cfg, "rb").read().decode("latin-1")
    c = re.sub(r'(<Mapping Action="RRJump">\s*<Key SCode=")\d+(")', r"\g<1>511\2", c, count=1)
    open(cfg, "wb").write(c.encode("latin-1"))

class Front:
    """A front-end start with the private plugin: the helpers test_native_keys_clear uses."""
    def __init__(self, asi):
        self.asi = asi
        self.g = g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[asi])
        self.p = g.p
        self.dlc = self.p.modules()["hitmandlc.dlc"]
        self.buf = g.remote.alloc(b"\0" * 4096)
        b = Bin(asi); self.jd = self.p.modules()["c47menu.asi"] - b.base + b.exports["c47menu_jump"]
    def jdbg(self): return struct.unpack("<8I", self.p.read(self.jd, 32))
    def opt(self): return self.g.plugin_call(self.asi, "c47menu_options")
    def nk(self):
        n = self.g.plugin_call(self.asi, "c47menu_native_keys", (self.buf, 4096))
        if n & 0xffff == 0: return n, {}
        rows = dict(l.split("=", 1) for l in self.p.read(self.buf, 4096).split(b"\0")[0].decode().split("\n") if "=" in l)
        return n, {k: int(v) for k, v in rows.items()}
    def find_page(self):
        p = self.p; pat = np.uint32(self.dlc + VT_PAGE - PREF); found = []
        for base, size, typ in mem.regions(p):
            if typ != 0x20000 or size > 64 << 20: continue
            try: raw = np.frombuffer(p.read(base, size), dtype="<u4")
            except OSError: continue
            for i in np.nonzero(raw == pat)[0]:
                o = base + 4 * int(i)
                try:
                    if 0 < p.u32(o + 0x48) and p.u32(o + 8): found.append(o)
                except OSError: pass
        return found[-1] if found else None
    def row_names(self, pg, n):
        arr = self.p.u32(pg + 0x48)
        return [self.p.read(self.p.u32(arr + 16 * i), 40).split(b"\0")[0].decode("latin-1") for i in range(n)]
    def key_text(self, pg, i):
        t = self.p.u32(self.p.u32(pg + 0x48) + 16 * i + 4)
        return self.p.read(self.p.u32(t + 0x10b), 40).split(b"\0")[0].decode("latin-1") if t else ""
    def nav(self): return self.g.plugin_call(self.asi, "c47menu_nk_nav", (self.buf,)) & 0xffff
    def walk_to(self, j, total):
        g = self.g; g.press("arrowdown"); g.advance(0.3)
        for _ in range(total + 12):
            t = self.nav()
            if t == j: return True
            g.press("arrowdown" if t >= 0x1000 or t < j else "arrowup"); g.advance(0.15)
        return self.nav() == j
    def open_keys_screen(self):
        g = self.g
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*KEYS_SCREEN); g.advance(1.5)
            if G.wait_opt(self.opt, 3): return True
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        return False
    def capture(self, action, key):
        """Walk the game's key list to `action`, Enter, press `key`, Ok. (walked, capture armed, row text) or None."""
        if not self.open_keys_screen(): print("   keys screen did not open"); return None
        pg = self.find_page()
        if not pg: print("   no stock key page"); return None
        total = self.g.plugin_call(self.asi, "c47menu_native_keys", (0, 0)) & 0xffff
        names = self.row_names(pg, total)
        if action not in names: print("   %s not on the key list (%d rows)" % (action, total)); return None
        j = names.index(action)
        ok = self.walk_to(j, total)
        self.g.press("enter"); self.g.advance(0.5)
        armed = self.p.read(pg + 0x47, 1)[0]
        self.g.press(key); self.g.advance(0.5)
        txt = self.key_text(pg, j)
        self.g.menu_click(*G.OK); self.g.advance(1.5)
        return ok, armed, txt

def main():
    os.makedirs(PLUG, exist_ok=True)
    src_asi = os.path.join(OUT, "jump_clear", MENU_ASI, "c47menu.asi") if MENU_ASI else os.path.join(G.PLUGINS, "c47menu.asi")
    print("c47menu.asi:", src_asi)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(src_asi, asi)
    ini = os.path.join(PLUG, "c47menu.ini")
    open(ini, "w").write("[Menu]\nNativeKeys=1\nKeyPresets=1\n")
    cfg = os.path.join(headless.GAME, "Hitman.cfg")
    res = {}
    keys = contextlib.ExitStack()
    keys.enter_context(headless.cfg_keys({"RRJump": 0xa4}))
    try:
        # 1. clear Jump on the game's key list
        f = Front(asi)
        try:
            G.boot(f.g)
            _, nk1 = f.nk()
            print("start 1: stub %d, plugin RRJump %r" % (f.jdbg()[0], nk1.get("RRJump")))
            got = f.capture("RRJump", "backspace")
            _, nk1b = f.nk()
            print("   Backspace on Jump: %s; plugin RRJump %r" % (got, nk1b.get("RRJump")))
        finally:
            f.g.close()
        jk, cf = ini_sections(ini).get("Menu", {}).get("JumpKey"), cfg_codes(cfg, "RRJump")
        stock_clear = jk == "0" and cf == [511]
        print("after start 1: ini JumpKey=%s, Hitman.cfg RRJump %s -> %s" % (jk, cf,
              "cleared on the key list" if stock_clear else "the key list did not clear it: writing the cleared state"))
        if not stock_clear: write_cleared(ini, cfg)
        jk, cf = ini_sections(ini).get("Menu", {}).get("JumpKey"), cfg_codes(cfg, "RRJump")
        res["cleared state (JumpKey=0, RRJump 511)"] = jk == "0" and cf == [511]
        # 2. relaunch: the row is there; bind K
        f = Front(asi)
        try:
            G.boot(f.g)
            d2, (_, nk2) = f.jdbg(), f.nk()
            print("start 2: jump dbg %s, plugin RRJump %r" % (d2, nk2.get("RRJump")))
            res["relaunch: stub installed"] = d2[0] == 1
            res["relaunch: Jump row listed, no key"] = nk2.get("RRJump") == 0
            got = f.capture("RRJump", "k")
            _, nk2b = f.nk()
            jk2, cf2 = ini_sections(ini).get("Menu", {}).get("JumpKey"), cfg_codes(cfg, "RRJump")
            print("   K on Jump: %s; plugin RRJump %r, ini JumpKey=%s, Hitman.cfg RRJump %s" % (got, nk2b.get("RRJump"), jk2, cf2))
            res["rebound on the key list (row text K)"] = bool(got) and got[0] and got[1] == 1 and got[2] == "K"
            res["plugin, ini and Hitman.cfg say K"] = nk2b.get("RRJump") == 0x4b and jk2 == "75" and cf2 == [37]
            res["alive 2"] = f.g.alive()
        finally:
            f.g.close()
        # 3. in a level, K jumps
        if res.get("plugin, ini and Hitman.cfg say K"):
            g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
            try:
                g.advance(2); g.press("esc"); g.advance(1)
                b = Bin(asi); jd = g.p.modules()["c47menu.asi"] - b.base + b.exports["c47menu_jump"]
                def jdbg(): return struct.unpack("<8I", g.p.read(jd, 32))
                h = g.hero
                def y(): return struct.unpack("<f", g.p.read(h() + 0x8ec, 4))[0]
                def hp(): return struct.unpack("<i", g.p.read(h() + 0x3024, 4))[0]
                y0, hp0, d0 = y(), hp(), jdbg()
                g.key_down("k"); ys = []
                for i in range(75):
                    g.step(1); ys.append(y())
                    if i == 4: g.key_up("k")
                d1 = jdbg(); rise = max(ys) - y0
                print("start 3: K -> peak +%.1f cm, end %.1f (from %.1f), hp %d -> %d; jump dbg %s -> %s" % (
                    rise, ys[-1], y0, hp0, hp(), d0, d1))
                res["K jumps in a level"] = rise >= JUMP_MIN_CM and d1[2] == d0[2] + 1
                res["lands, unhurt"] = abs(ys[-1] - y0) < 10 and hp() == hp0
            finally:
                g.close()
    except Exception as e:
        print("error:", e); res["ran"] = False
    finally:
        keys.close()
    for k, v in res.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = len(res) >= 8 and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
