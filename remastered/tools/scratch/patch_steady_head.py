"""Scratch: c47turn SteadyHead - 47's head stops swaying when he turns on the spot (see the comments inserted)."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
p = os.path.join(C47, "plugins", "c47turn", "src", "lib.rs")
s = open(p, encoding="utf-8").read()
BS = chr(92)

def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new)

rep("//! The patch site is checked byte for byte first; any other game version is left alone.\n",
    "//! SteadyHead (c47turn.ini [Turn], default 1): the turn-in-place animation also rocks his head and shoulders from\n"
    "//! side to side. 47's set-up caches his animations in 0xa4-byte slots on the player object; while he turns on the\n"
    "//! spot the game reads the two turn slots (+0x20a9 left, +0x214d right; found with read watches, nothing else\n"
    "//! reads them). The hook copies the standing-pose slot (+0xae1, Std_Pose) over both once per player object: he\n"
    "//! turns in his standing pose, head upright. Measured: same turn rate, pistol / sneaking turns and walking off fine.\n"
    "//! The patch site is checked byte for byte first; any other game version is left alone.\n")

rep("struct Code { b: [u8; 128], n: usize }", "struct Code { b: [u8; 256], n: usize }")
rep("    let mut c = Code { b: [0; 128], n: 0 };", "    let mut c = Code { b: [0; 256], n: 0 };")

# call head_fix(esi) right after the player check
rep("    c.put(&[0x0f, 0x85]); let j_orig1 = c.n; c.u32(0);\n",
    "    c.put(&[0x0f, 0x85]); let j_orig1 = c.n; c.u32(0);\n"
    "    c.put(&[0x60, 0x56, 0xb8]); c.u32(head_fix as usize);                 // pushad ; push esi ; mov eax,head_fix\n"
    "    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);                         // call eax ; add esp,4 ; popad\n")

rep("/// Stub layout (data block first: FROZEN, FX, FZ):\n",
    "const SLOT_STD: usize = 0xae1;                        // Std_Pose animation slot on the player object\n"
    "const SLOT_TURN: [usize; 2] = [0x20a9, 0x214d];       // Turn*L* / Turn*R*\n"
    "const SLOT_LEN: usize = 0xa4;\n"
    "static mut HEAD_ON: bool = true;\n"
    "static mut INI: [u8; 300] = [0; 300];\n\n"
    "/// Game thread, every player position step: turn slots = standing-pose slot (copied only when they differ).\n"
    "unsafe extern \"C\" fn head_fix(hero: usize) {\n"
    "    if !HEAD_ON { return; }\n"
    "    let std = (hero + SLOT_STD) as *const u8;\n"
    "    if rd32(std) == 0 { return; }                                 // not set up yet\n"
    "    for t in SLOT_TURN {\n"
    "        let d = (hero + t) as *mut u8;\n"
    "        if rd32(d) == 0 { return; }\n"
    "        let mut same = true;\n"
    "        for i in 0..12 { if *d.add(i) != *std.add(i) { same = false; break; } }\n"
    "        if !same { for i in 0..SLOT_LEN { *d.add(i) = *std.add(i); } }\n"
    "    }\n"
    "}\n\n"
    "/// Stub layout (data block first: FROZEN, FX, FZ):\n")

rep("///   mov eax,[esi] ; cmp eax,HERO_VTABLE ; jne orig          - player only\n",
    "///   mov eax,[esi] ; cmp eax,HERO_VTABLE ; jne orig          - player only\n"
    "///   pushad ; push esi ; call head_fix ; add esp,4 ; popad   - SteadyHead\n")

# ini next to the DLL (path from DllMain), read in the worker
rep("    let sleep: FnSleep = core::mem::transmute(sl);\n",
    "    let sleep: FnSleep = core::mem::transmute(sl);\n"
    "    let gpi = export(k, b\"GetPrivateProfileIntA\");              // c47turn.ini [Turn] SteadyHead (missing = 1)\n"
    "    if gpi != 0 {\n"
    "        let f: unsafe extern \"system\" fn(*const u8, *const u8, i32, *const u8) -> u32 = core::mem::transmute(gpi);\n"
    "        HEAD_ON = f(b\"Turn" + BS + "0\".as_ptr(), b\"SteadyHead" + BS + "0\".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;\n"
    "    }\n")
# DllMain: the ini path = this DLL's path with .ini
rep("pub extern \"system\" fn DllMainCRTStartup(_h: *mut u8, reason: u32, _r: *mut u8) -> i32 {\n"
    "    if reason == 1 {\n"
    "        unsafe {\n",
    "pub extern \"system\" fn DllMainCRTStartup(_h: *mut u8, reason: u32, _r: *mut u8) -> i32 {\n"
    "    if reason == 1 {\n"
    "        unsafe {\n"
    "            let gmfn = export(module(b\"kernel32.dll\"), b\"GetModuleFileNameA\");\n"
    "            if gmfn != 0 {                                        // ini = this DLL's path with .ini\n"
    "                let gmfn: unsafe extern \"system\" fn(*mut u8, *mut u8, u32) -> u32 = core::mem::transmute(gmfn);\n"
    "                let p = core::ptr::addr_of_mut!(INI) as *mut u8;\n"
    "                let n = gmfn(_h, p, 260) as usize;\n"
    "                let mut dot = n; let mut i = n;\n"
    "                while i > 0 { i -= 1; if *p.add(i) == b'.' { dot = i; break; } if *p.add(i) == b'" + BS + BS + "' { break; } }\n"
    "                for (j, c) in b\"." + "ini" + BS + "0\".iter().enumerate() { *p.add(dot + j) = *c; }\n"
    "            }\n")
open(p, "w", encoding="utf-8").write(s)
print("ok")
