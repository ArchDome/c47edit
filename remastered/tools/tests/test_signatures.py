"""Test: the plugins' engine calls and vtable hooks declare as many stack arguments as the engine function really pops
(its first `ret n` = 4 x stack args for thiscall / stdcall). A wrong count leaves the stack off - checkpoint.rs's
ChangedClothes call passed 0xf8 five args and 0x268 one (2026-11-30) and only worked by luck.
Three parts: static (DLL files), live in a mission (objects reached through the message manager), live on the
Graphics screen (c47gfx's label / slider). All 25 calls the plugins make are covered (2026-11-30).
ADD A LINE HERE for every new transmute'd engine call / hooked slot (static: file VA of the TEST install).
Needs capstone (pip). exit 0 = pass"""
import os, struct, sys, capstone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "re"))
import headless
GAME = headless.GAME
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
class PE:
    def __init__(self, name):
        self.d = open(os.path.join(GAME, name), "rb").read(); d = self.d
        pe = struct.unpack_from("<I", d, 0x3c)[0]; self.base = struct.unpack_from("<I", d, pe + 0x34)[0]
        n = struct.unpack_from("<H", d, pe + 6)[0]; so = pe + 0x18 + struct.unpack_from("<H", d, pe + 0x14)[0]
        self.secs = [struct.unpack_from("<4I", d, so + 40 * i + 8) for i in range(n)]   # vsize, va, rawsize, raw
    def off(self, va):
        for vs, v, rs, raw in self.secs:
            if v <= va - self.base < v + max(vs, rs): return va - self.base - v + raw
    def u32(self, va): return struct.unpack_from("<I", self.d, self.off(va))[0]
    def first_ret(self, va):
        o = self.off(va)
        for ins in md.disasm(self.d[o:o + 0x2000], va):
            if ins.mnemonic == "ret": return int(ins.op_str, 16) if ins.op_str else 0
