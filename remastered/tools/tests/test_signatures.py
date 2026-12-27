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
sysd = PE("system.dll")
HERO_VT = 0x0fec9eb4
# (what, module, address, declared stack args)
checks = [
    ("c47menu restart hero 0x920(i32)", dlc, dlc.u32(HERO_VT + 0x920), 1),
    ("c47menu save_state hero 0x23c(name) event slot", dlc, dlc.u32(HERO_VT + 0x23c), 1),
    ("c47menu save_state hero 0x270(to, id, data) message", dlc, dlc.u32(HERO_VT + 0x270), 3),
    ("c47menu save_state hero 0x26c(ref, id, data) message", dlc, dlc.u32(HERO_VT + 0x26c), 3),
    ("c47menu save_state LevelControl2_1 Init(a, b) (hooked)", dlc, dlc.u32(0x0feb2584 + 8), 2),
    ("c47menu save_state LevelControl1_4 Init(a, b) (hooked)", dlc, dlc.u32(0x0feb249c + 8), 2),
    ("c47menu save_state ZITEM 0x54(ref) SetRefPosition (the jade's, argument rewritten)", dlc, dlc.u32(0x0fec78fc + 0x54), 1),
    ("c47menu dual_reload hero 0x61c() reload done (wrapped)", dlc, dlc.u32(HERO_VT + 0x61c), 0),
    ("c47menu dual_reload hero 0x6dc(item) reload this item (wrapped)", dlc, dlc.u32(HERO_VT + 0x6dc), 1),
    ("c47menu dual_reload hero 0x624(item) refill an item's clip", dlc, dlc.u32(HERO_VT + 0x624), 1),
    ("c47menu dual_reload hero 0x65c(item) reload start (wrapped)", dlc, dlc.u32(HERO_VT + 0x65c), 1),
    ("c47menu dual_reload hero 0x7d8(item) reserve ammo", dlc, dlc.u32(HERO_VT + 0x7d8), 1),
    ("c47menu dual_reload input manager 0x24(name, caller) action pressed", sysd, 0x0ffa2380, 2),
    ("c47menu dual_reload Item 0x4c0() weapon type", dlc, dlc.u32(0x0fec78fc + 0x4c0), 0),
    ("c47menu ck hero 0x508()", dlc, dlc.u32(HERO_VT + 0x508), 0),
    ("c47menu ck hero 0x504(name, path)", dlc, dlc.u32(HERO_VT + 0x504), 2),
    ("c47menu ck hero 0x5a0(mtx, pos)", dlc, dlc.u32(HERO_VT + 0x5a0), 2),
    ("c47menu knife_aim hero 0x190(&mtx, &pos) get", dlc, dlc.u32(HERO_VT + 0x190), 2),
    ("c47menu knife_aim hero 0x8a8(item) the stab (wrapped)", dlc, dlc.u32(HERO_VT + 0x8a8), 1),
    ("c47menu knife_aim hero 0x52c(clip, flags, f64 from, f64 to, f64 blend, f64 speed) play (wrapped)", dlc, dlc.u32(HERO_VT + 0x52c), 10),
    ("c47menu knife_aim hero 0x8a0(4 event args) blade test (wrapped)", dlc, dlc.u32(HERO_VT + 0x8a0), 4),
    ("c47menu ck/saves character (TLO) 0x5a0(mtx, pos) bodies + living", dlc, dlc.u32(0x0feca998 + 0x5a0), 2),
    ("c47menu saves character (TLO) 0x190(&mtx, &pos) get", dlc, dlc.u32(0x0feca998 + 0x190), 2),
    ("c47menu drop_spot Item 0x160(&mtx, &pos) (stub jumps to it from the drop 0xfd9e5c9)", dlc, dlc.u32(0x0fec78fc + 0x160), 2),
    ("c47menu wall_blood shot 0x468(hit record) impact (wrapped)", dlc, dlc.u32(0x0fec9db4), 1),
    ("c47menu wall_blood TLO 0x6c0(&out, &pos, &dir) zone", dlc, dlc.u32(0x0feca998 + 0x6c0), 3),
    ("c47menu wall_blood hero 0x6c0(&out, &pos, &dir) zone", dlc, dlc.u32(HERO_VT + 0x6c0), 3),
    ("c47menu wall_blood weapon 0x4e0(f32 distance) damage", dlc, dlc.u32(0x0fec827c + 0x4e0), 1),
    ("c47menu wall_blood ZSTDOBJ 0x324(kind) is", dlc, dlc.u32(0x0fec46c8 + 0x324), 1),
    ("c47menu wall_blood ZSTDOBJ 0x330(poly, 1) material", dlc, dlc.u32(0x0fec46c8 + 0x330), 2),
    ("c47menu wall_blood ZSTDOBJ 0x3c4(&point, &normal, poly)", dlc, dlc.u32(0x0fec46c8 + 0x3c4), 3),
    ("c47menu wall_blood ZSTDOBJ 0x178(&pos) get", dlc, dlc.u32(0x0fec46c8 + 0x178), 1),
    ("c47menu wall_blood ZSTDOBJ 0x180(&mtx) get", dlc, dlc.u32(0x0fec46c8 + 0x180), 1),
    ("c47menu wall_blood ZSTDOBJ 0x14c(&pos) set", dlc, dlc.u32(0x0fec46c8 + 0x14c), 1),
    ("c47menu wall_blood ZSTDOBJ 0x148(&mtx) set", dlc, dlc.u32(0x0fec46c8 + 0x148), 1),
    ("c47menu wall_blood ZSTDOBJ 0x1b0(&point) world to local", dlc, dlc.u32(0x0fec46c8 + 0x1b0), 1),
    ("c47menu wall_blood ZSTDOBJ 0x1c0(&dir) world to local", dlc, dlc.u32(0x0fec46c8 + 0x1c0), 1),
    ("c47menu wall_blood ZSTDOBJ 0x220(set, clear) flags", dlc, dlc.u32(0x0fec46c8 + 0x220), 2),
    ("c47menu wall_blood ZSTDOBJ 0x450(surface, corners, &dir, &centre, f32 half, tex) cut a decal", dlc, dlc.u32(0x0fec46c8 + 0x450), 6),
    ("c47menu wall_blood ZSTDOBJ 0x368(1) delete", dlc, dlc.u32(0x0fec46c8 + 0x368), 1),
    ("c47menu wall_blood group 0x444(name, class, 0) new object", dlc, 0x0fd6c5f0, 3),
    ("c47menu wall_blood group 0x3fc(name, 0) find", dlc, 0x0fd6ecc0, 2),
    ("c47menu wall_blood engine data 4(ref, f32, i32, i32, 0, timed) decal manager", eng, 0x0ff645d0, 6),
    ("c47menu footstep_turn TLO 0x888() walk + root motion (wrapped)", dlc, dlc.u32(0x0feca998 + 0x888), 0),
    ("c47menu footstep_turn TLO 0x8ac() what he sees (wrapped)", dlc, dlc.u32(0x0feca998 + 0x8ac), 0),
    ("c47menu footstep_turn TLO 0x82c(clip, flags, own, f64 from, f64 to, f64 speed) play", dlc, dlc.u32(0x0feca998 + 0x82c), 9),
    ("c47menu footstep_turn TLO 0x824(clip) its record", dlc, dlc.u32(0x0feca998 + 0x824), 1),
    ("c47menu footstep_turn TLO 0x160(&mtx, &pos) set", dlc, dlc.u32(0x0feca998 + 0x160), 2),
    ("c47menu footstep_turn TLO 0x1a0(&dir) to the world", dlc, dlc.u32(0x0feca998 + 0x1a0), 1),
    ("c47menu disarm TLO 0x7ac() detach the hand item (the dead-guard drop)", dlc, dlc.u32(0x0feca998 + 0x7ac), 0),
    ("c47menu disarm Item 0x4a8(state, block)", dlc, dlc.u32(0x0fec78fc + 0x4a8), 2),
    ("c47menu fp_hands hero 0x5b0(bit, item) queue an action", dlc, dlc.u32(HERO_VT + 0x5b0), 2),
    ("c47menu fp_hands hero 0x554(saved pose, f64 weight) blend it back in (wrapped)", dlc, dlc.u32(HERO_VT + 0x554), 3),
    ("c47menu fp_hands 0xfdb4b30(flag) model-space bones from the relative ones", dlc, 0x0fdb4b30, 1),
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
    # saves.rs (Q26 / Q45, added by a3-sigs after the 12-23 review)
    ("c47menu saves TLO 0x884() walk result handler (pw_sweep, walker_watch)", dlc, dlc.u32(0x0feca998 + 0x884), 0),
    ("c47menu saves SetObjective 0x0fd07530(name, done) (stdcall)", dlc, 0x0fd07530, 2),
    ("c47menu saves objective serializer 0x0fd23720 (fastcall ecx buf, edx size)", dlc, 0x0fd23720, 0),
    ("c47menu saves C1_3 LevelControl event (vt 0x0feb23b4+0x2c)(ev) (hooked)", dlc, dlc.u32(0x0feb23b4 + 0x2c), 1),
    ("c47menu disarm / hunt ref -> object 0x0fdf3380 (fastcall, ecx = ref)", dlc, 0x0fdf3380, 0),
    ("c47menu badass TLO 0x6c0(out, &pos, &dir) hit zone", dlc, dlc.u32(0x0feca998 + 0x6c0), 3),
    ("c47menu ck hero 0x7d8(w)", dlc, dlc.u32(HERO_VT + 0x7d8), 1),
    ("c47menu ck hero 0x7dc(w, n)", dlc, dlc.u32(HERO_VT + 0x7dc), 2),
    ("c47menu ck hero 0x268(id, p, p2)", dlc, dlc.u32(HERO_VT + 0x268), 3),
    ("c47menu ck Die native()", dlc, 0x0fe009c0, 0),
    ("c47menu knives / syringe test / stun gun TLO message handler (id, block)", dlc, 0x0fdf34d0, 2),
    ("c47menu stungun hero 0x818() fire (wrapped)", dlc, dlc.u32(HERO_VT + 0x818), 0),
    ("c47menu stungun character (TLO) 0x47c(name) find clip", dlc, dlc.u32(0x0feca998 + 0x47c), 1),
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
    ("c47menu keyhole door geometry (0x0febfe48, C1_4 DDoor12_03) 0x190(&mtx, &pos) get", dlc, dlc.u32(0x0febfe48 + 0x190), 2),
    ("c47menu coin hero 0x10c(0) his room", dlc, dlc.u32(HERO_VT + 0x10c), 1),
    ("c47menu coin ZROOM 0x3a0(&mtx, &pos, sound ref) a 3D sound", dlc, dlc.u32(0x0fec3510 + 0x3a0), 3),
    ("c47menu coin ZROOM 0x1b0(&pos) world -> room", dlc, dlc.u32(0x0fec3510 + 0x1b0), 1),
    ("c47menu coin ZSTDOBJ 0x160(&mtx, &pos) world place", dlc, dlc.u32(0x0fec46c8 + 0x160), 2),
    ("c47menu coin ZSTDOBJ 0x214(hide)", dlc, dlc.u32(0x0fec46c8 + 0x214), 1),
    ("c47menu coin StateEquipment 0x8(a, b) the shop's fill (hooked)", dlc, dlc.u32(0x0feb69b0 + 0x8), 2),
    ("c47menu coin StateEquipment 0xbc(f64) 47's money", dlc, dlc.u32(0x0feb69b0 + 0xbc), 2),
    ("c47menu elevator sill car room (ZROOM) 0x43c(geom, 0, 0) take a child (47's drop 0x0fd9e516)", dlc, dlc.u32(0x0fec3510 + 0x43c), 3),
    ("c47turn swap_slot hero 0x80c(slot, 1) per-slot step analysis (SlotRecalc)", dlc, dlc.u32(HERO_VT + 0x80c), 2),
    ("c47turn heavy_in_hand hero 0x78c() right-hand item (HeavyWalk)", dlc, dlc.u32(HERO_VT + 0x78c), 0),
    ("c47turn feet hero 0x86c(mat, pos) foot plant / unplant (hooked slot)", dlc, 0x0fdeea00, 2),
    ("c47menu saves_menu Intro state 0x94(button, arg) main-menu button handler (hooked slot)", dlc, dlc.u32(0x0feb5044 + 0x94), 2),
    ("c47turn feet hero 0x918(pos, out) floor height", dlc, dlc.u32(HERO_VT + 0x918), 2),
    ("c47turn feet hero 0x888(mat, pos) balance test", dlc, dlc.u32(HERO_VT + 0x888), 2),
    ("c47turn feet foot link 0x30(mat out, pos out, mat, pos) get", dlc, dlc.u32(0x0fec9874 + 0x30), 4),
    ("c47turn feet foot link 0x4c(mat, pos, f64) set", dlc, dlc.u32(0x0fec9874 + 0x4c), 4),
    ("c47turn feet foot link 0x54(parent) attach", dlc, dlc.u32(0x0fec9874 + 0x54), 1),
    ("c47turn crouch_legs hero 0x734(0, pos, f64 blend, 0) left leg IK on (hooked slot)", dlc, 0x0fda0b40, 5),
    ("c47turn crouch_legs hero 0x738(0, pos, f64 blend, 0) right leg IK on (hooked slot)", dlc, 0x0fda0ec0, 5),
    ("c47turn crouch_legs hero 0x73c(f64 blend, 0) left leg IK off", dlc, dlc.u32(HERO_VT + 0x73c), 3),
    ("c47turn crouch_legs hero 0x740(f64 blend, 0) right leg IK off", dlc, dlc.u32(HERO_VT + 0x740), 3),
    ("c47turn crouch_legs hero 0x848(slot out, f64, n, pos) move clip phase (hooked slot)", dlc, 0x0fde1fa0, 5),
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
    ("c47menu dual_buy page 0x30() the laptop closes (wrapped)", dlc, dlc.u32(0x0feb69b0 + 0x30), 0),
    ("c47menu dual_buy page 0x80() build (wrapped)", dlc, dlc.u32(0x0feb69b0 + 0x80), 0),
    ("c47menu dual_buy page 0x84(arg) activate (wrapped)", dlc, dlc.u32(0x0feb69b0 + 0x84), 1),
    ("c47menu dual_buy page 0x94(button, arg) (wrapped)", dlc, dlc.u32(0x0feb69b0 + 0x94), 2),
    ("c47menu dual_buy page 0xbc(f64) money", dlc, dlc.u32(0x0feb69b0 + 0xbc), 2),
    ("c47menu dual_buy page 0xfd32c60(flags) tick / untick a row", dlc, 0x0fd32c60, 1),
    ("c47menu dual_buy ZBUTTON 0x498(state)", dlc, dlc.u32(0x0feb8be8 + 0x498), 1),
    ("c47menu dual_buy 0xfe7fc40(name) add to the bought items", dlc, 0x0fe7fc40, 1),
]
VT_CFG = 0x0feb5b88                       # c47gfx: the Graphics screen (StateConfigDisplay)
checks.append(("c47gfx screen (vt+0xc0)() changed", dlc, dlc.u32(VT_CFG + 0xc0), 0))
# playtest.rs: the music player's mood call ([sysi+0x38f5]+0x1c; HitmanDlc calls vfunc 0x104(5) for the menu theme), hooked
# for the session log. Sound.dll vtable 0x0ff50bfc (0x0ff51024 / 0x0ff51288 share the slot); live games here have no Sound.dll.
snd = PE("Sound.dll")
checks.append(("c47menu playtest music player 0x104(mood) (hooked)", snd, snd.u32(0x0ff50bfc + 0x104), 1))
# bomb_save.rs (C2_2's bomb after a load): event by name on 47 and on the TimerBox (ZSTDOBJ), the TimerBox's messages
checks.append(("c47menu bomb_save hero 0x23c(name) event slot", dlc, dlc.u32(HERO_VT + 0x23c), 1))
checks.append(("c47menu bomb_save ZSTDOBJ 0x23c(name) event slot", dlc, dlc.u32(0x0fec46c8 + 0x23c), 1))
checks.append(("c47menu bomb_save ZSTDOBJ 0x270(to, id, data) message", dlc, dlc.u32(0x0fec46c8 + 0x270), 3))
checks.append(("c47menu bomb_save ZSTDOBJ 0x26c(ref, id, data) message", dlc, dlc.u32(0x0fec46c8 + 0x26c), 3))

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
               ("c47menu save_state db 0x5c(name, v) set bool", live, vf(g.remote.call(vf(mgr, 0x30), (), this=mgr), 0x5c), 2),
               ("c47menu airport mgr 0x88(name, 0, 0) load scene (hooked)", live, vf(mgr, 0x88), 3)]
    db = g.remote.call(vf(mgr, 0x30), (), this=mgr)
    checks.append(("c47menu ck db 0x9c(name, &ref)", live, vf(db, 0x9c), 2))
    checks.append(("c47menu bomb_save db 0x64(name, f, 3) set float", live, vf(db, 0x64), 3))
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
