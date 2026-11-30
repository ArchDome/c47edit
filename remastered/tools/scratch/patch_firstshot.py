"""Scratch: c47menu FirstShotAccurate - 47's first shot after a pause has no spread (user's Levels.xlsx idea)."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "c47menu", "src", "lib.rs")
s = open(p, encoding="utf-8").read()
BS = chr(92)

def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new)

anchor = "// ---------------------------------------------------------------- FastForward: hold a key to speed time up"
rep(anchor, """// ---------------------------------------------------------------- FirstShotAccurate: no spread on the first shot
// Modern Hitman rule: a shot taken after a pause goes exactly where you aim; follow-up shots get the weapon's normal
// spread. The shot code (HitmanDlc 0xfdb0220) asks the weapon for its spread (Precision(deg), vfunc 0x4e4 ->
// accessor 0xfdafaa0 reads +0x140) and holds it in st0 at 0xfdb07fc, where ebx = the held Item object and
// [Item+0x48] = whoever holds it (found with register traces). Hook there: holder = the player (vtable 0xfec9eb4) and
// his previous shot at least FS_GAP seconds of game time ago (System.GetTime, ZSysInterface +0x37c5) -> spread 0.
// NPC shots are untouched.
const FS_SITE: usize = 0x0fdb_07fc;
const FS_ORIG: [u8; 7] = [0x8b, 0x84, 0x24, 0x80, 0x00, 0x00, 0x00];   // mov eax,[esp+0x80]
const HERO_VT: usize = 0x0fec_9eb4;
static FS_COUNT: AtomicUsize = AtomicUsize::new(0);              // first shots made exact (tests)
#[no_mangle]
pub extern "system" fn c47menu_firstshots() -> usize { FS_COUNT.load(SeqCst) }

unsafe fn fs_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize, gap: f32) -> bool {
    let site = FS_SITE - PREF_BASE + dlc;
    if !same(site as *const u8, &FS_ORIG) { return false; }
    let d = mem as usize;                                        // data: [0] last shot (f64), [8] gap (f32)
    (d as *mut f64).write_unaligned(-1000.0); ((d + 8) as *mut f32).write_unaligned(gap);
    let code = d + 16;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x8b, 0x43, 0x48, 0x85, 0xc0]);                          // mov eax,[ebx+0x48] ; test eax,eax
    c.put(&[0x74, 0x00]); let j1 = c.n;                              // jz orig
    c.put(&[0x81, 0x38]); c.u32(HERO_VT - PREF_BASE + dlc);           // cmp dword [eax],HERO_VT
    c.put(&[0x75, 0x00]); let j2 = c.n;                              // jne orig
    c.put(&[0xa1]); c.u32(SYS_IAT - PREF_BASE + dlc);                 // mov eax,[g_pSysInterface import]
    c.put(&[0x8b, 0x00]);                                            // mov eax,[eax]
    c.put(&[0xdd, 0x80, 0xc5, 0x37, 0x00, 0x00]);                    // fld qword [eax+0x37c5]   now
    c.put(&[0xd9, 0xc0]);                                            // fld st0
    c.put(&[0xdc, 0x25]); c.u32(d);                                  // fsub qword [last]
    c.put(&[0xd8, 0x1d]); c.u32(d + 8);                              // fcomp dword [gap]
    c.put(&[0xdf, 0xe0]);                                            // fnstsw ax
    c.put(&[0xdd, 0x1d]); c.u32(d);                                  // fstp qword [last] = now
    c.put(&[0xf6, 0xc4, 0x01]);                                      // test ah,1  (C0: now-last < gap)
    c.put(&[0x75, 0x00]); let j3 = c.n;                              // jnz orig (a follow-up shot)
    c.put(&[0xdd, 0xd8, 0xd9, 0xee]);                                // fstp st0 ; fldz  -> spread 0
    c.put(&[0xff, 0x05]); c.u32(FS_COUNT.as_ptr() as usize);          // inc dword [count]
    let orig = c.n;
    c.b[j1 - 1] = (orig - j1) as u8; c.b[j2 - 1] = (orig - j2) as u8; c.b[j3 - 1] = (orig - j3) as u8;
    c.put(&FS_ORIG);
    c.put(&[0xe9]); let at = code + c.n; c.u32(0);
    let back = (site + FS_ORIG.len()) as i32 - (at + 4) as i32;
    c.b[c.n - 4..c.n].copy_from_slice(&back.to_le_bytes());
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    let mut j = [0xe9, 0, 0, 0, 0, 0x90, 0x90];
    j[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    write(site as *mut u8, &j, vprot, fic)
}

""" + anchor)

rep("    STATE = state;\n    if state & (2 | 8 | 16 | 32) == 0 { return 0; }",
    "    if on(b\"FirstShotAccurate" + BS + "0\") {\n"
    "        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);\n"
    "        let gap = if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);\n"
    "            f(b\"Menu" + BS + "0\".as_ptr(), b\"FirstShotPauseMs" + BS + "0\".as_ptr(), 800, core::ptr::addr_of!(INI) as *const u8) as f32 / 1000.0 } else { 0.8 };\n"
    "        if !mem.is_null() && fs_hook(mem, dlc, vprot, fic, gap) { state |= 512; }\n"
    "    }\n"
    "    STATE = state;\n    if state & (2 | 8 | 16 | 32) == 0 { return 0; }")
open(p, "w", encoding="utf-8").write(s)
print("ok", s.count(chr(0)))