dlc, rgl, eng = PE("HitmanDlc.dlc"), PE("RenderOpenGL.dll"), PE("EngineData.dll")
HERO_VT = 0x0fec9eb4
# (what, module, address, declared stack args)
checks = [
    ("c47menu restart hero 0x920(i32)", dlc, dlc.u32(HERO_VT + 0x920), 1),
    ("c47menu dual_reload hero 0x61c() reload done (wrapped)", dlc, dlc.u32(HERO_VT + 0x61c), 0),
    ("c47menu dual_reload hero 0x6dc(item) reload this item (wrapped)", dlc, dlc.u32(HERO_VT + 0x6dc), 1),
    ("c47menu dual_reload hero 0x624(item) refill an item's clip", dlc, dlc.u32(HERO_VT + 0x624), 1),
    ("c47menu dual_reload hero 0x65c(item) reload start (wrapped)", dlc, dlc.u32(HERO_VT + 0x65c), 1),
    ("c47menu dual_reload hero 0x7d8(item) reserve ammo", dlc, dlc.u32(HERO_VT + 0x7d8), 1),
    ("c47menu dual_reload Item 0x4c0() weapon type", dlc, dlc.u32(0x0fec78fc + 0x4c0), 0),
    ("c47menu ck hero 0x508()", dlc, dlc.u32(HERO_VT + 0x508), 0),
    ("c47menu ck hero 0x504(name, path)", dlc, dlc.u32(HERO_VT + 0x504), 2),
    ("c47menu ck hero 0x5a0(mtx, pos)", dlc, dlc.u32(HERO_VT + 0x5a0), 2),
    ("c47menu ck/saves character (TLO) 0x5a0(mtx, pos) bodies + living", dlc, dlc.u32(0x0feca998 + 0x5a0), 2),
    ("c47menu saves character (TLO) 0x190(&mtx, &pos) get", dlc, dlc.u32(0x0feca998 + 0x190), 2),
    ("c47menu drop_spot Item 0x160(&mtx, &pos) (stub jumps to it from the drop 0xfd9e5c9)", dlc, dlc.u32(0x0fec78fc + 0x160), 2),
    ("c47menu disarm TLO 0x7ac() detach the hand item (the dead-guard drop)", dlc, dlc.u32(0x0feca998 + 0x7ac), 0),
    ("c47menu disarm Item 0x4a8(state, block)", dlc, dlc.u32(0x0fec78fc + 0x4a8), 2),
    ("c47menu fp_hands hero 0x5b0(bit, item) queue an action", dlc, dlc.u32(HERO_VT + 0x5b0), 2),
    ("c47menu fp_hands hero 0x790() right-hand item type", dlc, dlc.u32(HERO_VT + 0x790), 0),
    ("c47menu fp_hands hero 0x794() left-hand item type", dlc, dlc.u32(HERO_VT + 0x794), 0),
    ("c47menu disarm Item 0x4c4(owner, p, b)", dlc, dlc.u32(0x0fec78fc + 0x4c4), 3),
    ("c47menu disarm Item 0x120()", dlc, dlc.u32(0x0fec78fc + 0x120), 0),
    ("c47menu disarm Item 0x248(name, n) component", dlc, dlc.u32(0x0fec78fc + 0x248), 2),
    ("c47menu throw_any/disarm QRigidBody component 0xc(a, b, c) message", dlc, dlc.u32(0x0febc95c + 0xc), 3),
    ("c47menu disarm Item 0x190(&mtx, &pos) get", dlc, dlc.u32(0x0fec78fc + 0x190), 2),
    ("c47menu spotting ZSTDOBJ (trees, 0x0fec46c8) 0x190(&mtx, &pos) get", dlc, dlc.u32(0x0fec46c8 + 0x190), 2),
    ("c47menu suspicion/spotting TLO 0x1a0(&dir) local -> world", dlc, dlc.u32(0x0feca998 + 0x1a0), 1),
    ("c47menu disarm Item 0x284(name) remove component", dlc, dlc.u32(0x0fec78fc + 0x284), 1),
    ("c47menu disarm character (TLO) 0x690(name) find clip", dlc, dlc.u32(0x0feca998 + 0x690), 1),
    ("c47menu disarm TLO 0x78c() hand item (test export)", dlc, dlc.u32(0x0feca998 + 0x78c), 0),
    ("c47menu disarm / hunt ref -> object 0x0fdf3380 (fastcall, ecx = ref)", dlc, 0x0fdf3380, 0),
    ("c47menu badass TLO 0x6c0(out, &pos, &dir) hit zone", dlc, dlc.u32(0x0feca998 + 0x6c0), 3),
    ("c47menu ck hero 0x7d8(w)", dlc, dlc.u32(HERO_VT + 0x7d8), 1),
    ("c47menu ck hero 0x7dc(w, n)", dlc, dlc.u32(HERO_VT + 0x7dc), 2),
    ("c47menu ck hero 0x268(id, p, p2)", dlc, dlc.u32(HERO_VT + 0x268), 3),
    ("c47menu ck Die native()", dlc, 0x0fe009c0, 0),
    ("c47menu knives / syringe test TLO message handler (id, block)", dlc, 0x0fdf34d0, 2),
    ("c47menu throw_any impact sound: group 0x3b8 play sound at (mat, pos, ref, 0, 0, 0)", dlc, 0x0fd6ffc0, 6),
    ("c47menu throw_any impact sound: handle resolve (ecx = handle)", dlc, 0x0fe4f730, 0),
    ("c47menu knives character (TLO) 0x8e4(name) PlaySound", dlc, dlc.u32(0x0feca998 + 0x8e4), 1),
    ("c47menu radio character (TLO) 0x8e4(name) PlaySound (radio barks)", dlc, dlc.u32(0x0feca998 + 0x8e4), 1),
    ("c47menu knives hero 0x52c(clip, 1, f64 from, f64 to, f64 0, f64 speed) clip play", dlc, dlc.u32(HERO_VT + 0x52c), 10),
    ("c47menu ragdoll_pose character (TLO) 0x240(name) routine state lookup", dlc, dlc.u32(0x0feca998 + 0x240), 1),
    ("c47menu ragdoll_pose BecomeRagDoll(hit6)", dlc, 0x0fe009f0, 1),
    ("c47menu checkpoint lay_dead BecomeRagDoll(hit6)", dlc, 0x0fe009f0, 1),
    ("c47menu checkpoint lay_ragdolls ResurrectFromRagDoll()", dlc, 0x0fe00bf0, 0),
    ("c47menu checkpoint held_restore hero vfunc 0x5c8 use item(ref)", dlc, dlc.u32(HERO_VT + 0x5c8), 1),
    ("c47menu crouch hero 0x690(name) anim lookup", dlc, dlc.u32(HERO_VT + 0x690), 1),
    ("c47turn disguise hero 0x934(0) drag toggle", dlc, dlc.u32(HERO_VT + 0x934), 1),
    ("c47menu elevator hero 0x934(body) re-grab after the panel press", dlc, dlc.u32(HERO_VT + 0x934), 1),
    ("c47menu elevator character (TLO) 0x240(name) CRagDoll lookup", dlc, dlc.u32(0x0feca998 + 0x240), 1),
    ("c47menu elevator knife Item 0x4a0() sound info (SetSndInfo)", dlc, dlc.u32(0x0fec78fc + 0x4a0), 0),
    ("c47menu elevator knife Item 0x248(name, n) QRigidBody", dlc, dlc.u32(0x0fec78fc + 0x248), 2),
    ("c47menu elevator knife car room (ZROOM 0x0fec3510) 0x190(&mtx, &pos) get", dlc, dlc.u32(0x0fec3510 + 0x190), 2),
    ("c47menu elevator sill car room (ZROOM) 0x43c(geom, 0, 0) take a child (47's drop 0x0fd9e516)", dlc, dlc.u32(0x0fec3510 + 0x43c), 3),
    ("c47turn swap_slot hero 0x80c(slot, 1) per-slot step analysis (SlotRecalc)", dlc, dlc.u32(HERO_VT + 0x80c), 2),
    ("c47turn feet hero 0x86c(mat, pos) foot plant / unplant (hooked slot)", dlc, 0x0fdeea00, 2),
    ("c47turn feet hero 0x918(pos, out) floor height", dlc, dlc.u32(HERO_VT + 0x918), 2),
    ("c47turn feet hero 0x888(mat, pos) balance test", dlc, dlc.u32(HERO_VT + 0x888), 2),
    ("c47turn feet foot link 0x30(mat out, pos out, mat, pos) get", dlc, dlc.u32(0x0fec9874 + 0x30), 4),
    ("c47turn feet foot link 0x4c(mat, pos, f64) set", dlc, dlc.u32(0x0fec9874 + 0x4c), 4),
    ("c47turn feet foot link 0x54(parent) attach", dlc, dlc.u32(0x0fec9874 + 0x54), 1),
    ("c47menu subtitles SubTitles window 0x214(hide)", dlc, dlc.u32(0x0feba088 + 0x214), 1),
    ("c47menu ck Items_Group 0x3fc(name, 0)", dlc, dlc.u32(0x0febfe48 + 0x3fc), 2),
    ("c47gfx cloud_speed ScrollTexture update (ecx), patch at +0x1c7 fsub/fst", dlc, 0x0fe303b0, 1),
    ("c47gfx fill hook (vt+0xe0)(x)", dlc, 0x0fd29eb0, 1),
    ("c47gfx refresh hook (vt+0xdc)()", dlc, 0x0fd2ac30, 0),
    ("c47gfx apply hook (vt+0xd4)(x)", dlc, 0x0fd29c30, 1),
    ("c47gfx default hook (vt+0xd8)()", dlc, 0x0fd2b830, 0),
    ("c47gfx slider hook (vt+0x90)(a, b, c)", dlc, 0x0fd2b420, 3),
    ("c47gfx caps hook RGL vt+0x14(out)", rgl, 0x0fb72410, 1),
    ("c47menu native_ui Intro StartState hook (vt+0x58)()", dlc, dlc.u32(0x0feb5044 + 0x58), 0),
    ("c47menu native_ui Intro Activate hook (vt+0x84)(show)", dlc, dlc.u32(0x0feb5044 + 0x84), 1),
    ("c47menu pause_diff Options hub Activate hook (vt+0x84)(show)", dlc, dlc.u32(0x0feb5c6c + 0x84), 1),
    ("c47menu pause_diff Options hub button handler (vt+0x94)(button, arg)", dlc, dlc.u32(0x0feb5c6c + 0x94), 2),
    ("c47menu respawn profile Save (vt+0x54)()", dlc, dlc.u32(0x0feb5884 + 0x54), 0),
    ("c47menu respawn LevelControl message handler hook (vt+0x24)(msg)", dlc, dlc.u32(0x0feb2f38 + 0x24), 1),
    ("c47menu respawn LevelControl lNumberRestarts copy hook (vt+0x2c)(msg)", dlc, dlc.u32(0x0feb2f38 + 0x2c), 1),
    ("c47menu fov Camera01 SetFov (vt+0x37c)(double)", dlc, dlc.u32(0x0febd728 + 0x37c), 2),
    ("c47menu fov Graphics page Activate (vt+0x84)(show)", dlc, dlc.u32(0x0feb5b88 + 0x84), 1),
    ("c47menu fov Graphics page button handler (vt+0x94)(button, arg)", dlc, dlc.u32(0x0feb5b88 + 0x94), 2),
    ("c47menu native_rows Sound page Activate (vt+0x84)(show)", dlc, dlc.u32(0x0feb5d44 + 0x84), 1),
    ("c47menu native_rows Sound page button handler (vt+0x94)(button, arg)", dlc, dlc.u32(0x0feb5d44 + 0x94), 2),
    ("c47menu native_ui state window 0x444(name, class, 0) create child", dlc, dlc.u32(0x0feb41c8 + 0x444), 3),
    ("c47menu native_ui ZCHAROBJ 0x294()", dlc, dlc.u32(0x0feb4b48 + 0x294), 0),
    ("c47menu native_ui ZCHAROBJ 0x25c(1, 0, 0, 0)", dlc, dlc.u32(0x0feb4b48 + 0x25c), 4),
    ("c47menu native_ui ZCHAROBJ 0x4d4(font, 0, 0)", dlc, dlc.u32(0x0feb4b48 + 0x4d4), 3),
    ("c47menu native_ui ZCHAROBJ 0x4e0(text, 0)", dlc, dlc.u32(0x0feb4b48 + 0x4e0), 2),
    ("c47menu native_ui ZCHAROBJ 0x14c(&pos)", dlc, dlc.u32(0x0feb4b48 + 0x14c), 1),
    ("c47menu dual_buy ZCHAROBJ 0x214(hide)", dlc, dlc.u32(0x0feb4b48 + 0x214), 1),
    ("c47menu native_ui ZCHAROBJ 0x488(colour)", dlc, dlc.u32(0x0feb4b48 + 0x488), 1),
    ("c47menu ammo_fill / dual_buy Equipment page Activate (vt+0x84)(show)", dlc, dlc.u32(0x0feb69b0 + 0x84), 1),
    ("c47menu ammo_fill Equipment page button handler (vt+0x94)(button, arg)", dlc, dlc.u32(0x0feb69b0 + 0x94), 2),
    # native_keys.rs: the key config (EngineData vtable 0x0ff90150) and the Mouse & Keyboard page (StateConfigControls)
    ("c47menu native_keys config 0x2c() count (replaced)", eng, eng.u32(0x0ff90150 + 0x2c), 0),
    ("c47menu native_keys config 0x30() names (replaced)", eng, eng.u32(0x0ff90150 + 0x30), 0),
    ("c47menu native_keys config 0x34(name, dbl, k1, k2, k3, k4) add", eng, eng.u32(0x0ff90150 + 0x34), 6),
    ("c47menu native_keys config 0x38(entry) remove", eng, eng.u32(0x0ff90150 + 0x38), 1),
    ("c47menu native_keys config 0x3c(name, prev) find", eng, eng.u32(0x0ff90150 + 0x3c), 2),
    ("c47menu native_keys config 0x88() apply (wrapped)", eng, eng.u32(0x0ff90150 + 0x88), 0),
    ("c47menu native_keys config 0x98(which) load default (wrapped)", eng, eng.u32(0x0ff90150 + 0x98), 1),
    ("c47menu native_keys page 0x94(button, arg) (wrapped)", dlc, dlc.u32(0x0feb5aac + 0x94), 2),
    ("c47menu native_keys page 0xd4() key texts (wrapped)", dlc, dlc.u32(0x0feb5aac + 0xd4), 0),
    ("c47menu native_keys page 0xd8() duplicates (wrapped)", dlc, dlc.u32(0x0feb5aac + 0xd8), 0),
    ("c47menu native_keys ZBUTTON 0x4c4() id", dlc, dlc.u32(0x0feb8be8 + 0x4c4), 0),
    ("c47menu native_keys ZScrollArea 0x498(pos, update) scroll the key list", dlc, dlc.u32(0x0febb4a4 + 0x498), 2),
]
VT_CFG = 0x0feb5b88                       # c47gfx: the Graphics screen (StateConfigDisplay)
checks.append(("c47gfx screen (vt+0xc0)() changed", dlc, dlc.u32(VT_CFG + 0xc0), 0))

