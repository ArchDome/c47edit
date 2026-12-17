//! c47menu: FirstShotAccurate (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- FirstShotAccurate: no spread on the first shot
// Modern Hitman rule: a shot taken after a pause goes exactly where you aim; follow-up shots get the weapon's normal
// spread. The shot code (HitmanDlc 0xfdb0220) asks the weapon for its spread (Precision(deg), vfunc 0x4e4 ->
// accessor 0xfdafaa0 reads +0x140) and holds it in st0 at 0xfdb07fc, where ebx = the held Item object and
// [Item+0x48] = whoever holds it (found with register traces). Hook there: holder = the player (vtable 0xfec9eb4) and
// his previous shot at least FS_GAP seconds of game time ago (System.GetTime, ZSysInterface +0x37c5) -> spread 0.
// NPC shots are untouched.
pub(crate) const FS_SITE: usize = 0x0fdb_07fc;
pub(crate) const FS_ORIG: [u8; 7] = [0x8b, 0x84, 0x24, 0x80, 0x00, 0x00, 0x00];   // mov eax,[esp+0x80]
pub(crate) const HERO_VT: usize = 0x0fec_9eb4;
pub(crate) static FS_COUNT: AtomicUsize = AtomicUsize::new(0);              // first shots made exact (tests)
#[no_mangle]
pub extern "system" fn c47menu_firstshots() -> usize { FS_COUNT.load(SeqCst) }
// every shot through the hook / 47's own (hud_hide.rs). The hook is also installed for the HUD with FirstShotAccurate
// off: then gap = 1e9 (every shot a follow-up shot = the weapon's normal spread, as stock).
pub(crate) static SHOT_ANY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SHOT_HERO: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_shots() -> usize { SHOT_ANY.load(SeqCst) & 0xffff | SHOT_HERO.load(SeqCst) << 16 }

pub(crate) unsafe fn fs_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize, gap: f32) -> bool {
    let site = rb(FS_SITE, PREF_BASE, dlc);
    if !same(site as *const u8, &FS_ORIG) { return false; }
    let d = mem as usize;                                        // data: [0] last shot (f64), [8] gap (f32)
    (d as *mut f64).write_unaligned(-1000.0); ((d + 8) as *mut f32).write_unaligned(gap);
    let code = d + 16;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0xff, 0x05]); c.u32(SHOT_ANY.as_ptr() as usize);         // inc dword [SHOT_ANY]  (hud_hide.rs: a fight)
    c.put(&[0x3b, 0x1d]); c.u32(DA_WATCH.as_ptr() as usize);         // cmp ebx,[DA_WATCH]  (disarm.rs: this gun fired?)
    c.put(&[0x75, 0x06]);                                            // jne +6
    c.put(&[0xff, 0x05]); c.u32(DA_WATCH_SHOTS.as_ptr() as usize);   // inc dword [DA_WATCH_SHOTS]
    c.put(&[0x8b, 0x43, 0x48, 0x85, 0xc0]);                          // mov eax,[ebx+0x48] ; test eax,eax
    c.put(&[0x74, 0x00]); let j1 = c.n;                              // jz orig
    c.put(&[0x81, 0x38]); c.u32(rb(HERO_VT, PREF_BASE, dlc));           // cmp dword [eax],HERO_VT
    c.put(&[0x75, 0x00]); let j2 = c.n;                              // jne orig
    c.put(&[0xff, 0x05]); c.u32(SHOT_HERO.as_ptr() as usize);        // inc dword [SHOT_HERO]
    c.put(&[0xa1]); c.u32(rb(SYS_IAT, PREF_BASE, dlc));                 // mov eax,[g_pSysInterface import]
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