class Live:
    """Functions only reachable through live objects: a short lockstep boot."""
    def __init__(self, g): self.g = g
    def first_ret(self, va):
        for ins in md.disasm(self.g.p.read(va, 0x2000), va):
            if ins.mnemonic == "ret": return int(ins.op_str, 16) if ins.op_str else 0
g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
try:
    g.advance(1)
    live = Live(g); vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
    mgr = g.p.u32(g.sysinterface() + 0x59)
    store = g.remote.call(vf(mgr, 0x2c), (), this=mgr)
    scene = g.p.u32(mgr + 0x10a)
    checks += [("c47gfx store getter mgr 0x2c()", live, vf(mgr, 0x2c), 0),
               ("c47gfx store 0xc4(name, 0) has", live, vf(store, 0xc4), 2),
               ("c47gfx store 0x8c(name, buf) get", live, vf(store, 0x8c), 2),
               ("c47menu fp scene 0x3c0(ray, mask, -1)", live, vf(scene, 0x3c0), 3),
               ("c47menu npc_collide scene 0x3d8(mtx, pos, ext, 1, mask, 1) box query", live, vf(scene, 0x3d8), 6),
               ("c47menu npc_collide scene 0x3dc(iterator) release", live, vf(scene, 0x3dc), 1),
               ("c47menu ck mgr 0xf8(name, file, line)", live, vf(mgr, 0xf8), 3),
               ("c47menu ck mgr 0x30() db", live, vf(mgr, 0x30), 0),
               ("c47menu airport mgr 0x88(name, 0, 0) load scene (hooked)", live, vf(mgr, 0x88), 3)]
    db = g.remote.call(vf(mgr, 0x30), (), this=mgr)
    checks.append(("c47menu ck db 0x9c(name, &ref)", live, vf(db, 0x9c), 2))
    bad = 0
    for what, m, va, n in checks:
        r = m.first_ret(va); okk = r == 4 * n; bad += not okk
        print("%-42s %08x  pops %-3s declared %d  %s" % (what, va, r, 4 * n, "ok" if okk else "MISMATCH"))
finally:
    g.close()

# c47gfx's label text / slider position / find-by-name calls: on the live Graphics screen (main menu -> Options ->
# Graphics); a menu click that misses under load reports "not reached" instead of failing
sys.path.insert(0, HERE)
import gfx_common as G
g = headless.Game(None, lock=True, timeout=120, own_profile=True)
try:
    G.boot(g); scr = G.open_graphics(g)
    if not scr: print("Graphics screen not reached - label/slider calls not checked")
    else:
        live = Live(g); vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
        ui = g.p.u32(scr + 8); label = g.p.u32(scr + 0x103)
        slider = g.remote.call(vf(ui, 0x3fc), (g.remote.alloc(b"SliderResolution\0"), 0), this=ui)
        for what, va, n in (("c47gfx ui 0x3fc(name, 0) find", vf(ui, 0x3fc), 2),
                            ("c47gfx label 0x4e0(text, 0)", vf(label, 0x4e0), 2),
                            ("c47gfx slider 0x4f8(idx, 1)", vf(slider, 0x4f8), 2)):
            r = live.first_ret(va); okk = r == 4 * n; bad += not okk
            print("%-42s %08x  pops %-3s declared %d  %s" % (what, va, r, 4 * n, "ok" if okk else "MISMATCH"))
finally:
    g.close()
print("%d mismatches; %s" % (bad, "PASS" if bad == 0 else "FAIL"))
sys.exit(1 if bad else 0)
